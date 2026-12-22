using System.Buffers.Binary;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using QueryAnalyzer.Core;

// Contract checks run in process. Worker checks start real child processes and bound every wait.
static class WorkerTests
{
    private static readonly string Shipped = Executable("QueryAnalyzer.Worker");
    private static readonly string Synthetic = Executable("QueryAnalyzer.Core.Tests");

    public static void Run(Action<string, Action> test)
    {
        test("every worker message fixture round trips", () =>
        {
            foreach (var json in Messages("client"))
                Check(JsonNode.DeepEquals(json, Parse(WorkerProtocol.Encode(WorkerProtocol.DecodeClient(Bytes(json))))));
            foreach (var json in Messages("worker"))
                Check(JsonNode.DeepEquals(json, Parse(WorkerProtocol.Encode(WorkerProtocol.DecodeWorker(Bytes(json))))));
        });

        test("a batch expands to complete version 1 observations", () =>
        {
            var batch = ((BatchMessage)WorkerProtocol.DecodeWorker(Bytes(Message("batch")))).Evidence;
            var observations = batch.ToObservations().ToList();
            Check(observations.Count == 3);
            foreach (var o in observations)
            {
                Check(o.Capture == batch.Capture && o.Statement == batch.Statement && o.Plan == batch.Plan);
                Check(o == ObservationJson.Deserialize(ObservationJson.Serialize(o)));
            }
            Check(observations[0] is { Operator: { PlanKey: "p1", NodeId: 2 }, Metric.Reading: Measured { Value: 2400000 } });
            Check(observations[1].Metric.Reading is Estimated { Value: 7900 });
            Check(observations[2] is { Operator: null, Metric.Reading: Unavailable { Reason: MissingReason.NotCaptured } });
        });

        RejectWorker("an estimated plan cannot supply a measured row", "batch", o => o["evidence"]!["plan"]!["kind"] = "estimated");
        RejectWorker("a row cannot name a node without a plan", "batch", o => o["evidence"]!.AsObject().Remove("plan"));
        RejectWorker("a batch needs a row", "batch", o => o["evidence"]!["rows"] = new JsonArray());
        RejectWorker("a null row", "batch", o => o["evidence"]!["rows"]!.AsArray().Add(null));
        RejectWorker("an incompatible evidence schema in a batch", "batch", o => o["evidence"]!["schemaVersion"] = 2);
        RejectWorker("an unknown batch field", "batch", o => o["evidence"]!["extra"] = 1);
        RejectWorker("a row that expands past the observation limit", "batch",
            o => o["evidence"]!["capture"]!["target"]!["key"] = new string('k', 70_000));
        RejectWorker("a numeric stop reason", "stopped", o => o["reason"] = 0);
        RejectWorker("a stop without a readable message", "stopped", o => o["message"] = " ");
        RejectWorker("a completion without coverage", "completed", o => o.Remove("coverage"));
        RejectWorker("a worker cannot send a host message", "stopped", o => o["type"] = "cancel");
        RejectClient("a request without a target", "request", o => o.Remove("target"));
        RejectClient("a database request without a database identity", "request", o => o["target"]!["scope"] = "database");
        RejectClient("a request without a time limit", "request", o => o.Remove("timeoutMs"));
        RejectClient("a zero time limit", "request", o => o["timeoutMs"] = 0);
        RejectClient("an unbounded time limit", "request", o => o["timeoutMs"] = int.MaxValue);
        RejectClient("a blank request ID", "request", o => o["requestId"] = "");
        RejectClient("an overlong request ID", "request", o => o["requestId"] = new string('r', 129));
        RejectClient("an unknown request field", "request", o => o["sql"] = SyntheticWorker.Secret);

        test("row and byte limits also apply on write", () =>
        {
            WorkerProtocol.Encode(new BatchMessage("r1", SyntheticWorker.Batch(SyntheticWorker.Offline, WorkerProtocol.MaxBatchRows)));
            ExpectInvalid(() => WorkerProtocol.Encode(new BatchMessage("r1",
                SyntheticWorker.Batch(SyntheticWorker.Offline, WorkerProtocol.MaxBatchRows + 1))));
            // Every row is small enough on its own, but together they exceed one message.
            var batch = SyntheticWorker.Batch(SyntheticWorker.Offline, WorkerProtocol.MaxBatchRows);
            batch = batch with { Rows = [.. batch.Rows.Select(r => r with { Metric = r.Metric with { Name = new string('m', 2000) } })] };
            foreach (var observation in batch.ToObservations()) ObservationJson.Serialize(observation);
            ExpectInvalid(() => WorkerProtocol.Encode(new BatchMessage("r1", batch)));
        });

        test("frames survive split reads and report a clean end", () =>
        {
            var pipe = new MemoryStream();
            WorkerProtocol.WriteFrame(pipe, [1, 2, 3]);
            Check(pipe.ToArray().SequenceEqual(new byte[] { 3, 0, 0, 0, 1, 2, 3 }));
            using var slow = new OneByteStream(pipe.ToArray());
            Check(WorkerProtocol.ReadFrame(slow)!.SequenceEqual(new byte[] { 1, 2, 3 }));
            Check(WorkerProtocol.ReadFrame(slow) is null);
        });

        foreach (var (name, bytes) in new (string, byte[])[]
        {
            ("zero length", [0, 0, 0, 0]), ("negative length", [255, 255, 255, 255]), ("oversize length", Length(WorkerProtocol.MaxFrameBytes + 1)),
            ("truncated length", [3, 0]), ("truncated payload", [3, 0, 0, 0, 1])
        })
            test("frame rejected for " + name, () =>
            {
                try { WorkerProtocol.ReadFrame(new MemoryStream(bytes)); }
                catch (InvalidDataException) { return; }
                throw new InvalidOperationException("Invalid frame was accepted.");
            });

        test("the shipped worker connects and exits when its host closes the pipe", () =>
        {
            using var worker = new WorkerProcess(Shipped);
            Check(worker.Greet() is WelcomeMessage { ProtocolVersion: 1, EvidenceSchemaVersion: 1, Operations.Count: 0 });
            worker.Send(Request("r1", "plan.open"));
            Check(worker.Next() is StoppedMessage { RequestId: "r1", Reason: StopReason.UnsupportedOperation });
            worker.CloseInput();
            Check(worker.Next() is null && worker.ExitCode() == 0);
        });

        test("an incompatible worker is refused with a readable error", () =>
        {
            using var worker = new WorkerProcess(Shipped);
            Check(worker.Greet(2, 3) is RefusedMessage refused && refused.SupportedVersions.SequenceEqual([1])
                && refused.Message.Contains("protocol 1") && refused.Message.Contains("2, 3"));
            Check(worker.Next() is null && worker.ExitCode() == 3);
        });

        test("a newer host with extra greeting fields still agrees on version 1", () =>
        {
            using var worker = new WorkerProcess(Shipped);
            string versions = string.Join(",", Enumerable.Range(1, 40).Reverse());
            string deep = string.Concat(Enumerable.Repeat("{\"a\":", 20)) + "1" + new string('}', 20);
            worker.SendJson($$"""{"type":"hello","protocolVersions":[{{versions}}],"features":{{deep}}}""");
            Check(worker.Next() is WelcomeMessage { ProtocolVersion: 1 });
        });

        test("a request before the greeting is refused", () => ExpectFault(worker => worker.Send(Request("r1", "plan.open")), greet: false));
        test("a second greeting ends the session", () => ExpectFault(worker => worker.Send(new HelloMessage([1]))));
        test("an unreadable message ends the session without echoing it", () =>
            ExpectFault(worker => worker.SendJson("{\"type\":\"cancel\",\"" + SyntheticWorker.Secret + "\":1}")));
        test("an unpaired surrogate ends the session cleanly", () =>
            ExpectFault(worker => worker.SendJson("""{"type":"cancel","requestId":"\ud800"}""")));
        test("an oversize frame ends the session", () => ExpectFault(worker => worker.SendRaw(Length(int.MaxValue))));
        test("a repeated active request ID ends the session", () => ExpectFault(worker =>
        {
            worker.Send(Request("r1", "synthetic.ignoresCancel"));
            worker.Send(Request("r1", "synthetic.pages"));
        }));

        test("pages arrive in order with coverage, warnings and continuation", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.pages"));
            var rows = Batches(worker, "r1", out var end).SelectMany(b => b.ToObservations()).ToList();
            Check(rows.Select(o => ((Measured)o.Metric.Reading).Value).SequenceEqual(Enumerable.Range(0, 12).Select(i => (decimal)i)));
            Check(rows.All(o => o.Capture.Target == SyntheticWorker.Offline));
            Check(end is CompletedMessage { Coverage: Coverage.Partial, Warnings: ["More rows are available."], NextPageToken: "page-2" });
            worker.Send(Request("r2", "synthetic.pages") with { PageToken = "page-2" });
            Check(Batches(worker, "r2", out end).Count == 3 && end is CompletedMessage { Coverage: Coverage.Complete, NextPageToken: null });
        });

