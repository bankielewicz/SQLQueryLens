using System.Text.Json.Serialization;

namespace QueryAnalyzer.Core;

// All local keys belong to this capture. A node ID is only meaningful within its plan and statement.
public sealed record Observation(
    int SchemaVersion,
    CaptureEpoch Capture,
    Metric Metric,
    Statement? Statement = null,
    Plan? Plan = null,
    PlanOperator? Operator = null);

public enum TargetScope { Instance, Database, Offline }
public enum EvidenceSource { Live, PlanCache, QueryStore, Showplan }
public enum CaptureMode { Manual, Sampled, Import }

public sealed record Target(
    string Key,
    TargetScope Scope,
    string PrincipalScope,
    string? EngineBuild = null,
    string? DatabaseId = null,
    int? CompatibilityLevel = null);

public sealed record UtcRange(DateTime StartUtc, DateTime EndUtc);

public sealed record CaptureEpoch(
    Target Target,
    EvidenceSource Source,
    CaptureMode Mode,
    UtcRange Captured,
    string LocalTimeZone,
    string? ResetEpoch = null);

public enum OffsetUnit { Utf16CodeUnits, Bytes }
public sealed record SourceSpan(int Start, int Length, OffsetUnit Unit);

public sealed record Statement(
    string Key,
    string? ModuleKey = null,
    SourceSpan? Span = null,
    string? TextDigest = null,
    string? TokenFingerprint = null,
    string? ContextSettingsKey = null,
    long? QueryStoreQueryId = null,
    long? QueryStoreContextId = null);

public enum PlanKind { Compiled, Estimated, Actual, Unknown }

public sealed record Plan(
    string Key,
    string StatementKey,
    PlanKind Kind,
    long? QueryStorePlanId = null,
    string? Handle = null,
    long? CompileGeneration = null,
    string? ShapeFingerprint = null,
    string? DispatcherPlanKey = null);

public sealed record PlanOperator(string PlanKey, int NodeId);

public enum MetricUnit { Count, Rows, Pages, Bytes, Kibibytes, Mebibytes, Microseconds, Milliseconds, Seconds, Percent }
public enum ObservationGrain { Snapshot, Execution, Interval, Cumulative }
public enum ExecutionType { Regular, Aborted, Exception }
public enum Coverage { Complete, Partial, Unknown }
public enum Freshness { Current, Stale, Unknown }
public enum MissingReason { NotCaptured, AccessDenied, Unsupported, NoCoverage, Unknown }

public sealed record SourceQuality(Coverage Coverage, Freshness Freshness);

public sealed record Metric(
    string Name,
    MetricUnit Unit,
    ObservationGrain Grain,
    UtcRange Observed,
    SourceQuality Quality,
    Reading Reading,
    ExecutionType? ExecutionType = null);

[JsonPolymorphic(TypeDiscriminatorPropertyName = "kind")]
[JsonDerivedType(typeof(Measured), "measured")]
[JsonDerivedType(typeof(Estimated), "estimated")]
[JsonDerivedType(typeof(Unavailable), "unavailable")]
public abstract record Reading;
public sealed record Measured(decimal Value, long? SampleCount = null) : Reading;
public sealed record Estimated(decimal Value) : Reading;
public sealed record Unavailable(MissingReason Reason) : Reading;
