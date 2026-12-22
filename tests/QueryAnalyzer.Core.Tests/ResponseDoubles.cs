using System.Text.Json.Nodes;
using QueryAnalyzer.Core;
using QueryAnalyzer.Worker;
using static WorkerTests;

// Fixed worker answers from tests/fixtures/responses-v1. Each file is a list of requests with their complete responses.
static class ResponseDoubles
{
    // The names match the evidence source names in the contract.
    public static readonly string[] Names = ["planCache", "queryStore", "showplan"];

    // Fails when no exchange matches, so a double never answers a question it was not written for.
    public static Operation Replay(string name) => (request, emit, _) =>
    {
        var response = Load(name).Single(e => Request(e) is var known && known.Target == request.Target && known.PageToken == request.PageToken)
            .Response.Select(m => WorkerProtocol.DecodeWorker(Bytes(m))).ToList();
        foreach (var batch in response.OfType<BatchMessage>()) emit(batch.Evidence);
        var end = response.OfType<CompletedMessage>().Single();
        return Task.FromResult(new OperationResult(end.Coverage, end.Warnings, end.NextPageToken));
    };

    public static void Run(Action<string, Action> test)
    {
        foreach (string name in Names)
        {
            test($"the {name} double follows the contract", () =>
            {
                string? nextPage = null;
                foreach (var exchange in Load(name))
                {
                    var request = Request(exchange);
                    Check(request.PageToken == nextPage);
                    var end = (CompletedMessage)WorkerProtocol.DecodeWorker(Bytes(exchange.Response[^1]));
                    nextPage = end.NextPageToken;
                    Check(exchange.Response.Count > 1 && end.Coverage == Coverage.Complete == end.Warnings is null);
                    Check(JsonNode.DeepEquals(exchange.Request, Parse(WorkerProtocol.Encode(request))));
                    Check(request.Operation == "double." + name);
                    foreach (var json in exchange.Response)
                    {
                        var message = WorkerProtocol.DecodeWorker(Bytes(json));
                        Check(JsonNode.DeepEquals(json, Parse(WorkerProtocol.Encode(message))));
                        Check((string)json["requestId"]! == request.RequestId);
                        Check(message is CompletedMessage == ReferenceEquals(json, exchange.Response[^1]));
                        if (message is not BatchMessage { Evidence: var evidence }) continue;
                        Check(evidence.Capture.Target == request.Target);
                        Check((string)json["evidence"]!["capture"]!["source"]! == name);
                        // Nothing can be observed after it was collected, even in an interval that is still open.
                        Check(evidence.Rows.All(r => r.Metric.Observed.EndUtc <= evidence.Capture.Captured.EndUtc));
                    }
                }
                Check(nextPage is null);
            });

            test($"every object in the {name} double rejects an unknown field", () =>
            {
                foreach (var exchange in Load(name))
                {
                    RejectEverywhere(exchange.Request, json => WorkerProtocol.DecodeClient(Bytes(json)));
                    foreach (var message in exchange.Response) RejectEverywhere(message, json => WorkerProtocol.DecodeWorker(Bytes(json)));
                }
            });

            test($"every batch in the {name} double needs evidence schema 1", () =>
            {
                var batches = Load(name).SelectMany(e => e.Response).Where(m => (string)m["type"]! == "batch").ToList();
                Check(batches.Count > 1);
                foreach (var batch in batches)
                    foreach (JsonNode? version in new JsonNode?[] { 0, 2, "1", null })
                    {
                        batch["evidence"]!["schemaVersion"] = version;
                        ExpectInvalid(() => WorkerProtocol.DecodeWorker(Bytes(batch)));
                        batch["evidence"]!.AsObject().Remove("schemaVersion");
                        ExpectInvalid(() => WorkerProtocol.DecodeWorker(Bytes(batch)));
                    }
            });

            test($"a worker replays the {name} double unchanged", () =>
            {
                using var worker = Connect();
                foreach (var exchange in Load(name)) ExpectReplay(worker, exchange);
            });
        }

        test("a newer request schema gets a readable refusal and no evidence", () =>
        {
            using var worker = Connect();
            foreach (string name in Names)
            {
                var exchange = Load(name)[0];
                worker.Send(Request(exchange) with { SchemaVersion = 2 });
                Check(worker.Next() is StoppedMessage { Reason: StopReason.IncompatibleSchema } stopped && stopped.Message.Contains("schema 1"));
                ExpectReplay(worker, exchange);
            }
        });

        test("a double does not answer for another target or page", () =>
        {
            using var worker = Connect();
            var request = Request(Load("showplan")[0]);
            foreach (var other in new[] { request with { Target = request.Target with { Key = "file-c" } }, request with { PageToken = "page-9" } })
            {
                worker.Send(other);
                Check(worker.Next() is StoppedMessage { Reason: StopReason.Failed });
            }
        });

        test("cached plan bytes count once and lookups stay apart from executions", () =>
        {
            var rows = Observations("planCache", 0);
            var shared = rows.Where(o => o.Plan!.Handle == "handle-a").ToList();
            Check(shared.Select(o => o.Statement!.Key).Distinct().Count() == 2);
            Check(Values(shared, "planSize").SequenceEqual([81920m]) && Values(shared, "cacheLookups").SequenceEqual([11m]));
            Check(Values(shared, "executionCount").SequenceEqual([10m, 4m]));
            // A measured zero in one entry, and no number at all in the entry without counters.
            Check(Values(shared, "totalCpuTime").SequenceEqual([900000m, 0m]));
            var bare = rows.Where(o => o.Plan!.Handle == "handle-b").ToList();
            Check(Values(bare, "planSize").SequenceEqual([16384m]) && Missing(bare, "executionCount", "totalCpuTime"));
            // The source of the lookup count does not say when counting began.
            Check(rows.Where(o => o.Metric.Name == "cacheLookups").All(o => o.Metric.Observed.StartUtc == o.Metric.Observed.EndUtc));
            // Creation time and generation come from the statement counters, so this plan has neither.
            Check(bare.All(o => o.Plan!.CompileGeneration is null && o.Metric.Observed.StartUtc == o.Metric.Observed.EndUtc));
            Check(Missing(shared, "actualRows"));
        });

        test("Query Store rows give a weighted mean, a separate aborted run and a stated start of data", () =>
        {
            // Only the open interval can have several rows for one plan and outcome. It ends when it was read.
            var open = Observations("queryStore", 0);
            Check(open.All(o => o.Metric.Quality.Coverage == Coverage.Partial && o.Metric.Observed.EndUtc == o.Capture.Captured.StartUtc));
            var regular = open.Where(o => o.Metric.ExecutionType == ExecutionType.Regular).ToList();
            Check(regular.Count == 2 && regular.Select(o => (o.Plan, o.Metric.Observed)).Distinct().Count() == 1);
            var means = regular.Select(o => (Measured)o.Metric.Reading).ToList();
            Check(means.Sum(m => m.Value * m.SampleCount!.Value) / means.Sum(m => m.SampleCount!.Value) == 19_000m);
            Check(open.Single(o => o.Metric.ExecutionType == ExecutionType.Aborted).Metric.Reading is Measured { SampleCount: 1 });
            var older = Observations("queryStore", 1);
            Check(older.Count == 2);
            Check(older[0] is { Plan.QueryStorePlanId: 702, Metric: { Quality.Coverage: Coverage.Complete, Reading: Measured { SampleCount: 5 } } });
            Check(older[1] is { Plan: null, Metric.Reading: Unavailable { Reason: MissingReason.NoCoverage } });
            Check(older[1].Metric.Observed.EndUtc == older[0].Metric.Observed.StartUtc);
        });

        test("Showplan rows keep read, returned, estimated and missing apart", () =>
        {
            var actual = Observations("showplan", 0);
            var scan = actual.Where(o => o is { Statement.Key: "s1", Operator.NodeId: 1 }).ToList();
            Check(Values(scan, "actualRowsRead").SequenceEqual([2_400_000m]) && Values(scan, "actualRows").SequenceEqual([8_100m]));
            Check(scan.Single(o => o.Metric.Name == "estimatedRows").Metric.Reading is Estimated { Value: 7_900 });
            Check(Missing(scan, "logicalReads") && Missing(actual.Where(o => o.Statement!.Key == "s2"), "actualRows"));
            var estimate = Observations("showplan", 1);
            Check(estimate.All(o => o is { Plan.Kind: PlanKind.Estimated, Metric.Reading: not Measured }) && Missing(estimate, "actualRows"));
        });

        // Read by a host that is older than the worker it started.
        test("a newer worker's greeting stays readable", () =>
        {
            Check(WorkerProtocol.DecodeGreetingReply("""{"type":"welcome","protocolVersion":1,"evidenceSchemaVersion":2,"workerBuild":"9.0.0","operations":[],"features":{"a":1}}"""u8)
                is WelcomeMessage { EvidenceSchemaVersion: 2 });
            Check(WorkerProtocol.DecodeGreetingReply("""{"type":"refused","supportedVersions":[2,3],"message":"Install matching versions.","help":["a"]}"""u8)
                is RefusedMessage { SupportedVersions: [2, 3], Message: "Install matching versions." });
        });
    }

