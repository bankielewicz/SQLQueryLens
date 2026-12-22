using System.Buffers.Binary;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace QueryAnalyzer.Core;

// A frame is a 4-byte little-endian length followed by that many bytes of UTF-8 JSON.
public static class WorkerProtocol
{
    public const int Version = 1;
    public const int MaxFrameBytes = 1024 * 1024;
    public const int MaxBatchRows = 1000;
    public const int MaxTimeoutMs = 10 * 60 * 1000;
    public const int MaxIdLength = 128;

    // The first message each way skips unknown fields, so versions that share no protocol can still say so.
    private static readonly JsonSerializerOptions Greeting = new(ObservationJson.Options)
    {
        MaxDepth = 64,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Skip
    };

    public static byte[] Encode(ClientMessage message) => Encode(message, Check);
    public static byte[] Encode(WorkerMessage message) => Encode(message, Check);

    public static ClientMessage DecodeGreeting(ReadOnlySpan<byte> json) => Decode<ClientMessage>(json, Greeting, Check);
    public static WorkerMessage DecodeGreetingReply(ReadOnlySpan<byte> json) => Decode<WorkerMessage>(json, Greeting, Check);
    public static ClientMessage DecodeClient(ReadOnlySpan<byte> json) => Decode<ClientMessage>(json, ObservationJson.Options, Check);
    public static WorkerMessage DecodeWorker(ReadOnlySpan<byte> json) => Decode<WorkerMessage>(json, ObservationJson.Options, Check);

    // Returns null when the stream ends between frames.
    public static byte[]? ReadFrame(Stream stream)
    {
        Span<byte> prefix = stackalloc byte[sizeof(int)];
        int read = stream.ReadAtLeast(prefix, prefix.Length, throwOnEndOfStream: false);
        if (read == 0) return null;
        int length = read == prefix.Length ? BinaryPrimitives.ReadInt32LittleEndian(prefix) : 0;
        if (length is < 1 or > MaxFrameBytes)
            throw new InvalidDataException($"Expected a frame of 1 to {MaxFrameBytes} bytes.");

        var json = new byte[length];
        if (stream.ReadAtLeast(json, length, throwOnEndOfStream: false) != length)
            throw new InvalidDataException("The stream ended inside a frame.");
        return json;
    }

    public static void WriteFrame(Stream stream, ReadOnlySpan<byte> json)
    {
        var frame = new byte[sizeof(int) + json.Length];
        BinaryPrimitives.WriteInt32LittleEndian(frame, json.Length);
        json.CopyTo(frame.AsSpan(sizeof(int)));
        stream.Write(frame);
        stream.Flush();
    }

    private static byte[] Encode<T>(T message, Action<T> check)
    {
        check(message);
        return CheckSize(JsonSerializer.SerializeToUtf8Bytes(message, ObservationJson.Options));
    }

    private static T Decode<T>(ReadOnlySpan<byte> json, JsonSerializerOptions options, Action<T> check)
    {
        try
        {
            var message = JsonSerializer.Deserialize<T>(json, options) ?? throw new JsonException("Expected a message.");
            check(message);
            return message;
        }
        catch (NotSupportedException ex)
        {
            throw new JsonException("Expected a known message type.", ex);
        }
    }

    private static byte[] CheckSize(byte[] json) =>
        json.Length <= MaxFrameBytes ? json : throw new JsonException("Message exceeds 1 MiB.");

    private static void Check(ClientMessage message)
    {
        switch (message)
        {
            case HelloMessage hello:
                Require(hello.ProtocolVersions.Count > 0, "Expected a protocol version.");
                break;
            case RequestMessage request:
                CheckId(request.RequestId);
                CheckId(request.Operation);
                ObservationJson.CheckTarget(request.Target);
                Require(request.TimeoutMs is > 0 and <= MaxTimeoutMs, "Expected a time limit of 1 ms to 10 minutes.");
                Require(request.PageToken is null || !string.IsNullOrWhiteSpace(request.PageToken), "Expected a page token.");
                break;
            case CancelMessage cancel:
                CheckId(cancel.RequestId);
                break;
        }
    }

    private static void Check(WorkerMessage message)
    {
        switch (message)
        {
            case WelcomeMessage welcome:
                Require(!string.IsNullOrWhiteSpace(welcome.WorkerBuild), "Expected a worker build.");
                foreach (string operation in welcome.Operations) CheckId(operation);
                break;
            case RefusedMessage refused:
                CheckText(refused.Message);
                break;
            case BatchMessage batch:
                CheckId(batch.RequestId);
                Require(batch.Evidence.Rows.Count is > 0 and <= MaxBatchRows && !batch.Evidence.Rows.Contains(null!),
                    "Expected 1 to 1000 rows.");
                // Serialized one by one, so a row passes here exactly when it would pass on its own.
                foreach (var observation in batch.Evidence.ToObservations()) ObservationJson.Serialize(observation);
                break;
            case CompletedMessage completed:
                CheckId(completed.RequestId);
                foreach (string warning in completed.Warnings ?? []) CheckText(warning);
                Require(completed.NextPageToken is null || !string.IsNullOrWhiteSpace(completed.NextPageToken), "Expected a page token.");
                break;
            case StoppedMessage stopped:
                CheckId(stopped.RequestId);
                CheckText(stopped.Message);
                break;
            case FaultedMessage faulted:
                CheckText(faulted.Message);
                break;
        }
    }

    private static void CheckId(string id) =>
        Require(!string.IsNullOrWhiteSpace(id) && id.Length <= MaxIdLength, "Expected an ID of 1 to 128 characters.");

    private static void CheckText(string text) => Require(!string.IsNullOrWhiteSpace(text), "Expected readable text.");

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new JsonException(message);
    }
}