        test("a canceled request stops within 250 ms and the worker stays usable", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.stream"));
            Check(worker.Next() is BatchMessage);
            var clock = Stopwatch.StartNew();
            worker.Send(new CancelMessage("r1"));
            Batches(worker, "r1", out var end);
            Check(end is StoppedMessage { Reason: StopReason.Canceled } && clock.ElapsedMilliseconds < 250);
            worker.Send(new CancelMessage("r1"));
            worker.Send(Request("r1", "synthetic.pages"));
            Check(Batches(worker, "r1", out end).Count == 3 && end is CompletedMessage);
        });

        test("a cancel is confirmed even when the operation ignores it", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.emitsAfterCancel"));
            Check(worker.Next() is BatchMessage);
            var clock = Stopwatch.StartNew();
            worker.Send(new CancelMessage("r1"));
            Batches(worker, "r1", out var end);
            Check(end is StoppedMessage { RequestId: "r1", Reason: StopReason.Canceled } && clock.ElapsedMilliseconds < 250);
            worker.Send(Request("r2", "synthetic.pages"));
            Check(Batches(worker, "r2", out end).Count == 3 && end is CompletedMessage);
        });

        test("a host cancel is never reported as a time limit", () =>
        {
            using var worker = Connect();
            int canceled = 0;
            for (int i = 0; i < 2000; i++)
            {
                worker.Send(Request("r1", "synthetic.stream", WorkerProtocol.MaxTimeoutMs));
                worker.Send(new CancelMessage("r1"));
                Batches(worker, "r1", out var end);
                // Restarting this fast can also meet the limit on operations that are still stopping.
                Check(end is StoppedMessage { Reason: StopReason.Canceled or StopReason.Busy });
                if (end is StoppedMessage { Reason: StopReason.Canceled }) canceled++;
            }
            Check(canceled > 1000);
        });

        test("operations that never stop cannot pile up", () =>
        {
            using var worker = Connect();
            for (int i = 1; i <= 8; i++)
            {
                worker.Send(Request("r" + i, "synthetic.ignoresCancel"));
                worker.Send(new CancelMessage("r" + i));
                Check(worker.Next() is StoppedMessage { Reason: StopReason.Canceled });
            }
            worker.Send(Request("r9", "synthetic.pages"));
            Check(worker.Next() is StoppedMessage { RequestId: "r9", Reason: StopReason.Busy });
        });

        test("stuck operations cannot delay a time limit on one processor", () =>
        {
            using var worker = Connect(processors: 1);
            for (int i = 1; i <= 7; i++)
            {
                worker.Send(Request("r" + i, "synthetic.ignoresCancel"));
                if (i > 4) continue;
                worker.Send(new CancelMessage("r" + i));
                Check(worker.Next() is StoppedMessage { Reason: StopReason.Canceled });
            }
            var clock = Stopwatch.StartNew();
            worker.Send(Request("r8", "synthetic.ignoresCancel", timeoutMs: 50));
            Check(worker.Next() is StoppedMessage { RequestId: "r8", Reason: StopReason.TimedOut } && clock.ElapsedMilliseconds < 500);
        });

        test("a cancel gets through while the host is not reading", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.exitsOnCancel", WorkerProtocol.MaxTimeoutMs));
            Stall(worker);
            worker.Send(Request("r3", "unsupported"));
            worker.Send(new CancelMessage("r1"));
            Check(worker.ExitCode() == 9);
        });

        test("a closed host ends the worker while output is full", () =>
        {
            using var worker = Connect();
            Stall(worker);
            worker.Send(Request("r3", "unsupported"));
            worker.CloseInput();
            Check(worker.ExitCode() == 0);
        });

        test("a fault ends the worker while output is full", () =>
        {
            using var worker = Connect();
            Stall(worker);
            worker.SendJson("{}");
            Check(worker.ExitCode() == 2);
        });

        test("unread replies are bounded", () =>
        {
            using var worker = Connect();
            Stall(worker);
            // On its own thread, because a worker that stops reading would block this write.
            var sending = Task.Run(() =>
            {
                for (int i = 0; i < 1000; i++) worker.Send(Request("r3", "unsupported"));
            });
            Check(worker.ExitCode() == 2);
            Check(sending.ContinueWith(_ => { }).Wait(WorkerProcess.WaitMs));
        });

        test("nothing follows a fault", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.floods"));
            worker.Send(Request("r2", "synthetic.floods"));
            Check(worker.Next() is BatchMessage);
            worker.SendJson("{}");
            Check(SkipBatches(worker) is FaultedMessage && worker.Next() is null && worker.ExitCode() == 2);
        });

        test("a time limit applies even when the operation ignores it", () => ExpectStop("synthetic.ignoresCancel", StopReason.TimedOut, timeoutMs: 50));
        foreach (var (name, operation) in new[] { ("failing", "synthetic.throwsOnCancel"), ("blocking", "synthetic.blocksOnCancel") })
            test($"a {name} cancel callback cannot disturb other requests", () =>
            {
                using var worker = Connect();
                worker.Send(Request("r1", operation, timeoutMs: 50));
                Check(worker.Next() is StoppedMessage { RequestId: "r1", Reason: StopReason.TimedOut });
                worker.Send(Request("r2", operation));
                worker.Send(new CancelMessage("r2"));
                Check(worker.Next() is StoppedMessage { RequestId: "r2", Reason: StopReason.Canceled });
                // Long enough for an unhandled exception to end the process.
                Thread.Sleep(500);
                worker.Send(Request("r3", "synthetic.pages"));
                Check(Batches(worker, "r3", out var end).Count == 3 && end is CompletedMessage);
            });
        test("a missing batch cannot be reported as success", () => ExpectStop("synthetic.swallowsNullBatch", StopReason.InvalidEvidence));
        test("missing rows cannot be reported as success", () => ExpectStop("synthetic.swallowsNullRows", StopReason.InvalidEvidence));
        test("a missing result is a failure", () => ExpectStop("synthetic.noResult", StopReason.Failed));
        test("a time limit is reported separately from a cancel", () => ExpectStop("synthetic.stream", StopReason.TimedOut, timeoutMs: 50));
        test("a stopped operation cannot report success", () => ExpectStop("synthetic.swallowsCancel", StopReason.TimedOut, timeoutMs: 50));
        test("a failure hides its message", () => ExpectStop("synthetic.throws", StopReason.Failed));
        test("invalid evidence is never sent", () => ExpectStop("synthetic.invalidEvidence", StopReason.InvalidEvidence));
        test("rejected evidence cannot be reported as success", () => ExpectStop("synthetic.swallowsInvalidEvidence", StopReason.InvalidEvidence));
        test("evidence for another target is never sent", () => ExpectStop("synthetic.wrongTarget", StopReason.InvalidEvidence));
        test("an invalid completion still ends the request", () => ExpectStop("synthetic.blankWarning", StopReason.InvalidEvidence));
        test("an unreadable completion still ends the request", () => ExpectStop("synthetic.brokenWarnings", StopReason.InvalidEvidence));
        test("an incompatible request schema is explained", () => ExpectStop("synthetic.pages", StopReason.IncompatibleSchema, schemaVersion: 2));

        test("stray console output cannot corrupt a frame", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.writesConsole"));
            Check(Batches(worker, "r1", out var end).Count == 1 && end is CompletedMessage);
        });

        test("requests run side by side up to a limit", () =>
        {
            using var worker = Connect();
            for (int i = 1; i <= 4; i++) worker.Send(Request("r" + i, "synthetic.stream"));
            var running = new HashSet<string>();
            while (running.Count < 4 && worker.Next() is BatchMessage batch) running.Add(batch.RequestId);
            Check(running.Count == 4);
            worker.Send(Request("r5", "synthetic.pages"));
            Check(SkipBatches(worker) is StoppedMessage { RequestId: "r5", Reason: StopReason.Busy });
        });

        test("the worker exits with its host even when an operation ignores cancel", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.ignoresCancel"));
            worker.CloseInput();
            Check(worker.Next() is null && worker.ExitCode() == 0);
        });

        test("a crash ends the stream without a false completion", () =>
        {
            using var worker = Connect();
            worker.Send(Request("r1", "synthetic.exits"));
            Check(worker.Next() is null && worker.ExitCode() == 9);
        });

        test("the launch settings leave no named diagnostic endpoint", () =>
        {
            using var worker = Connect();
            string name = "dotnet-diagnostic-" + worker.Id;
            string folder = OperatingSystem.IsWindows() ? @"\\.\pipe\" : Path.GetTempPath();
            Check(!Directory.EnumerateFiles(folder).Any(path => Path.GetFileName(path).StartsWith(name, StringComparison.Ordinal)));
        });

        void RejectClient(string name, string type, Action<JsonObject> change) =>
            Reject(name, "client", type, change, bytes => WorkerProtocol.DecodeClient(bytes));
        void RejectWorker(string name, string type, Action<JsonObject> change) =>
            Reject(name, "worker", type, change, bytes => WorkerProtocol.DecodeWorker(bytes));
        void Reject(string name, string side, string type, Action<JsonObject> change, Action<byte[]> decode) => test(name, () =>
        {
            var json = Message(type, side).AsObject();
            change(json);
            ExpectInvalid(() => decode(Bytes(json)));
        });
    }

    // Prints figures for docs/worker-protocol.md. Not a pass or fail check. Extra worker paths are timed as well.
    public static void Measure(string[] workers)
    {
        using var worker = Connect();
        var clock = Stopwatch.StartNew();
        worker.Send(Request("r1", "synthetic.volume"));
        int rows = Batches(worker, "r1", out _).Sum(b => b.Rows.Count);
        Console.WriteLine($"{rows} rows in 500-row batches: {clock.ElapsedMilliseconds} ms, {worker.BytesRead / 1048576.0:F1} MiB");
        int separate = SyntheticWorker.Batch(SyntheticWorker.Offline, 500).ToObservations().Sum(o => Encoding.UTF8.GetByteCount(ObservationJson.Serialize(o)));
        Console.WriteLine($"The same rows as separate observations: {separate * 80 / 1048576.0:F1} MiB");
        foreach (int size in new[] { 500, WorkerProtocol.MaxBatchRows })
            Console.WriteLine($"{size}-row frame: {WorkerProtocol.Encode(new BatchMessage("r1", SyntheticWorker.Batch(SyntheticWorker.Offline, size))).Length / 1024.0:F0} KiB");

        Report("cancel to stopped", 100, () =>
        {
            worker.Send(Request("c", "synthetic.stream"));
            worker.Next();
            var stop = Stopwatch.StartNew();
            worker.Send(new CancelMessage("c"));
            Batches(worker, "c", out _);
            return stop.Elapsed.TotalMilliseconds;
        });
        foreach (string path in workers.Prepend(Shipped)) Report("start to welcome, " + path, 20, () => StartTime(path));
    }

    private static double StartTime(string path)
    {
        var start = Stopwatch.StartNew();
        using var worker = new WorkerProcess(path);
        worker.Greet();
        return start.Elapsed.TotalMilliseconds;
    }

    private static void Report(string name, int count, Func<double> sample)
    {
        var values = Enumerable.Range(0, count).Select(_ => sample()).Order().ToArray();
        Console.WriteLine($"{name}: median {values[count / 2]:F1} ms, maximum {values[^1]:F1} ms, {count} runs");
    }

    private static string Executable(string name) =>
        Path.Combine(AppContext.BaseDirectory, name + (OperatingSystem.IsWindows() ? ".exe" : ""));

    private static RequestMessage Request(string id, string operation, int timeoutMs = 5000, int schemaVersion = 1) =>
        new(schemaVersion, id, operation, SyntheticWorker.Offline, timeoutMs);

    public static WorkerProcess Connect(int? processors = null)
    {
        var worker = new WorkerProcess(Synthetic, processors, "--worker");
        Check(worker.Greet() is WelcomeMessage);
        return worker;
    }

    private static List<EvidenceBatch> Batches(WorkerProcess worker, string id, out WorkerMessage? end)
    {
        var batches = new List<EvidenceBatch>();
        var clock = Stopwatch.StartNew();
        while ((end = worker.Next()) is BatchMessage batch)
        {
            Check(batch.RequestId == id && clock.ElapsedMilliseconds < WorkerProcess.WaitMs);
            batches.Add(batch.Evidence);
        }
        return batches;
    }

    private static WorkerMessage? SkipBatches(WorkerProcess worker)
    {
        var clock = Stopwatch.StartNew();
        while (true)
        {
            var next = worker.Next();
            if (next is not BatchMessage) return next;
            Check(clock.ElapsedMilliseconds < WorkerProcess.WaitMs);
        }
    }

    // Stops reading and starts an operation that fills the pipe and blocks.
    private static void Stall(WorkerProcess worker)
    {
        worker.PauseReading();
        worker.Send(Request("full", "synthetic.floods"));
        Thread.Sleep(300);
    }

    private static void ExpectStop(string operation, StopReason reason, int timeoutMs = 5000, int schemaVersion = 1)
    {
        using var worker = Connect();
        worker.Send(Request("r1", operation, timeoutMs, schemaVersion));
        var batches = Batches(worker, "r1", out var end);
        Check(end is StoppedMessage { RequestId: "r1" } stopped && stopped.Reason == reason && !stopped.Message.Contains("secret"));
        Check(reason == StopReason.TimedOut || batches.Count == 0);
        worker.Send(Request("r2", "synthetic.pages"));
        Check(Batches(worker, "r2", out end).Count == 3 && end is CompletedMessage);
    }

    private static void ExpectFault(Action<WorkerProcess> act, bool greet = true)
    {
        using var worker = greet ? Connect() : new WorkerProcess(Synthetic, null, "--worker");
        act(worker);
        Check(worker.Next() is FaultedMessage fault && !fault.Message.Contains("secret"));
        Check(worker.Next() is null && worker.ExitCode() == 2);
    }

    private static IEnumerable<JsonNode> Messages(string side) => JsonNode.Parse(File.ReadAllText(
        Path.Combine(AppContext.BaseDirectory, "fixtures", "worker-v1", "messages.json")))![side]!.AsArray().Select(m => m!);
    private static JsonNode Message(string type, string side = "worker") => Messages(side).Single(m => (string)m["type"]! == type);
    public static byte[] Bytes(JsonNode json) => Encoding.UTF8.GetBytes(json.ToJsonString());
    public static JsonNode? Parse(byte[] json) => JsonNode.Parse(json);

    private static byte[] Length(int value)
    {
        var bytes = new byte[4];
        BinaryPrimitives.WriteInt32LittleEndian(bytes, value);
        return bytes;
    }

    public static void ExpectInvalid(Action action)
    {
        try { action(); }
        catch (JsonException) { return; }
        throw new InvalidOperationException("An invalid message was accepted.");
    }

    public static void Check(bool condition)
    {
        if (!condition) throw new InvalidOperationException("Assertion failed.");
    }

    private sealed class OneByteStream(byte[] bytes) : MemoryStream(bytes)
    {
        public override int Read(byte[] buffer, int offset, int count) => base.Read(buffer, offset, Math.Min(count, 1));
        public override int Read(Span<byte> buffer) => base.Read(buffer[..Math.Min(buffer.Length, 1)]);
    }
}

