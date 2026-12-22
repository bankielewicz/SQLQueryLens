using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using QueryAnalyzer.Core;

if (args is ["--worker"]) return SyntheticWorker.Run();
if (args is ["--measure", .. var workers])
{
    WorkerTests.Measure(workers);
    return 0;
}

int passed = 0, failed = 0;

Test("Query Store zero keeps scope, native units, sample count and both clocks", () =>
{
    var observation = RoundTrip("measured-zero");
    Check(observation.SchemaVersion == 1);
    Check(observation.Capture.Target is { Key: "lab-a", DatabaseId: "db-a", CompatibilityLevel: 160 });
    Check(observation.Capture is { Source: EvidenceSource.QueryStore, ResetEpoch: "store-a-3" });
    Check(observation.Capture.Captured.EndUtc.Kind == DateTimeKind.Utc);
    Check(observation.Capture.Captured.StartUtc > observation.Metric.Observed.EndUtc);
    Check(observation.Statement is { QueryStoreQueryId: 41, QueryStoreContextId: 7, Span.Start: 24 });
    Check(observation.Plan is { QueryStorePlanId: 701 });
    Check(observation.Metric is { Unit: MetricUnit.Microseconds, Reading: Measured { Value: 0, SampleCount: 5 } });
});

Test("ordinary cached plan keeps a missing counter and partial, stale coverage", () =>
{
    var observation = RoundTrip("unavailable");
    Check(observation.Plan is { Kind: PlanKind.Compiled, CompileGeneration: 3 });
    Check(observation.Operator is { NodeId: 0 });
    Check(observation.Metric.Quality is { Coverage: Coverage.Partial, Freshness: Freshness.Stale });
    Check(observation.Metric.Reading is Unavailable { Reason: MissingReason.NotCaptured });
});

Test("the versioned span points to statement two of the synthetic host batch", () =>
{
    const string selected = "SELECT 2 AS SelectedValue;";
    const string batch = "SELECT 1 AS FirstValue;\n" + selected + "\nSELECT 3 AS LastValue;\n";
    var statement = ObservationJson.Deserialize(Fixture("measured-zero")).Statement!;
    var digest = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(batch)));
    Check(statement.TextDigest == "sha256:" + digest);
    var span = statement.Span!;
    Check(span.Unit == OffsetUnit.Utf16CodeUnits && batch.Substring(span.Start, span.Length) == selected);
});

Test("offline fractional estimate has no runtime sample or invented database", () =>
{
    var observation = RoundTrip("estimated");
    Check(observation.Capture.Target is { Scope: TargetScope.Offline, DatabaseId: null });
    Check(observation.Plan is { Kind: PlanKind.Estimated });
    Check(observation.Metric.Reading is Estimated { Value: 12.75m });
});

Test("reused local identifiers retain distinct capture identities", () =>
{
    var a = ObservationJson.Deserialize(Fixture("measured-zero"));
    var b = ObservationJson.Deserialize(Fixture("unavailable"));
    Check(a.Plan!.Key == b.Plan!.Key && a.Statement!.Key == b.Statement!.Key);
    Check(a.Capture.Target != b.Capture.Target);
    var reset = a with { Capture = a.Capture with { ResetEpoch = "store-a-4" } };
    Check(a != ObservationJson.Deserialize(ObservationJson.Serialize(reset)));
});

Test("identical Query Store IDs in different databases retain their own identity", () =>
{
    var a = ObservationJson.Deserialize(Fixture("measured-zero"));
    var dbB = a.Capture.Target with { DatabaseId = "db-b" };
    var b = a with { Capture = a.Capture with { Target = dbB } };
    var restored = ObservationJson.Deserialize(ObservationJson.Serialize(b));
    Check(a != restored && b == restored);
});

Test("Query Store cannot be written as an unscoped instance metric", () =>
{
    var a = ObservationJson.Deserialize(Fixture("measured-zero"));
    var instance = a.Capture.Target with { Scope = TargetScope.Instance, DatabaseId = null };
    var invalid = a with { Capture = a.Capture with { Target = instance } };
    ExpectInvalid(() => ObservationJson.Serialize(invalid));
});

