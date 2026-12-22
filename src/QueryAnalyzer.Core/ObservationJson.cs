using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace QueryAnalyzer.Core;

public static class ObservationJson
{
    public const int SchemaVersion = 1;
    public const int MaxObservationBytes = 64 * 1024;

    // Required constructor arguments must never acquire CLR defaults from missing JSON fields.
    internal static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Strict)
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        AllowOutOfOrderMetadataProperties = true,
        MaxDepth = 8,
        Converters =
        {
            new ExactDecimal(), new UtcTime(),
            new EnumName<TargetScope>(), new EnumName<EvidenceSource>(), new EnumName<CaptureMode>(),
            new EnumName<OffsetUnit>(), new EnumName<PlanKind>(), new EnumName<MetricUnit>(), new EnumName<ObservationGrain>(),
            new EnumName<ExecutionType>(), new EnumName<Coverage>(), new EnumName<Freshness>(), new EnumName<MissingReason>(),
            new EnumName<StopReason>()
        }
    };

    public static string Serialize(Observation observation) =>
        CheckSize(JsonSerializer.Serialize(Validate(observation), Options));

    public static Observation Deserialize(string json)
    {
        try
        {
            return Validate(JsonSerializer.Deserialize<Observation>(CheckSize(json), Options));
        }
        catch (NotSupportedException ex)
        {
            // An abstract Reading without a discriminator has no safe default.
            throw new JsonException("Expected a measured, estimated or unavailable reading.", ex);
        }
    }

    private static string CheckSize(string json)
    {
        if (json.Length > MaxObservationBytes || Encoding.UTF8.GetByteCount(json) > MaxObservationBytes)
            throw new JsonException("Observation exceeds 64 KiB.");
        return json;
    }

    private static Observation Validate(Observation? observation)
    {
        if (observation is null || observation.SchemaVersion != SchemaVersion)
            throw new JsonException("Expected a version 1 observation.");

        CheckScope(observation.Capture, observation.Statement, observation.Plan, observation.Operator);
        CheckMetric(observation.Metric, observation.Plan, observation.Operator);
        return observation;
    }

    private static void CheckScope(CaptureEpoch capture, Statement? statement, Plan? plan, PlanOperator? node)
    {
        var target = CheckTarget(capture?.Target);
        if (string.IsNullOrWhiteSpace(capture!.LocalTimeZone)
            || capture.ResetEpoch is not null && string.IsNullOrWhiteSpace(capture.ResetEpoch))
            throw new JsonException("Invalid time zone or reset epoch.");
        CheckTime(capture.Captured);

        if (capture.Source == EvidenceSource.QueryStore && target.Scope != TargetScope.Database)
            throw new JsonException("Query Store observations require database scope.");
        bool hasQueryStoreId = statement?.QueryStoreQueryId is not null
            || statement?.QueryStoreContextId is not null || plan?.QueryStorePlanId is not null;
        if (hasQueryStoreId && string.IsNullOrWhiteSpace(target.DatabaseId))
            throw new JsonException("Expected a database identity.");

        if (statement is not null && string.IsNullOrWhiteSpace(statement.Key))
            throw new JsonException("Expected a statement key.");
        if (statement?.Span is { } span && (string.IsNullOrWhiteSpace(statement.TextDigest)
            || span.Start < 0 || span.Length < 0 || span.Start > int.MaxValue - span.Length))
            throw new JsonException("Expected a valid span in a versioned document.");

        if (plan is not null && (string.IsNullOrWhiteSpace(plan.Key) || statement is null
            || plan.StatementKey != statement.Key || plan.CompileGeneration < 0))
            throw new JsonException("Expected a plan scoped to this statement.");
        if (node is not null && (plan is null || node.PlanKey != plan.Key || node.NodeId < 0))
            throw new JsonException("Expected a node scoped to this plan.");
    }

    internal static Target CheckTarget(Target? target)
    {
        if (target is null || string.IsNullOrWhiteSpace(target.Key) || string.IsNullOrWhiteSpace(target.PrincipalScope))
            throw new JsonException("Expected a target key and principal scope.");
        if (target.Scope == TargetScope.Database && string.IsNullOrWhiteSpace(target.DatabaseId))
            throw new JsonException("Expected a database identity.");
        return target;
    }

    private static void CheckMetric(Metric metric, Plan? plan, PlanOperator? node)
    {
        if (metric is null || string.IsNullOrWhiteSpace(metric.Name) || metric.Quality is null || metric.Reading is null)
            throw new JsonException("Expected a metric, source quality and reading.");
        CheckTime(metric.Observed);
        if (metric.Reading is Measured measured)
        {
            if (measured.SampleCount < 0)
                throw new JsonException("A sample count cannot be negative.");
            if (plan?.Kind == PlanKind.Estimated || node is not null && plan?.Kind != PlanKind.Actual)
                throw new JsonException("Runtime counters require execution evidence.");
        }
    }

    private static void CheckTime(UtcRange range)
    {
        if (range is null || range.StartUtc.Kind != DateTimeKind.Utc || range.EndUtc.Kind != DateTimeKind.Utc
            || range.EndUtc < range.StartUtc)
            throw new JsonException("Expected ordered UTC bounds with a Z suffix.");
    }

    private sealed class UtcTime : JsonConverter<DateTime>
    {
        public override DateTime Read(ref Utf8JsonReader reader, Type type, JsonSerializerOptions options)
        {
            if (reader.TokenType != JsonTokenType.String ||
                !DateTime.TryParseExact(reader.GetString(), "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'",
                    CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
                    out var value))
                throw new JsonException("Expected a UTC timestamp with at most seven fractional digits.");
            return value;
        }

        public override void Write(Utf8JsonWriter writer, DateTime value, JsonSerializerOptions options) =>
            writer.WriteStringValue(value);
    }

    // The standard enum converter also accepts comma-separated names and combines their numeric codes.
    private sealed class EnumName<T> : JsonConverter<T> where T : struct, Enum
    {
        private static readonly Dictionary<string, T> Names = Enum.GetValues<T>()
            .ToDictionary(v => JsonNamingPolicy.CamelCase.ConvertName(v.ToString()));

        public override T Read(ref Utf8JsonReader reader, Type type, JsonSerializerOptions options) =>
            reader.TokenType == JsonTokenType.String && Names.TryGetValue(reader.GetString()!, out var value)
                ? value : throw new JsonException($"Expected one {typeof(T).Name} name.");

        public override void Write(Utf8JsonWriter writer, T value, JsonSerializerOptions options)
        {
            string name = Enum.GetName(value) ?? throw new JsonException($"Invalid {typeof(T).Name}.");
            writer.WriteStringValue(JsonNamingPolicy.CamelCase.ConvertName(name));
        }
    }

    // TryGetDecimal can silently round an out-of-precision input, including a nonzero estimate to zero.
    private sealed class ExactDecimal : JsonConverter<decimal>
    {
        public override decimal Read(ref Utf8JsonReader reader, Type type, JsonSerializerOptions options)
        {
            var number = JsonElement.ParseValue(ref reader);
            if (number.ValueKind != JsonValueKind.Number || !number.TryGetDecimal(out var value)
                || !JsonElement.DeepEquals(number, JsonSerializer.SerializeToElement(value)))
                throw new JsonException("Expected an exactly representable decimal.");
            return value;
        }

        public override void Write(Utf8JsonWriter writer, decimal value, JsonSerializerOptions options) =>
            writer.WriteNumberValue(value);
    }
}