// Starts a worker the way the SSMS host will: redirected pipes, no window, no diagnostic endpoint.
sealed class WorkerProcess : IDisposable
{
    public const int WaitMs = 10_000;
    private readonly Process process;
    private readonly BlockingCollection<WorkerMessage?> received = [];
    private readonly ManualResetEventSlim reading = new(true);
    private bool greeted;

    public WorkerProcess(string path, int? processors = null, params string[] args)
    {
        var start = new ProcessStartInfo(path, args)
        {
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true
        };
        start.Environment["DOTNET_EnableDiagnostics"] = "0";
        if (processors is { } count) start.Environment["DOTNET_PROCESSOR_COUNT"] = count.ToString();
        process = Process.Start(start)!;
        new Thread(ReadAll) { IsBackground = true }.Start();
    }

    public int Id => process.Id;
    public long BytesRead { get; private set; }

    public WorkerMessage? Greet(params int[] versions)
    {
        Send(new HelloMessage(versions is [] ? [1] : versions));
        return Next();
    }

    public void Send(ClientMessage message) => WorkerProtocol.WriteFrame(process.StandardInput.BaseStream, WorkerProtocol.Encode(message));
    public void SendJson(string json) => WorkerProtocol.WriteFrame(process.StandardInput.BaseStream, Encoding.UTF8.GetBytes(json));

