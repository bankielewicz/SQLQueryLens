"""Verify the Phase 1 plan. No network, database, or application builds."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'backlog' / 'source'
BASELINE = ROOT / 'docs' / '03-phase-1'  # frozen v1.0 CSVs
RELEASES = ['R1 Offline MVP', 'R2 Verified rewrites', 'R3 Live evidence and pilot']
ROLE_DAYS = 8  # planned days per role in one sprint


def read(name, key, folder=DATA):
    with (folder / name).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    by_id = {r[key]: r for r in rows}
    if len(rows) != len(by_id) or '' in by_id:
        raise ValueError(f'Duplicate or missing key in {name}')
    return by_id


def check_order(rows):
    pending = set()
    seen = set()

    def visit(k):
        if k in seen:
            return
        if k in pending:
            raise ValueError(f'Cycle through {k}')
        pending.add(k)
        for prev in rows[k]['Predecessors'].split():
            if prev not in rows:
                raise ValueError(f'{k} refers to unknown predecessor {prev}')
            if int(rows[prev]['Sprint']) > int(rows[k]['Sprint']):
                raise ValueError(f'{k} needs a later sprint')
            visit(prev)
        pending.remove(k)
        seen.add(k)

    for k in rows:
        visit(k)


def check_baseline(coverage, items, tasks):
    """Every v1.0 ID stays in the plan, so earlier evidence keeps its meaning."""
    for name, key, rows in (('06-coverage.csv', 'ID', coverage), ('02-items.csv', 'ItemID', items),
                            ('03-tasks.csv', 'TaskID', tasks)):
        lost = read(name, key, BASELINE).keys() - rows.keys()
        if lost:
            raise ValueError(f'Baseline IDs missing from {name}: {", ".join(sorted(lost))}')


def check_releases(items):
    for k, row in items.items():
        if row['Release'] not in RELEASES:
            raise ValueError(f'Unknown release on {k}')
        for prev in row['Predecessors'].split():
            if RELEASES.index(items[prev]['Release']) > RELEASES.index(row['Release']):
                raise ValueError(f'{k} needs {prev} from a later release')


def check_derived(items, tasks):
    """The dependency list, item links, sprint totals and index follow from items and tasks."""
    expected = {('Item', p, k) for k, r in items.items() for p in r['Predecessors'].split()}
    expected |= {('Task', p, k) for k, r in tasks.items() for p in r['Predecessors'].split()}
    with (DATA / '04-dependencies.csv').open(encoding='utf-8-sig', newline='') as f:
        actual = {(r['Level'], r['Predecessor'], r['Successor']) for r in csv.DictReader(f)}
    if actual != expected:
        raise ValueError(f'Dependency list mismatch: {sorted(actual ^ expected)[:3]}')
    index = (ROOT / 'backlog' / 'index.md').read_text(encoding='utf-8')
    load = {}
    for k, row in items.items():
        linked = {tasks[p]['ParentItem'] for t in tasks.values() if t['ParentItem'] == k
                  for p in t['Predecessors'].split()} - {k}
        if linked != set(row['Predecessors'].split()):
            raise ValueError(f'Item and task predecessors disagree on {k}')
        if f'](items/{k}.md)' not in index:
            raise ValueError(f'{k} is missing from the index')
    for t in tasks.values():
        slot = (t['Sprint'], t['Role'])
        load[slot] = load.get(slot, 0) + float(t['BaseDays'])
    over = [s for s, days in load.items() if days > ROLE_DAYS]
    if over:
        raise ValueError(f'More than {ROLE_DAYS} planned days for {over}')
    for sprint, row in read('05-sprints.csv', 'Sprint').items():
        if float(row['TotalDays']) != sum(d for (s, _), d in load.items() if s == sprint):
            raise ValueError(f'Sprint {sprint} total mismatch')


def main():
    coverage = read('06-coverage.csv', 'ID')
    items = read('02-items.csv', 'ItemID')
    tasks = read('03-tasks.csv', 'TaskID')
    if (len(coverage), len(items), len(tasks)) != (35, 51, 250):
        raise ValueError('Expected the Phase 1 plan 1.1 counts')
    check_baseline(coverage, items, tasks)
    check_order(items)
    check_order(tasks)
    check_releases(items)
    check_derived(items, tasks)
    for key, row in coverage.items():
        linked = {k for k, item in items.items() if item['PRD'] == key}
        if not linked or linked != set(row['Items'].split(', ')):
            raise ValueError(f'Coverage mismatch for {key}')
    for task_id, task in tasks.items():
        parent = items[task['ParentItem']]
        if parent['Sprint'] != task['Sprint'] or parent['PRD'] != task['PRD']:
            raise ValueError(f'Parent mismatch for {task_id}')
    for k, row in items.items():
        card = (ROOT / 'backlog' / 'items' / (k + '.md')).read_text(encoding='utf-8')
        children = [t for t in tasks.values() if t['ParentItem'] == k]
        if not children or any(t['TaskID'] not in card or t['Task'] not in card for t in children):
            raise ValueError(f'Missing task on {k}')
        if row['Release'] not in card:
            raise ValueError(f'Missing release on {k}')
        if row['PRD'] and row['PRD'] not in coverage:
            raise ValueError(f'Unexpected source requirement on {k}')
        if sum(float(t['BaseDays']) for t in children) != float(row['TotalDays']):
            raise ValueError(f'Effort mismatch on {k}')
    print('Planning check passed. 35 P1 requirements, 51 cards, 250 tasks. No host or SQL tests ran.')


if __name__ == '__main__':
    main()