    private sealed record Exchange(JsonNode Request, List<JsonNode> Response);

    private static List<Exchange> Load(string name) =>
        [.. JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", "responses-v1", name + ".json")))!
            .AsArray().Select(e => new Exchange(e!["request"]!, [.. e["response"]!.AsArray().Select(m => m!)]))];

    private static RequestMessage Request(Exchange exchange) => (RequestMessage)WorkerProtocol.DecodeClient(Bytes(exchange.Request));

    private static List<Observation> Observations(string name, int exchange) =>
        [.. Load(name)[exchange].Response.Select(m => WorkerProtocol.DecodeWorker(Bytes(m))).OfType<BatchMessage>().SelectMany(b => b.Evidence.ToObservations())];

    private static IEnumerable<decimal> Values(IEnumerable<Observation> rows, string metric) =>
        rows.Where(o => o.Metric.Name == metric).Select(o => o.Metric.Reading).OfType<Measured>().Select(m => m.Value);

    private static bool Missing(IEnumerable<Observation> rows, params string[] metrics) =>
        metrics.All(name => rows.Where(o => o.Metric.Name == name).ToList() is [{ Metric.Reading: Unavailable { Reason: MissingReason.NotCaptured } }]);

    private static void ExpectReplay(WorkerProcess worker, Exchange exchange)
    {
        worker.Send(Request(exchange));
        foreach (var expected in exchange.Response)
            Check(worker.Next() is { } message && JsonNode.DeepEquals(expected, Parse(WorkerProtocol.Encode(message))));
    }

    // Declared here because the runner's own top-level helpers would otherwise hide the shared ones.
    private static void Check(bool condition) => WorkerTests.Check(condition);
    private static void ExpectInvalid(Action action) => WorkerTests.ExpectInvalid(action);

    // Adds one field to one object at a time. The decoder must accept the message before and after.
    private static void RejectEverywhere(JsonNode message, Action<JsonNode> decode)
    {
        foreach (var json in Objects(message).ToList())
        {
            decode(message);
            json["unexpected"] = 1;
            ExpectInvalid(() => decode(message));
            json.Remove("unexpected");
        }
        decode(message);
    }

    private static IEnumerable<JsonObject> Objects(JsonNode? node) => node switch
    {
        JsonObject o => o.Select(p => p.Value).SelectMany(Objects).Prepend(o),
        JsonArray a => a.SelectMany(Objects),
        _ => []
    };
}
