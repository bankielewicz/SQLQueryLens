using System.Reflection;
using System.Text.Json;
using QueryAnalyzer.Core;

namespace QueryAnalyzer.Worker;

// Emit blocks while output is backed up and throws once the request has ended.
public delegate Task<OperationResult> Operation(RequestMessage request, Action<EvidenceBatch> emit, CancellationToken cancel);

public sealed record OperationResult(Coverage Coverage, IReadOnlyList<string>? Warnings = null, string? NextPageToken = null);

// Serves one host over a private pair of streams. One thread only reads and one only writes, so neither a busy
// operation nor a full pipe can hide a cancel. The first cause to end a request wins, and nothing follows it.
public sealed class WorkerHost(Stream input, Stream output, IReadOnlyDictionary<string, Operation> operations)
{
    public const int MaxActiveRequests = 4;
    // Includes operations that were told to stop but have not returned yet.
    public const int MaxRunningOperations = 8;
    public const int MaxQueuedBatches = 4;
    public const int MaxUnreadMessages = 256;
    public const int Closed = 0, Faulted = 2, Refused = 3;
    private const int DrainMs = 1000;

    // Guards every field below. Never held during a read, a write or an operation.
    private readonly object gate = new();
    private readonly Dictionary<string, ActiveRequest> active = [];
    private readonly Queue<(byte[] Frame, bool IsBatch)> outgoing = [];
    private int queuedBatches, runningOperations;
    private bool closed;

    public static int RunOnStandardStreams(IReadOnlyDictionary<string, Operation> operations)
    {
        // Not disposed, because the writer may still be blocked on a full pipe when the process exits.
        var input = Console.OpenStandardInput();
        var output = Console.OpenStandardOutput();
        // Standard output carries frames only. A stray Console write would corrupt them.
        Console.SetOut(TextWriter.Null);
        return new WorkerHost(input, output, operations).Run();
    }

    // Returns the process exit code. Operations still running then end with the process.
    public int Run()
    {
        new Thread(WriteQueued) { IsBackground = true, Name = "Worker output" }.Start();
        try
        {
            if (WorkerProtocol.ReadFrame(input) is not { } first) return Close(Closed);
            if (WorkerProtocol.DecodeGreeting(first) is not HelloMessage hello)
                throw new JsonException("Expected a greeting.");
            if (!hello.ProtocolVersions.Contains(WorkerProtocol.Version))
                return Close(Refused, new RefusedMessage([WorkerProtocol.Version], $"This worker supports protocol {WorkerProtocol.Version}. "
                    + $"The host offered {string.Join(", ", hello.ProtocolVersions.Take(16))}. Install matching versions."));
            Send(new WelcomeMessage(WorkerProtocol.Version, ObservationJson.SchemaVersion, Build(), [.. operations.Keys]));

            while (WorkerProtocol.ReadFrame(input) is { } frame)
            {
                lock (gate)
                    if (outgoing.Count >= MaxUnreadMessages) return Close(Faulted, new FaultedMessage("The host stopped reading replies."));
                switch (WorkerProtocol.DecodeClient(frame))
                {
                    case RequestMessage request: Start(request); break;
                    case CancelMessage cancel: Cancel(cancel.RequestId); break;
                    default: throw new JsonException("The greeting is already complete.");
                }
            }
            return Close(Closed);
        }
        catch (Exception ex) when (ex is JsonException or InvalidDataException)
        {
            // Parser messages can quote the input, so the host gets fixed text.
            return Close(Faulted, new FaultedMessage($"Expected a valid protocol {WorkerProtocol.Version} message."));
        }
        catch (IOException)
        {
            return Close(Faulted);
        }
    }

    private void Start(RequestMessage request)
    {
        var entry = new ActiveRequest(request);
        lock (gate)
        {
            // Two answers under one ID could not be told apart.
            if (active.ContainsKey(request.RequestId)) throw new JsonException("The request ID is already active.");

            var (reason, message) =
                request.SchemaVersion != ObservationJson.SchemaVersion
                    ? (StopReason.IncompatibleSchema, $"This worker supports evidence schema {ObservationJson.SchemaVersion}.")
                : !operations.ContainsKey(request.Operation)
                    ? (StopReason.UnsupportedOperation, "This worker does not support that operation.")
                : active.Count == MaxActiveRequests
                    ? (StopReason.Busy, $"This worker runs at most {MaxActiveRequests} requests at once.")
                : runningOperations == MaxRunningOperations
                    ? (StopReason.Busy, "Earlier requests have not finished stopping.")
                : default((StopReason, string?));
            if (message is not null)
            {
                Send(new StoppedMessage(request.RequestId, reason, message));
                return;
            }
            active.Add(request.RequestId, entry);
            runningOperations++;
            // A timer of our own, because CancelAfter would let a failing callback end the process.
            entry.Deadline = new Timer(_ => Stop(entry, StopReason.TimedOut, "The request exceeded its time limit."), null,
                request.TimeoutMs, Timeout.Infinite);
        }
        // A thread of its own, so operations that block cannot starve the pool that runs the time limits.
        _ = Task.Factory.StartNew(() => RunAsync(entry), CancellationToken.None, TaskCreationOptions.LongRunning, TaskScheduler.Default);
    }

