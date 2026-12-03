#!/usr/bin/env python3

# Based on https://github.com/pythonspeed/cachegrind-benchmarking/blob/main/cachegrind.py
"""
Run pytest-benchmark benchmarks under Callgrind, and estimate each one's cost from what it executes.

License: https://opensource.org/licenses/MIT

## Features

* Counts only each benchmark's timed calls: not its setup or teardown, nor pytest itself.
* Disables ASLR.
* Sets consistent cache sizes.
* Combines instruction and cache counts into a single performance metric per benchmark.

For more information on the metric see the detailed write up at:

https://pythonspeed.com/articles/consistent-benchmarking-in-ci/

## Usage

$ ./callgrind.py [--json PATH] pytest -p callgrind --benchmark-timer=callgrind.timer ...

This module is also the pytest plugin that the `-p callgrind` loads, and provides the timer that
`--benchmark-timer=callgrind.timer` selects. Only benchmarks that use benchmark.pedantic() are
supported (see timer() below), and pytest must not distribute them to other processes (e.g. with
pytest-xdist), since only the process that Valgrind starts is measured.

Make sure to set PYTHONHASHSEED to a fixed value (e.g. `export PYTHONHASHSEED=1234`).

Copyright © 2020, Hyphenated Enterprises LLC.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import mmap
import os
import platform
import struct
import subprocess as sp
import sys
import time
import typing as t
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


#: Set for the command that main() runs under Callgrind. Without it the plugin below does nothing.
ACTIVE_ENV_VAR = 'CALLGRIND_PY_ACTIVE'
ACTIVE = bool(os.environ.get(ACTIVE_ENV_VAR))

# Valgrind client requests, from callgrind.h: VG_USERREQ_TOOL_BASE('C', 'T') and those numbered from it.
_ZERO_STATS = 0x43540001
_TOGGLE_COLLECT = 0x43540002
_DUMP_STATS_AT = 0x43540003
_START_INSTRUMENTATION = 0x43540004
_STOP_INSTRUMENTATION = 0x43540005

#: Machine code for `size_t request(size_t args[6], size_t default)`: what valgrind.h's
#: VALGRIND_DO_CLIENT_REQUEST_EXPR() compiles to. Returns *default* when not running under Valgrind.
_CLIENT_REQUEST_CODE = {
    'x86_64': bytes.fromhex(
        '4889f8'  # mov rax, rdi   ; the request
        '4889f2'  # mov rdx, rsi   ; the default reply
        '48c1c703'  # rol rdi, 3
        '48c1c70d'  # rol rdi, 13
        '48c1c73d'  # rol rdi, 61
        '48c1c733'  # rol rdi, 51
        '4887db'  # xchg rbx, rbx  ; rdx = client_request(rax)
        '4889d0'  # mov rax, rdx
        'c3'  # ret
    ),
    'aarch64': struct.pack(
        '<9I',
        0xAA0003E4,  # mov x4, x0          ; the request
        0xAA0103E3,  # mov x3, x1          ; the default reply
        0x93CC0D8C,  # ror x12, x12, #3
        0x93CC358C,  # ror x12, x12, #13
        0x93CCCD8C,  # ror x12, x12, #51
        0x93CCF58C,  # ror x12, x12, #61
        0xAA0A014A,  # orr x10, x10, x10   ; x3 = client_request(x4)
        0xAA0303E0,  # mov x0, x3
        0xD65F03C0,  # ret
    ),
}


def _make_client_request() -> t.Callable[[int, int], int]:
    machine = platform.machine()
    if machine not in _CLIENT_REQUEST_CODE:
        raise RuntimeError(f'callgrind.py does not support {machine}')
    code = _CLIENT_REQUEST_CODE[machine]
    page = mmap.mmap(-1, len(code), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    page.write(code)
    address = ctypes.addressof(ctypes.c_char.from_buffer(page))
    func = ctypes.CFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t)(address)

    # _page keeps the code mapped: func holds only its address.
    def client_request(request: int, arg: int = 0, _page: mmap.mmap = page) -> int:
        return func((ctypes.c_size_t * 6)(request, arg), 0)

    return client_request


_client_request = _make_client_request() if ACTIVE else None
_timer_calls = 0


# Callgrind starts with instrumentation and event collection off (see run_with_callgrind()).
# Instrumentation stays on for the whole test loop: Callgrind 3.22 corrupts the dumps after the
# first if it is switched off and on again.
@pytest.hookimpl(wrapper=True)
def pytest_runtestloop() -> t.Generator[None, object, object]:
    if _client_request is None:
        return (yield)
    _client_request(_START_INSTRUMENTATION)
    try:
        return (yield)
    finally:
        _client_request(_STOP_INSTRUMENTATION)


def timer() -> float:
    """Return time.perf_counter(), first toggling Callgrind's event collection.

    pytest-benchmark calls its timer right before and after each round of timed calls, and for a
    benchmark.pedantic() benchmark nowhere else, so exactly the timed calls are collected.
    """
    global _timer_calls
    if _client_request is not None:
        _client_request(_TOGGLE_COLLECT)
        _timer_calls += 1
    return time.perf_counter()


def pytest_runtest_teardown(item: t.Any) -> None:
    global _timer_calls
    timer_calls, _timer_calls = _timer_calls, 0
    if _client_request is None or not timer_calls:
        return
    if timer_calls % 2:
        # A timed call raised, leaving collection on. The test fails, so discard what was collected.
        _client_request(_TOGGLE_COLLECT)
        _client_request(_ZERO_STATS)
    else:
        label = ctypes.create_string_buffer(item.name.encode())
        _client_request(_DUMP_STATS_AT, ctypes.addressof(label))


DUMP_LABEL_PREFIX = 'desc: Trigger: Client Request: '


def run_with_callgrind(args_list: list[str]) -> tuple[int, dict[str, dict[str, int]]]:
    """Run the command under Callgrind. Return its exit status and the events of each dump the plugin made, by label."""
    try:
        for command in 'setarch', 'valgrind':
            sp.check_call([command, '-h'], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    except FileNotFoundError as exc:  # e.g. macOS
        raise SystemExit(f'Command not found: {exc.filename}') from None
    here = str(Path(__file__).resolve().parent)  # where `-p callgrind` finds this module
    env = {
        **os.environ,
        ACTIVE_ENV_VAR: '1',
        'PYTHONPATH': os.pathsep.join(filter(None, [here, os.environ.get('PYTHONPATH')])),
    }
    with TemporaryDirectory() as out_dir:
        valgrind = [
            'setarch',
            platform.machine(),
            '-R',  # disable ASLR
            'valgrind',
            '--tool=callgrind',
            '--instr-atstart=no',
            '--collect-atstart=no',
            '--cache-sim=yes',
            # Cache sizes based on Haswell, rather than copied from the current machine, to be the same in every run.
            '--I1=32768,8,64',
            '--D1=32768,8,64',
            '--LL=8388608,16,64',
            # %p is the process ID, so that a forked child's dumps go elsewhere.
            f'--callgrind-out-file={Path(out_dir, "callgrind.out.%p")}',
        ]
        proc = sp.Popen(valgrind + args_list, env=env)
        returncode = proc.wait()
        # Neither setarch nor valgrind forks, so the process ID is the command's. Each dump is a file
        # numbered after the name of the final dump at exit, which has no events.
        dumps = Path(out_dir).glob(f'callgrind.out.{proc.pid}.*')
        results: dict[str, dict[str, int]] = {}
        for dump in sorted(dumps, key=lambda path: int(path.suffix[1:])):
            label, events = parse_callgrind_output(dump.read_text(encoding='utf-8'))
            if label in results:
                raise SystemExit(f'Found more than one dump labeled {label!r}')
            results[label] = events
    return returncode, results


def parse_callgrind_output(text: str) -> tuple[str, dict[str, int]]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        for prefix in DUMP_LABEL_PREFIX, 'events: ', 'summary: ':
            if line.startswith(prefix):
                fields[prefix] = line[len(prefix) :]
    assert len(fields) == 3
    header = fields['events: '].split()
    summary = [int(i) for i in fields['summary: '].split()]
    summary += [0] * (len(header) - len(summary))  # trailing zeros are left out
    return fields[DUMP_LABEL_PREFIX], dict(zip(header, summary, strict=True))


def get_counts(cg_results: dict[str, int]) -> dict[str, int]:
    """Count a dump's memory accesses by the cache level that served them. (Callgrind simulates no L2.)"""
    d = cg_results
    ram = d['DLmr'] + d['DLmw'] + d['ILmr']
    l3 = d['I1mr'] + d['D1mw'] + d['D1mr'] - ram
    return {'l1': d['Ir'] + d['Dr'] + d['Dw'] - l3 - ram, 'l3': l3, 'ram': ram}


