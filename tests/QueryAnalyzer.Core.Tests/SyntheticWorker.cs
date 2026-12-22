using QueryAnalyzer.Core;
using QueryAnalyzer.Worker;

// Operations that exist only to exercise the protocol. The shipped worker does not contain them.
static class SyntheticWorker
{
    public const string Secret = "SELECT 'secret-literal'";
    public static readonly Target Offline = new("file-a", TargetScope.Offline, "local");

    public static int Run() => WorkerHost.RunOnStandardStreams(new Dictionary<string, Operation>
    {
        ["double.planCache"] = ResponseDoubles.Replay("planCache"),
        ["double.queryStore"] = ResponseDoubles.Replay("queryStore"),
        ["double.showplan"] = ResponseDoubles.Replay("showplan"),
        ["synthetic.pages"] = Pages,
        ["synthetic.stream"] = async (_, emit, cancel) =>
        {
            while (true)
            {
                emit(Batch(Offline, 1));
                await Task.Delay(5, cancel);
            }
        },
        ["synthetic.floods"] = (_, emit, _) =>
        {
            while (true) emit(Batch(Offline, 100));
        },
        ["synthetic.emitsAfterCancel"] = (_, emit, _) =>
        {
            while (true)
            {
                try { emit(Batch(Offline, 1)); }
                catch (Exception) { Thread.Sleep(1); }
            }
        },
        ["synthetic.throwsOnCancel"] = async (_, _, cancel) =>
        {
            cancel.Register(() => throw new FormatException(Secret));
            await Task.Delay(Timeout.Infinite, cancel);
            return new OperationResult(Coverage.Complete);
        },
        ["synthetic.blocksOnCancel"] = async (_, _, cancel) =>
        {
            cancel.Register(() => Thread.Sleep(Timeout.Infinite));
            await Task.Delay(Timeout.Infinite, CancellationToken.None);
            return new OperationResult(Coverage.Complete);
        },
        ["synthetic.exitsOnCancel"] = async (_, _, cancel) =>
        {
            cancel.Register(() => Environment.Exit(9));
            await Task.Delay(Timeout.Infinite, CancellationToken.None);
            return new OperationResult(Coverage.Complete);
        },
        ["synthetic.ignoresCancel"] = (_, _, _) =>
        {
            while (true) Thread.Sleep(50);
        },
        ["synthetic.swallowsCancel"] = async (_, emit, _) =>
        {
            try
            {
                while (true)
                {
                    emit(Batch(Offline, 1));
                    await Task.Delay(5, CancellationToken.None);
                }
            }
            catch (OperationCanceledException) { }
            return new OperationResult(Coverage.Complete);
        },
        ["synthetic.throws"] = (_, _, _) => throw new FormatException(Secret),
        ["synthetic.invalidEvidence"] = (_, emit, _) =>
        {
            var batch = Batch(Offline, 1);
            emit(batch with { Plan = batch.Plan! with { Kind = PlanKind.Estimated } });
            return Done();
        },
        ["synthetic.swallowsInvalidEvidence"] = (_, emit, _) =>
        {
            try { emit(Batch(Offline, 0)); }
            catch (System.Text.Json.JsonException) { }
            return Done();
        },
        ["synthetic.swallowsNullBatch"] = (_, emit, _) =>
        {
            try { emit(null!); }
            catch (Exception) { }
            return Done();
        },
        ["synthetic.swallowsNullRows"] = (_, emit, _) =>
        {
            try { emit(Batch(Offline, 1) with { Rows = null! }); }
            catch (Exception) { }
            return Done();
        },
        ["synthetic.noResult"] = (_, _, _) => Task.FromResult<OperationResult>(null!),
        ["synthetic.wrongTarget"] = (_, emit, _) =>
        {
            emit(Batch(Offline with { Key = "file-b" }, 1));
            return Done();
        },
        ["synthetic.blankWarning"] = (_, _, _) => Task.FromResult(new OperationResult(Coverage.Complete, [" "])),
        ["synthetic.brokenWarnings"] = (_, _, _) => Task.FromResult(new OperationResult(Coverage.Complete, new BrokenList())),
        ["synthetic.writesConsole"] = (_, emit, _) =>
        {
            Console.WriteLine("stray text");
            emit(Batch(Offline, 1));
            return Done();
        },
        ["synthetic.exits"] = (_, _, _) =>
        {
            Environment.Exit(9);
            return Done();
        },
        ["synthetic.volume"] = (_, emit, _) =>
        {
            for (int sent = 0; sent < 40_000; sent += 500) emit(Batch(Offline, 500, sent));
            return Done();
        }
    });

    private static Task<OperationResult> Pages(RequestMessage request, Action<EvidenceBatch> emit, CancellationToken cancel)
    {
        bool last = request.PageToken == "page-2";
        for (int i = 0; i < 3; i++) emit(Batch(request.Target, 4, i * 4));
        return Task.FromResult(last
            ? new OperationResult(Coverage.Complete)
            : new OperationResult(Coverage.Partial, ["More rows are available."], "page-2"));
    }

    private static Task<OperationResult> Done() => Task.FromResult(new OperationResult(Coverage.Complete));

    private sealed class BrokenList : IReadOnlyList<string>
    {
        public int Count => 1;
        public string this[int index] => throw new FormatException(Secret);
        public IEnumerator<string> GetEnumerator() => throw new FormatException(Secret);
        System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => GetEnumerator();
    }

    // Eight metrics per node, like a plan operator with estimates and runtime counters.
    public static EvidenceBatch Batch(Target target, int rows, int first = 0)
    {
        var at = new UtcRange(DateTime.UnixEpoch, DateTime.UnixEpoch);
        var quality = new SourceQuality(Coverage.Complete, Freshness.Unknown);
        return new EvidenceBatch(ObservationJson.SchemaVersion,
            new CaptureEpoch(target, EvidenceSource.Showplan, CaptureMode.Import, at, "UTC"),
            [.. Enumerable.Range(first, rows).Select(i => new EvidenceRow(
                new Metric("metric" + i % 8, MetricUnit.Rows, ObservationGrain.Execution, at, quality, new Measured(i, 1)), i / 8))],
            new Statement("s1"), new Plan("p1", "s1", PlanKind.Actual));
    }
}
