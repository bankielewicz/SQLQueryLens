"""Read-only planning view for the SSMS Query Analyzer starter kit (Python 3.9+)."""
import argparse
import csv
import graphlib
import math
from pathlib import Path


def load(folder, name, key, fields):
    rows, graph = {}, {}
    with (folder / name).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        required = {key, "Sprint", "Predecessors", *fields.split()}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{name} missing columns {', '.join(sorted(missing))}")
        for row in reader:
            code = row[key]
            if not code or code in rows or None in row or None in row.values():
                raise ValueError(f"{name} line {reader.line_num} malformed or duplicate ID {code!r}")
            if not row["Sprint"].isdigit():
                raise ValueError(f"{code} has invalid Sprint")
            rows[code] = row
            graph[code] = row["Predecessors"].split()
    if not rows:
        raise ValueError(f"{name} has no work records")
    for code, deps in graph.items():
        for predecessor in deps:
            if predecessor not in rows:
                raise ValueError(f"{name} {code} has unknown predecessor {predecessor}")
    try:
        graphlib.TopologicalSorter(graph).prepare()
    except graphlib.CycleError as exc:
        raise ValueError(f"{name} dependency cycle " + " -> ".join(exc.args[1])) from None
    return rows, graph


def run(args):
    folder = args.root / "backlog" / "source"
    items, parents = load(folder, "02-items.csv", "ItemID", "ParentEpic PRD Title Acceptance")
    tasks, deps = load(folder, "03-tasks.csv", "TaskID", "ParentItem Role Activity BaseDays Task")
    selected, done = args.scope, set(args.done)
    if selected and selected not in tasks and selected not in items:
        raise ValueError(f"unknown ID {selected!r}. Use a task like F01.1 or an item like F01")
    unknown = done.difference(tasks)
    if unknown:
        raise ValueError("--done accepts task IDs only. Unknown " + ", ".join(sorted(unknown)))
    groups = {p: [] for p in items}
    for code, task in tasks.items():
        p = task["ParentItem"]
        if p not in items or task["Sprint"] != items[p]["Sprint"]:
            raise ValueError(f"{code} has unknown parent or inconsistent sprint for {p}")
        d = float(task["BaseDays"])
        if not math.isfinite(d) or d <= 0:
            raise ValueError(f"{code} has invalid BaseDays")
        groups[p].append(code)
    for p, codes in groups.items():
        if not codes:
            raise ValueError(f"{p} has no tasks")
    # Task links contain the actual verification gates. QA preparation may run ahead.
    blockers = {k: [d for d in links if d not in done] for k, links in deps.items()}
    if selected in tasks:
        show = [selected]
    elif selected in items:
        show = groups[selected]
    else:
        ready = [k for k in tasks if k not in done and not blockers[k]]
        first = min((int(tasks[k]["Sprint"]) for k in ready), default=None)
        show = [k for k in ready if int(tasks[k]["Sprint"]) == first]
    print("Read-only plan. Only --done task IDs count as verified for this invocation.")
    print("Ready means listed dependencies met. Confirm evidence, host access and approvals separately.")
    if not show:
        print("All task IDs supplied via --done. Release approval still requires human review.")
        return
    if not selected:
        print(f"Earliest ready sprint {first} | {len(show)} ready tasks | later sprints excluded")
    print("Sources: backlog/source/02-items.csv and backlog/source/03-tasks.csv")
    for p in dict.fromkeys(tasks[k]["ParentItem"] for k in show):
        item = items[p]
        ref = "docs/PRD.md " + item["PRD"] if item["PRD"] else "Enabler"
        print(f"\n{p}  {item['Title']} | Sprint {item['Sprint']} | {item['ParentEpic']} | {ref}")
        print(f"  backlog/items/{p}.md | Item acceptance: {item['Acceptance']}")
        if parents[p]:
            print("  Engineering predecessor items: " + ", ".join(parents[p]))
        for code in groups[p]:
            if code not in show:
                continue
            row = tasks[code]
            status = "SUPPLIED DONE" if code in done else "BLOCKED" if blockers[code] else "READY"
            print(f"  {code} [{status}] {row['Activity']} | {row['Role']} | {row['BaseDays']} person-days")
            print("    " + row["Task"])
            if deps[code]:
                print("    Immediate prerequisites: " + ", ".join(deps[code]))
            if blockers[code]:
                label = "Prerequisites not supplied" if code in done else "Blocked by"
                print(f"    {label}: " + ", ".join(f"{d} ({tasks[d]['Activity']})" for d in blockers[code]))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path.cwd(), help="Starter kit root (default current directory)")
    cli.add_argument("scope", nargs="?", type=str.upper, help="Task or item ID. Omit for earliest ready sprint")
    cli.add_argument("--done", nargs="+", action="extend", type=str.upper, default=[], metavar="TASK",
                     help="Explicitly verified task IDs. Put the optional scope before this flag")
    args = cli.parse_args()
    try:
        run(args)
    except (ValueError, OSError, csv.Error) as error:
        cli.error(f"{error}. Check --root and the starter kit CSV files")


if __name__ == "__main__":
    main()