    // A cancel can cross with the final message. Unknown IDs are therefore ignored.
    private void Cancel(string requestId)
    {
        ActiveRequest? entry;
        lock (gate) active.TryGetValue(requestId, out entry);
        if (entry is not null) Stop(entry, StopReason.Canceled, "The request was canceled.");
    }

    private async Task RunAsync(ActiveRequest entry)
    {
        var request = entry.Request;
        WorkerMessage last;
        try
        {
            var result = await operations[request.Operation](request, batch => Emit(entry, batch), entry.Cancellation.Token);
            last = new CompletedMessage(request.RequestId, result.Coverage, result.Warnings, result.NextPageToken);
        }
        catch (Exception ex)
        {
            // An exception message can contain SQL. Its type cannot.
            last = new StoppedMessage(request.RequestId, StopReason.Failed, $"The operation failed ({ex.GetType().Name}).");
        }
        lock (gate) runningOperations--;
        End(entry, last);
    }

    private void Emit(ActiveRequest entry, EvidenceBatch batch)
    {
        byte[] frame;
        try
        {
            CheckSameTarget(entry.Request.Target, batch.Capture.Target);
            frame = WorkerProtocol.Encode(new BatchMessage(entry.Request.RequestId, batch));
        }
        catch (Exception)
        {
            // Ended here, because the operation may swallow this exception and then report success.
            Stop(entry, StopReason.InvalidEvidence, "The operation produced invalid evidence.");
            throw;
        }
        lock (gate)
        {
            while (queuedBatches == MaxQueuedBatches && !entry.Ended && !closed) Monitor.Wait(gate);
            if (entry.Ended || closed) throw new OperationCanceledException(entry.Cancellation.Token);
            queuedBatches++;
            Enqueue(frame, isBatch: true);
        }
    }

    // Tells the host first. The operation may take longer to stop, or never do so.
    private void Stop(ActiveRequest entry, StopReason reason, string message)
    {
        if (!End(entry, new StoppedMessage(entry.Request.RequestId, reason, message))) return;
        // Callbacks may block or fail, for example while canceling a command, so they must not run on this thread.
        _ = entry.Cancellation.CancelAsync();
    }

    // Returns false when the request had already ended.
    private bool End(ActiveRequest entry, WorkerMessage last)
    {
        byte[] frame;
        try
        {
            frame = WorkerProtocol.Encode(last);
        }
        catch (Exception)
        {
            frame = WorkerProtocol.Encode(new StoppedMessage(entry.Request.RequestId, StopReason.InvalidEvidence, "The operation produced an invalid result."));
        }
        lock (gate)
        {
            if (entry.Ended) return false;
            entry.Ended = true;
            entry.Deadline?.Dispose();
            active.Remove(entry.Request.RequestId);
            Enqueue(frame);
            return true;
        }
    }

    // The worker may add build details, but never answer for a different place or identity.
    private static void CheckSameTarget(Target asked, Target answered)
    {
        if ((asked.Key, asked.Scope, asked.PrincipalScope, asked.DatabaseId)
            != (answered.Key, answered.Scope, answered.PrincipalScope, answered.DatabaseId))
            throw new JsonException("Expected evidence for the requested target.");
    }

    private void Send(WorkerMessage message) => Enqueue(WorkerProtocol.Encode(message));

    private void Enqueue(byte[] frame, bool isBatch = false)
    {
        lock (gate)
        {
            if (closed) return;
            outgoing.Enqueue((frame, isBatch));
            Monitor.PulseAll(gate);
        }
    }

    // Ends the session. Waits briefly for queued messages, because the host may have stopped reading.
    private int Close(int exitCode, WorkerMessage? last = null)
    {
        lock (gate)
        {
            if (last is not null) Send(last);
            closed = true;
            Monitor.PulseAll(gate);
            long end = Environment.TickCount64 + DrainMs;
            while (outgoing.Count > 0 && end - Environment.TickCount64 is > 0 and var left) Monitor.Wait(gate, (int)left);
        }
        return exitCode;
    }

    private void WriteQueued()
    {
        try
        {
            while (true)
            {
                (byte[] Frame, bool IsBatch) next;
                lock (gate)
                {
                    while (outgoing.Count == 0)
                    {
                        if (closed) return;
                        Monitor.Wait(gate);
                    }
                    next = outgoing.Peek();
                }
                WorkerProtocol.WriteFrame(output, next.Frame);
                lock (gate)
                {
                    // Removed only once written, so an empty queue means that everything was sent.
                    outgoing.Dequeue();
                    if (next.IsBatch) queuedBatches--;
                    Monitor.PulseAll(gate);
                }
            }
        }
        catch (IOException)
        {
            // The host is gone. The read loop ends next.
            lock (gate)
            {
                closed = true;
                outgoing.Clear();
                Monitor.PulseAll(gate);
            }
        }
    }

    private static string Build() =>
        typeof(WorkerHost).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "unknown";

    private sealed class ActiveRequest(RequestMessage request)
    {
        public readonly RequestMessage Request = request;
        // Not disposed, because CancelAsync may still be running its callbacks when the operation returns.
        public readonly CancellationTokenSource Cancellation = new();
        public Timer? Deadline;
        public bool Ended;
    }
}
