using System.Text.Json.Serialization;

namespace QueryAnalyzer.Core;

// Host to worker. HelloMessage and RefusedMessage must stay readable by every future version.
[JsonPolymorphic(TypeDiscriminatorPropertyName = "type")]
[JsonDerivedType(typeof(HelloMessage), "hello")]
[JsonDerivedType(typeof(RequestMessage), "request")]
[JsonDerivedType(typeof(CancelMessage), "cancel")]
public abstract record ClientMessage;

public sealed record HelloMessage(IReadOnlyList<int> ProtocolVersions) : ClientMessage;

public sealed record RequestMessage(
    int SchemaVersion,
    string RequestId,
    string Operation,
    Target Target,
    int TimeoutMs,
    string? PageToken = null) : ClientMessage;

public sealed record CancelMessage(string RequestId) : ClientMessage;

// Worker to host. Every accepted request ends with exactly one CompletedMessage or StoppedMessage.
[JsonPolymorphic(TypeDiscriminatorPropertyName = "type")]
[JsonDerivedType(typeof(WelcomeMessage), "welcome")]
[JsonDerivedType(typeof(RefusedMessage), "refused")]
[JsonDerivedType(typeof(BatchMessage), "batch")]
[JsonDerivedType(typeof(CompletedMessage), "completed")]
[JsonDerivedType(typeof(StoppedMessage), "stopped")]
[JsonDerivedType(typeof(FaultedMessage), "faulted")]
public abstract record WorkerMessage;

public sealed record WelcomeMessage(
    int ProtocolVersion,
    int EvidenceSchemaVersion,
    string WorkerBuild,
    IReadOnlyList<string> Operations) : WorkerMessage;

public sealed record RefusedMessage(IReadOnlyList<int> SupportedVersions, string Message) : WorkerMessage;

public sealed record BatchMessage(string RequestId, EvidenceBatch Evidence) : WorkerMessage;

public sealed record CompletedMessage(
    string RequestId,
    Coverage Coverage,
    IReadOnlyList<string>? Warnings = null,
    string? NextPageToken = null) : WorkerMessage;

public enum StopReason { Canceled, TimedOut, Failed, Busy, UnsupportedOperation, IncompatibleSchema, InvalidEvidence }

public sealed record StoppedMessage(string RequestId, StopReason Reason, string Message) : WorkerMessage;

// The session is over. The worker exits after sending this.
public sealed record FaultedMessage(string Message) : WorkerMessage;
