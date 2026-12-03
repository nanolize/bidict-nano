#!/usr/bin/env python3
# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Compare two sets of per-benchmark instruction counts recorded by `./callgrind.py --json`.

Prints a Markdown report of the benchmarks whose count changed by more than --threshold percent,
in either direction, and of the change in their total, followed by a table of every benchmark.
With --github-output, also appends `state` (regression, improved, or ok) and a one-line `summary`
to that file, in the form that GitHub Actions expects of $GITHUB_OUTPUT.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path) -> dict[str, int]:
    # Instruction counts, not callgrind.py's estimate, whose cache-miss terms vary between runs of one revision.
    return {name: result['Ir'] for name, result in json.loads(path.read_text(encoding='utf-8')).items()}


def pct(baseline: int, current: int) -> float:
    return (current - baseline) / baseline * 100


def table(rows: list[tuple[str, int, int, float]]) -> list[str]:
    return [
        '| Benchmark | Baseline | This revision | Change |',
        '| :-- | --: | --: | --: |',
        *(f'| `{name}` | {old:,} | {new:,} | {change:+.2f}% |' for name, old, new, change in rows),
    ]


def names(prefix: str, benchmarks: list[str]) -> list[str]:
    return ['', prefix + ', '.join(f'`{name}`' for name in benchmarks) + '.'] if benchmarks else []


def compare(
    baseline: dict[str, int], current: dict[str, int], threshold: float, total_threshold: float
) -> tuple[str, str, str]:
    """Return the state, a one-line summary, and a Markdown report."""
    # Only benchmarks in both runs are compared, so that adding or removing one does not change the total.
    common = [(name, baseline[name], count) for name, count in current.items() if name in baseline]
    rows = [(*row, pct(*row[1:])) for row in common]
    regressed = sorted((row for row in rows if row[3] > threshold), key=lambda row: -row[3])
    improved = sorted((row for row in rows if row[3] < -threshold), key=lambda row: row[3])
    old_total, new_total = sum(row[1] for row in rows), sum(row[2] for row in rows)
    total = pct(old_total, new_total)
    if regressed or total > total_threshold:
        state = 'regression'
    elif improved or total < -total_threshold:
        state = 'improved'
    else:
        state = 'ok'
    n = len(rows)
    if regressed:
        summary = f'{len(regressed)} of {n} benchmarks regressed by more than {threshold}%'
        if improved:
            summary += f', and {len(improved)} improved'
    elif improved:
        summary = f'{len(improved)} of {n} benchmarks improved by more than {threshold}%'
    else:
        summary = f'none of {n} benchmarks changed by more than {threshold}%'
    summary += f'; their total changed by {total:+.2f}%'
    if abs(total) > total_threshold:
        summary += f', more than {total_threshold}%'
    report = [
        *([*table(regressed + improved), ''] if regressed or improved else []),
        f'Total of the {n} benchmarks in both runs: {old_total:,} → {new_total:,} ({total:+.2f}%).',
        *names('New, so not compared: ', [name for name in current if name not in baseline]),
        *names('In the baseline but not run: ', [name for name in baseline if name not in current]),
        '',
        '<details><summary>All benchmarks</summary>',
        '',
        *table(rows),
        '',
        '</details>',
    ]
    return state, summary, '\n'.join(report) + '\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('baseline', type=Path)
    parser.add_argument('current', type=Path)
    parser.add_argument('--threshold', type=float, required=True, help='percent change in a benchmark to report')
    parser.add_argument('--total-threshold', type=float, required=True, help='percent change in the total to report')
    parser.add_argument('--github-output', type=Path, help='file to append state and summary to')
    args = parser.parse_args()
    state, summary, report = compare(load(args.baseline), load(args.current), args.threshold, args.total_threshold)
    print(report, end='')
    if args.github_output:
        with args.github_output.open('a', encoding='utf-8') as f:
            f.write(f'state={state}\nsummary={summary}\n')


if __name__ == '__main__':
    main()