Test("invalid evidence also fails on write", () =>
{
    var example = ObservationJson.Deserialize(Fixture("measured-zero"));
    var invalid = example with { Metric = example.Metric with { Reading = new Measured(0, -1) } };
    ExpectInvalid(() => ObservationJson.Serialize(invalid));
});

Test("local operator scope and a large counter survive an actual plan", () =>
{
    var example = ObservationJson.Deserialize(Fixture("estimated"));
    var actual = example with
    {
        Plan = example.Plan! with { Kind = PlanKind.Actual, DispatcherPlanKey = "parent-42" },
        Metric = example.Metric with { Name = "actualRows", Reading = new Measured(9007199254740993m, 1) }
    };
    Check(actual == ObservationJson.Deserialize(ObservationJson.Serialize(actual)));
});

Test("instance metric can be scoped without a database, statement or plan", () =>
{
    var point = new UtcRange(DateTime.UnixEpoch, DateTime.UnixEpoch);
    var capture = new CaptureEpoch(new Target("instance-a", TargetScope.Instance, "reader"),
        EvidenceSource.Live, CaptureMode.Manual, point, "UTC");
    var metric = new Metric("memory", MetricUnit.Bytes, ObservationGrain.Snapshot, point,
        new SourceQuality(Coverage.Partial, Freshness.Current), new Unavailable(MissingReason.AccessDenied));
    var observation = new Observation(ObservationJson.SchemaVersion, capture, metric);
    Check(observation == ObservationJson.Deserialize(ObservationJson.Serialize(observation)));
});

Reject("missing numeric value cannot default to zero", "measured-zero",
    o => o["metric"]!["reading"]!.AsObject().Remove("value"));
Reject("missing reason is mandatory", "unavailable",
    o => o["metric"]!["reading"]!.AsObject().Remove("reason"));
Reject("unavailable cannot carry a number", "unavailable",
    o => o["metric"]!["reading"]!["value"] = 0);
Reject("estimate cannot carry a sample count", "estimated",
    o => o["metric"]!["reading"]!["sampleCount"] = 1);
Reject("negative sample count", "measured-zero",
    o => o["metric"]!["reading"]!["sampleCount"] = -1);
Reject("an estimated plan cannot supply runtime observations", "estimated",
    o => o["metric"]!["reading"]!["kind"] = "measured");
Reject("a missing source cannot default to a valid source", "measured-zero",
    o => o["capture"]!.AsObject().Remove("source"));
Reject("a missing unit cannot default to a valid unit", "measured-zero",
    o => o["metric"]!.AsObject().Remove("unit"));
Reject("missing schema version", "measured-zero", o => o.Remove("schemaVersion"));
Reject("reversed capture bounds", "measured-zero",
    o => o["capture"]!["captured"]!["endUtc"] = "2026-12-01T12:00:00Z");
Reject("unspecified observation time zone", "estimated",
    o => o["metric"]!["observed"]!["endUtc"] = "2026-12-01T13:00:01");
Reject("blank target key", "measured-zero", o => o["capture"]!["target"]!["key"] = " ");
Reject("wrong statement for plan", "measured-zero", o => o["plan"]!["statementKey"] = "s1");
Reject("wrong plan for node", "unavailable", o => o["operator"]!["planKey"] = "p2");
Reject("operator without scoped plan", "estimated", o => o.Remove("plan"));
Reject("missing reading kind", "measured-zero", o => o["metric"]!["reading"]!.AsObject().Remove("kind"));
Reject("null quality", "estimated", o => o["metric"]!["quality"] = null);
Reject("numeric unit code", "measured-zero", o => o["metric"]!["unit"] = 0);
Reject("incompatible evidence schema", "unavailable", o => o["schemaVersion"] = 2);
Reject("database scope without database identity", "measured-zero",
    o => o["capture"]!["target"]!.AsObject().Remove("databaseId"));
Reject("a database ID alone cannot make Query Store instance-wide", "measured-zero",
    o => o["capture"]!["target"]!["scope"] = "instance");