def combined_instruction_estimate(counts: dict[str, int]) -> int:
    # Empirical multipliers, approximating the ratios between the cache levels' access times.
    return counts['l1'] + 5 * counts['l3'] + 35 * counts['ram']


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0].strip())
    parser.add_argument('--json', type=Path, help='also write the results to this file, as JSON')
    parser.add_argument('command', nargs=argparse.REMAINDER, help='the pytest command to run')
    args = parser.parse_args()
    if not args.command:
        parser.error('no command given')
    returncode, results = run_with_callgrind(args.command)
    if not results and returncode == 0:
        raise SystemExit('No benchmark was measured. Pass pytest -p callgrind --benchmark-timer=callgrind.timer.')
    records = {
        label: {'estimate': combined_instruction_estimate(get_counts(events)), **events}
        for label, events in results.items()
    }
    width = max(map(len, records), default=0)
    rows = [(label, record['Ir'], record['estimate']) for label, record in records.items()]
    rows.append(('Total', sum(row[1] for row in rows), sum(row[2] for row in rows)))
    print('*' * 80)
    print("Instructions executed by each benchmark's timed calls, and their combined estimate:")
    for label, instructions, estimate in rows:
        print(f'{label:<{width}}  {instructions:>16,}  {estimate:>16,}')
    if args.json:
        args.json.write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
    sys.exit(returncode)


if __name__ == '__main__':
    main()
