# Plans and rewrites

Part of the [diagnostic guide](README.md). Read its [rules for every finding](README.md#rules-for-every-finding) first. Codes in brackets link to the [source list](sources.md).

This page matters first, because R1 reads plans and R2 verifies rewrites. The rest of the guide supports R3 and later.

- [Reading a plan](#reading-a-plan)
- [Query patterns worth a finding](#query-patterns-worth-a-finding)
- [Starting list of edge cases](#starting-list-of-edge-cases)
- [Comparing two results](#comparing-two-results)
- [Comparing speed fairly](#comparing-speed-fairly)

## Reading a plan

### DG-60 Cost percentages

- **Usually means:** The optimizer's estimate. An actual plan still shows estimated cost.
- **Often misread as:** Where the time went. In one plan a scan that took 0.002 seconds carried 99 percent of the cost, while the work of a function was hidden [PLAN-02](sources.md#plan-02).
- **Do not conclude:** That a rewrite is faster because its cost is lower [PLAN-01](sources.md#plan-01).
- **Serves:** PLN-04.

### DG-61 Operator times

- **Read them by mode.** In row mode, an operator's time includes the operators below it [PLAN-04](sources.md#plan-04). In batch mode it covers only itself [PLAN-05](sources.md#plan-05).
- **Do not do:** Add or subtract times in a plan that mixes both modes.
- **Serves:** PLN-03, PLN-04.

### DG-62 Many rows read, few returned

- **Evidence:** Rows read and rows returned for the same operator, in an actual plan.
- **Usually means:** A filter is applied after the rows are read. This can happen in a seek [PLAN-06](sources.md#plan-06) and in a key lookup [PLAN-07](sources.md#plan-07).
- **Often misread as:** An efficient plan, because it shows a seek.
- **Check next:** Compare the seek condition, the remaining filter and the key order of the index.
- **If confirmed:** Change the condition or the index. Every extra index adds work to writes.
- **Serves:** PLN-03, DEV-02. This is the DailySales finding in R1.

### DG-63 Estimated rows far from actual rows

- **Evidence:** Both figures, compared for the same number of executions.
- **Often misread as:** Proof of old statistics. Kimberly Tripp warns that a plan built for other parameter values is a common alternative. Updating statistics can also replace the plan, in later versions only if data has changed. That can hide the real cause [PLAN-23](sources.md#plan-23).
- **Also consider:** Local variables [PLAN-14](sources.md#plan-14), values newer than the statistics [PLAN-22](sources.md#plan-22), table variables [PLAN-27](sources.md#plan-27), or multi-statement table functions, which get a fixed guess of 100 rows unless interleaved execution applies [PLAN-28](sources.md#plan-28).
- **Check next:** Compiled and runtime parameter values, then the age and sample of the statistics.
- **Serves:** PLN-03, ADV-05.

### DG-64 Hidden type conversions

- **Evidence:** Declared types of the column and the value.
- **Usually means:** SQL Server converts the type with lower precedence [PLAN-57](sources.md#plan-57). If that is the column, an index may not be used for a seek.
- **Do not conclude:** That there is no conversion because the plan shows none. Paul White found joins where nothing in the plan showed it [PLAN-08](sources.md#plan-08).
- **R1 limit:** A plan does not state the declared type of a column, so confidence stays at medium until U39 can check it.
- **Serves:** DEV-02.

### DG-65 Missing index suggestions

- **Usually means:** A lead to investigate.
- **Do not conclude:** The key order. Suggestions do not say which column goes first, and they never propose filtered or unique indexes [PLAN-12](sources.md#plan-12).
- **Check next:** Existing indexes that overlap, and the write load.
- **Serves:** ADV-04.

### DG-66 One query, several plans or very uneven times

- **Usually means:** Different parameter values need different plans.
- **Also consider:** Blocking, different SET options [PLAN-13](sources.md#plan-13), or more data.
- **Version matters:** SQL Server 2022 can keep several plans for equality conditions [PLAN-17](sources.md#plan-17). SQL Server 2025 adds plans for optional parameters [PLAN-16](sources.md#plan-16). The compatibility level alone does not prove that either is active.
- **If confirmed:** Recompiling adds processor time to every run [PLAN-15](sources.md#plan-15). Forcing a plan does not guarantee exactly that plan [PLAN-18](sources.md#plan-18).
- **Serves:** DBA-04, TST-05, CAC-05.

## Query patterns worth a finding

| Pattern | What the evidence supports | What it does not prove |
| --- | --- | --- |
| Function around a column | It can turn a seek into a scan [PLAN-24](sources.md#plan-24) | That every function does. Check the plan |
| `LIKE` starting with a wildcard | It cannot seek on that column [PLAN-25](sources.md#plan-25) | That the query is slow |
| Scalar function | It runs once per row and prevents a parallel plan, unless SQL Server inlines it [PLAN-26](sources.md#plan-26) | That version 2019 or later fixed it |
| Table variable | It has no column statistics [PLAN-27](sources.md#plan-27) | That a temporary table is always better |
| Common table expression used twice | Its query runs again for each use [PLAN-29](sources.md#plan-29) | That the result is stored |
| `NOLOCK` | It can return uncommitted, repeated or missing rows [PLAN-30](sources.md#plan-30) | That it is safe for reports |
| Cursor with default options | It ran several times slower than `LOCAL FAST_FORWARD` in one 2012 test [PLAN-31](sources.md#plan-31) | That one option is always best |
| `MERGE` | Hugo Kornelis advises against a `DELETE` action and temporal tables, not against `MERGE` in general [PLAN-32](sources.md#plan-32) | That replacing it is safe |
| Join plus `DISTINCT` to test existence | `EXISTS` never creates the duplicates [PLAN-33](sources.md#plan-33) | That every `DISTINCT` is wrong |

## Starting list of edge cases

A rewrite stays Inconclusive until it has been tested on the edge cases required for its query. The project owner approved this starting list, and the rule for who chooses, on 22 December 2026.

**None of these examples has been run in SQL Server.** Two Claude agents worked them out by hand, one after the other. A case becomes required only after its example has been run on the test lab (F02) and behaves as described. Correct or drop any that do not.

### Who chooses

1. Query Analyzer compares the two versions and marks each case below whose pattern appears in either one.
2. The person running the test confirms the list and may add cases.
3. Removing a case needs a reason, which is stored with the result.
4. If the test data has no matching rows, the case is **not tested** and the result is Inconclusive.

### Cases where the two versions give different results

| Case | Version A | Version B | Rows to include | A gives | B gives | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Next midnight | `d >= @Day AND d < DATEADD(day, 1, @Day)` | `d BETWEEN @Day AND DATEADD(day, 1, @Day)` | `@Day date` = 2026-01-31. `d datetime2` = 2026-02-01 00:00 | 0 rows | 1 row | [PLAN-36](sources.md#plan-36) |
| Last day cut short | `d >= '20260101' AND d < '20260201'` | `d BETWEEN '20260101' AND '20260131'` | `d datetime2` = 2026-01-31 14:00 | 1 row | 0 rows | [PLAN-36](sources.md#plan-36) |
| End of day rounds up (`datetime`) | `d < '20260201'` | `d <= '20260131 23:59:59.999'` | `d datetime` = 2026-02-01 00:00:00.000 | 0 rows | 1 row | [PLAN-34](sources.md#plan-34) |
| Last fraction of a second (`datetime2`) | `d < '20260201'` | `d <= '20260131 23:59:59.997'` | `d datetime2(7)` = 2026-01-31 23:59:59.9980000 | 1 row | 0 rows | [PLAN-35](sources.md#plan-35) |
| Last possible date | `DATEDIFF(day, d, @Day) = 0` | `d >= @Day AND d < DATEADD(day, 1, @Day)` | `@Day date` and `d date`, both 9999-12-31 | 1 row | Overflow error | Our reasoning. See [PRD](../PRD.md), page 13 |
| Time zone offset dropped | `dto >= '2026-01-01 00:00 +00:00'` | `CAST(dto AS datetime2) >= '2026-01-01'` | 2026-01-01 00:30 +02:00 | 0 rows | 1 row | [PLAN-37](sources.md#plan-37) |
| `NULL` in a `NOT IN` list | `NOT EXISTS` | `NOT IN` | Left 1, 2. Right 1, `NULL` | The row 2 | No rows | [PLAN-38](sources.md#plan-38) |
| `NULL` on the left of `NOT IN` | `NOT EXISTS` | `NOT IN` | Left `NULL`, 2. Right 1 | The rows `NULL` and 2 | The row 2 | [PLAN-38](sources.md#plan-38) |
| "Everything else" with `NULL` | `s <> 'A' OR s IS NULL` | `NOT (s = 'A')` | 'A', 'B', `NULL` | 2 rows | 1 row | [PLAN-39](sources.md#plan-39) |
| Outer join filter moved | `LEFT JOIN`, filter in `ON` | `LEFT JOIN`, filter in `WHERE` | Customers 1 and 2. One open order, for customer 1 | 2 rows | 1 row | [PLAN-40](sources.md#plan-40) |
| Counting an outer join | `LEFT JOIN` per customer, `COUNT(o.id)` | `LEFT JOIN` per customer, `COUNT(*)` | A customer with no orders | 0 | 1 | [PLAN-41](sources.md#plan-41) |
| Total repeated by a join | `SUM(freight)` from orders | The same after joining order lines | One order, freight 10, two lines | 10 | 20 | [PLAN-42](sources.md#plan-42) |
| Average with `NULL` | `AVG(v)` | `SUM(v) / COUNT(*)` | Decimal 5.0 and `NULL` | 5.0 | 2.5 | [PLAN-43](sources.md#plan-43) |
| Total of nothing | `SELECT COUNT(*)` | The same with `GROUP BY k` | No rows | One row, 0 | No rows | [PLAN-44](sources.md#plan-44) |
| `EXISTS` turned into a join | `EXISTS` | `INNER JOIN` | One customer, two orders | 1 row | 2 rows | [PLAN-33](sources.md#plan-33) |
| `DISTINCT` added to repair it | `EXISTS`, selecting the name | `JOIN` with `DISTINCT` name | Two customers named Ann, one order each | 2 rows | 1 row | [PLAN-33](sources.md#plan-33) |
| `UNION` and `UNION ALL` | `UNION ALL` | `UNION` | 1 on both sides | 2 rows | 1 row | [PLAN-45](sources.md#plan-45) |
| Running total with equal dates | `SUM(x) OVER (ORDER BY d)` | The same with `ROWS UNBOUNDED PRECEDING` | Two rows on one date, 10 and 20 | 30, 30 | 10, 30 or 20, 30 | [PLAN-47](sources.md#plan-47) |
| `LAST_VALUE` | Default frame | Frame over all rows | Day 1 is 10, day 2 is 20 | 10, 20 | 20, 20 | [PLAN-47](sources.md#plan-47) |
| Upper and lower case | Case-insensitive comparison with 'abc' | Case-sensitive comparison | 'abc', 'ABC' | 2 rows | 1 row | [PLAN-54](sources.md#plan-54) |
| Trailing space | `v = 'abc '` | `v LIKE 'abc '` | `v varchar(10)` = 'abc' | 1 row | 0 rows | [PLAN-48](sources.md#plan-48) |
| Text compared with a number | `code = 123` | `code = '123'` | `code varchar(10)`: '00123', '123' | 2 rows | 1 row | [PLAN-57](sources.md#plan-57) |
| Whole-number division | `1.0 * hits / total` | `hits / total` | `int` values 1 and 2 | 0.5 | 0 | [PLAN-49](sources.md#plan-49) |
| Lost decimal places | `a * b` as `decimal(18,10)` | `a * b` as `decimal(38,10)` | 0.0000001 for both | 0.00000000000001 | 0.000000 | [PLAN-50](sources.md#plan-50) |
| `ISNULL` and `COALESCE` | `ISNULL(@a, 'abcdef')` | `COALESCE(@a, 'abcdef')` | `@a varchar(3)` = `NULL` | 'abc' | 'abcdef' | [PLAN-51](sources.md#plan-51) |

### Situations without a fixed answer

| Situation | What can happen | Proposed handling |
| --- | --- | --- |
| `TOP`, paging or `ROW_NUMBER` with ties | A different plan may return a different row [PLAN-46](sources.md#plan-46) | Ask for a unique order. Otherwise Inconclusive |
| No `ORDER BY` | Any order is allowed [PLAN-46](sources.md#plan-46) | Compare without order |
| `NEWID()` or similar anywhere in the query | Each use of a repeated CTE can give another value [PLAN-52](sources.md#plan-52). By our reasoning, so can each run | Refuse the comparison and say why |
| Subquery inside `COALESCE` | It can run twice, and data can change between the two [PLAN-51](sources.md#plan-51) | Test on a fixed copy of the data |
| `ANSI_NULLS` off | `col = NULL` can match rows [PLAN-39](sources.md#plan-39) | Record the setting for both versions. Refuse if they differ |
| `LIKE` with `%`, `_` or `[` in the value | The value acts as a pattern | Test a value that contains each one |
| Current date or time in the query | Results depend on when each version runs | Replace it with one fixed value for the test |

### Always include

- An empty input, such as a day with no rows.
- `NULL` in every column that allows it and is used in a filter, join or total.
- Duplicate rows.
- The first and last moment of a date range, and the first moment after it.

## Comparing two results

This procedure is our design, built on how the operators are documented. TST-03 already asks for most of it.

1. Compare column names, order, types, precision, collation and whether `NULL` is allowed.
2. Group each result by all columns with `COUNT(*)`, then compare with `EXCEPT` in both directions. `EXCEPT` alone returns distinct rows [PLAN-53](sources.md#plan-53), so `{1, 1, 2}` and `{1, 2, 2}` would look the same.
3. Where case, accents or trailing spaces matter, group and compare the text as bytes. Otherwise the grouping itself merges values that the collation treats as equal [PLAN-54](sources.md#plan-54).
4. Compare the full order of rows only if `ORDER BY` is unique [PLAN-46](sources.md#plan-46). Otherwise still check that both results are sorted by the same columns in the same direction.
5. Never accept a match from checksums. They can miss a difference [PLAN-55](sources.md#plan-55).
6. Run both versions on the same copy of the data, with the same settings. Compare errors as well as rows.

A pass means that no difference was found for these inputs and this data.

## Comparing speed fairly

- **Settings:** Record version, compatibility level, SET options and parameter values for each run. A different setting can select a different plan [PLAN-13](sources.md#plan-13).
- **Order:** Alternate the versions and leave out a warm-up run, as TST-02 requires. We found no source to cite for this.
- **Time:** Record processor time and elapsed time. Processor time above elapsed time means that the query ran in parallel [PLAN-59](sources.md#plan-59).
- **Client:** Elapsed time includes a client that is slow to take rows [PLAN-60](sources.md#plan-60). Handle the results in the same way for both.
- **Plans:** Capture plans in separate runs. In one 2013 stress test, collecting every actual plan on the server slowed the workload by about 30 percent [PLAN-58](sources.md#plan-58).
- **Cold cache:** `DBCC DROPCLEANBUFFERS` is the documented way to test with an empty data cache [PLAN-56](sources.md#plan-56). It affects the whole server, so never use it on a shared or production server. Query Analyzer never runs it.
- **Do not conclude:** "Faster" from one run, from estimated cost or from different settings.
