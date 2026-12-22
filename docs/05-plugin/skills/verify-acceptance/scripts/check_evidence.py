"""Check the 44-row Phase 1 evidence index. Does not verify signatures or approve release."""
import argparse
import csv
import re
from pathlib import Path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('evidence', type=Path)
    cli.add_argument('--candidate', required=True, help='expected SHA-256 of the signed candidate')
    args = cli.parse_args()
    if not re.fullmatch(r'[0-9a-fA-F]{64}', args.candidate):
        cli.error('Supply a 64-character hexadecimal SHA-256.')
    checks = Path(__file__).resolve().parents[1] / 'references' / 'checks.csv'
    try:
        with checks.open(encoding='utf-8-sig', newline='') as f:
            expected = {r['ID'] for r in csv.DictReader(f, strict=True)}
        if len(expected) != 44:
            cli.error('This checker expects the 44 entries in the v1.0 matrix.')
        with args.evidence.open(encoding='utf-8-sig', newline='') as f:
            rd = csv.DictReader(f, strict=True)
            fields = ['ID','Status','CandidateSHA256','EvidenceRef','Reviewer','FixtureOrBuild']
            if rd.fieldnames != fields:
                cli.error('Use the template column order and names.')
            seen, problems = set(), []
            for row in rd:
                if None in row or None in row.values():
                    cli.error(f'Malformed row {rd.line_num}')
                key = row['ID'].strip()
                if key not in expected or key in seen:
                    problems.append('Unexpected or duplicate ID at row ' + str(rd.line_num))
                    continue
                seen.add(key)
                if row['Status'].strip().lower() != 'pass':
                    problems.append(key + ' has no recorded pass')
                    continue
                if row['CandidateSHA256'].strip().lower() != args.candidate.lower():
                    problems.append(key + ' candidate mismatch')
                for field in fields[3:]:
                    if row[field].strip().lower() in {'','pending','unknown','none','n/a','tbd','-'}:
                        problems.append(key + ' missing ' + field)
            problems.extend('Missing ' + key for key in sorted(expected - seen))
    except (OSError, csv.Error, UnicodeError) as e:
        cli.error(str(e))
    if problems:
        print('HOLD: evidence index incomplete')
        print(*problems, sep=chr(10))
        return 1
    print('44 records match the supplied build. Inspect evidence and signatures. No release approval granted.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