Reject("Query Store needs database scope even if an instance alias is present", "measured-zero", o =>
{
    var target = o["capture"]!["target"]!.AsObject();
    target["scope"] = "instance";
    target.Remove("databaseId");
});
Reject("native Query Store IDs cannot be attached to an unidentified database", "estimated",
    o => o["plan"]!["queryStorePlanId"] = 701);
Reject("negative node ID", "unavailable", o => o["operator"]!["nodeId"] = -1);
Reject("unversioned span", "measured-zero", o => o["statement"]!.AsObject().Remove("textDigest"));
Reject("overflowing span", "measured-zero", o => o["statement"]!["span"]!["length"] = int.MaxValue);
Reject("non-UTC capture time", "unavailable",
    o => o["capture"]!["captured"]!["startUtc"] = "2026-12-01T07:02:00-05:00");
Reject("sub-tick differences cannot collapse a reversed time range", "estimated",
    o => o["metric"]!["observed"]!["startUtc"] = "2026-12-01T13:00:00.00000001Z");
Reject("oversize observation", "estimated", o => o["metric"]!["name"] = new string('s', 65537));
Test("observation limit counts UTF-8 bytes", () =>
{
    var json = Fixture("estimated").Replace("file-a", new string('界', 22000));
    Check(json.Length < ObservationJson.MaxObservationBytes);
    ExpectInvalid(() => ObservationJson.Deserialize(json));
});
Reject("compiled operator cannot supply actual rows", "unavailable",
    o => o["metric"]!["reading"] = new JsonObject { ["kind"] = "measured", ["value"] = 0 });
Reject("unit combinations cannot silently change units", "measured-zero",
    o => o["metric"]!["unit"] = "rows, pages");
Reject("two sources cannot be cast to one source", "measured-zero",
    o => o["capture"]!["source"] = "live, planCache");
Reject("whitespace is not an epoch", "measured-zero",
    o => o["capture"]!["resetEpoch"] = " ");
Reject("nonzero estimate below decimal precision cannot become a zero", "estimated",
    o => o["metric"]!["reading"]!["value"] = 1e-29);
Reject("a measured count cannot be rounded to fit a decimal", "measured-zero",
    o => o["metric"]!["reading"]!["value"] = JsonNode.Parse("10000000000000000000000000000.1"));
Test("duplicate values cannot overwrite a measured zero", () =>
{
    var json = Fixture("measured-zero").Replace("\"value\": 0", "\"value\": 0, \"value\": 1");
    ExpectInvalid(() => ObservationJson.Deserialize(json));
});

WorkerTests.Run(Test);
ResponseDoubles.Run(Test);

Console.WriteLine($"{passed} passed, {failed} failed");
return failed == 0 ? 0 : 1;

static string Fixture(string name) =>
    File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", name + ".json"));

static Observation RoundTrip(string name)
{
    string fixture = Fixture(name);
    var value = ObservationJson.Deserialize(fixture);
    string json = ObservationJson.Serialize(value);
    Check(JsonNode.DeepEquals(JsonNode.Parse(fixture), JsonNode.Parse(json)));
    Check(value == ObservationJson.Deserialize(json));
    return value;
}

void Reject(string name, string fixture, Action<JsonObject> change) => Test(name, () =>
{
    var json = JsonNode.Parse(Fixture(fixture))!.AsObject();
    change(json);
    ExpectInvalid(() => ObservationJson.Deserialize(json.ToJsonString()));
});

static void ExpectInvalid(Action action)
{
    try
    {
        action();
        throw new InvalidOperationException("Invalid evidence was accepted.");
    }
    catch (JsonException) { }
}

static void Check(bool condition)
{
    if (!condition) throw new InvalidOperationException("Assertion failed.");
}

void Test(string name, Action check)
{
    try
    {
        check();
        passed++;
        Console.WriteLine($"PASS {name}");
    }
    catch (Exception ex)
    {
        failed++;
        Console.Error.WriteLine($"FAIL {name} ({ex.GetType().Name})");
    }
}
