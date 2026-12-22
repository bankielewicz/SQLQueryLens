namespace QueryAnalyzer.Core;

// Metric rows that share one capture and at most one statement and plan.
// Each row together with this header is one version 1 observation.
public sealed record EvidenceBatch(
    int SchemaVersion,
    CaptureEpoch Capture,
    IReadOnlyList<EvidenceRow> Rows,
    Statement? Statement = null,
    Plan? Plan = null)
{
    // A node without a plan expands to an empty plan key, which validation rejects.
    public IEnumerable<Observation> ToObservations() => Rows.Select(row => new Observation(SchemaVersion, Capture, row.Metric,
        Statement, Plan, row.NodeId is { } node ? new PlanOperator(Plan?.Key ?? "", node) : null));
}

public sealed record EvidenceRow(Metric Metric, int? NodeId = null);