    public void SendRaw(byte[] bytes)
    {
        process.StandardInput.BaseStream.Write(bytes);
        process.StandardInput.BaseStream.Flush();
    }

    public void PauseReading() => reading.Reset();
    public void CloseInput() => process.StandardInput.Close();

    // Null means the worker closed its output.
    public WorkerMessage? Next() =>
        received.TryTake(out var message, WaitMs) ? message : throw new TimeoutException("The worker did not answer.");

    public int ExitCode() => process.WaitForExit(WaitMs) ? process.ExitCode : throw new TimeoutException("The worker did not exit.");

    public void Dispose()
    {
        if (!process.HasExited) process.Kill();
        process.WaitForExit(WaitMs);
        process.Dispose();
    }

    private void ReadAll()
    {
        try
        {
            while (WorkerProtocol.ReadFrame(process.StandardOutput.BaseStream) is { } frame)
            {
                reading.Wait();
                BytesRead += frame.Length + 4;
                received.Add(greeted ? WorkerProtocol.DecodeWorker(frame) : WorkerProtocol.DecodeGreetingReply(frame));
                greeted = true;
            }
            received.Add(null);
        }
        catch (Exception ex) when (ex is IOException or InvalidDataException or JsonException or ObjectDisposedException or InvalidOperationException)
        {
            // The next wait times out, so a broken stream can never look like a clean end.
        }
    }
}
