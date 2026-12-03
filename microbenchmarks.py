# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

# Every benchmark uses benchmark.pedantic(), which callgrind.py requires.

from __future__ import annotations

import contextlib
import operator
import pickle
import typing as t
from collections import deque
from functools import partial

import pytest

import bidict
import callgrind


consume: t.Any = partial(deque, maxlen=0)

#: Timings take the min over the rounds. callgrind.py counts instructions instead, which needs no such
#: filtering, and pytest-benchmark's statistics over several rounds would perturb the counts that follow.
ROUNDS = 1 if callgrind.ACTIVE else 5

#: Iterations per round of an operation that can be repeated without fresh setup, and is too cheap to measure
#: once: under callgrind.py each round of timed calls has a fixed floor of roughly 11,000 instructions.
CHEAP_ITERATIONS = 1000

TARGET_ITEMS_PER_ROUND = 20_000

#: Single-item writes cannot be repeated with `iterations`, since setup runs once per round. So that they
#: clear the floor above, each timed call makes a batch of them, all taking the same path through the code.
WRITES_PER_ROUND = 1_000

LENS = (100, 1_000, 10_000)
DATASET_NAMES = ('int', 'str')

Setup: t.TypeAlias = tuple[tuple[t.Any, ...], dict[str, t.Any]]


def scaled_iterations(n: int) -> int:
    """Iterations per round that keep the items processed per round roughly constant across sizes."""
    return max(1, TARGET_ITEMS_PER_ROUND // n)


def scaled_writes(n: int) -> int:
    # Capped by n: some batches consume a distinct contained item per write.
    return min(n, WRITES_PER_ROUND)


INT_DICTS: dict[int, dict[int, int]] = {n: {i: i for i in range(n)} for n in LENS}
DICTS: dict[str, dict[int, dict[t.Any, t.Any]]] = {
    'int': INT_DICTS,
    'str': {n: {f'key{i}': f'value{i}' for i in range(n)} for n in LENS},
}
BIDICTS = {kind: {n: bidict.bidict(d) for n, d in by_len.items()} for kind, by_len in DICTS.items()}
LOOKUP_ITEMS = {kind: {n: next(iter(d.items())) for n, d in by_len.items()} for kind, by_len in DICTS.items()}
INT_BIDICTS: dict[int, bidict.bidict[int, int]] = BIDICTS['int']
ORDERED_BIDICTS = {n: bidict.OrderedBidict(d) for n, d in INT_DICTS.items()}
BIDICTS_BY_TYPE: dict[str, dict[int, t.Any]] = {'bi': INT_BIDICTS, 'orderedbi': ORDERED_BIDICTS}

DUPVAL_EARLY = {n: dict([(0, 0), (1, 0), *((i, i) for i in range(2, n))]) for n in LENS}
DUPVAL_LATE = {n: {**INT_DICTS[n], n - 1: 0} for n in LENS}


def _workload(make: t.Callable[[int, dict[int, int], range], tuple[t.Any, dict[int, int]]]) -> dict[int, t.Any]:
    """What a write benchmark passes its timed call after the bidict, and the items it must leave, by length."""
    return {n: make(n, d, range(1, scaled_writes(n) + 1)) for n, d in INT_DICTS.items()}


def _without(d: dict[int, int], keys: list[int]) -> dict[int, int]:
    return {k: v for k, v in d.items() if k not in set(keys)}


SETITEM_NEW = _workload(lambda n, d, writes: (items := [(-i, -i) for i in writes], d | dict(items)))
#: Key duplication.
SETITEM_REPLACE = _workload(lambda n, d, writes: (items := [(n - i, -i) for i in writes], d | dict(items)))
#: Value duplication, each write replacing a contained item.
FORCEPUT = _workload(
    lambda n, d, writes: (
        items := [(-i, i - 1) for i in writes],
        {k: v for k, v in d.items() if k >= len(writes)} | dict(items),
    )
)
POP = _workload(lambda n, d, writes: (keys := [n - i for i in writes], _without(d, keys)))
#: popitem() removes the last item added, so the same keys as POP.
POPITEM = _workload(lambda n, d, writes: (len(writes), POP[n][1]))
#: The first keys, whose items move_to_end() moves from the front.
MOVE = _workload(lambda n, d, writes: ([i - 1 for i in writes], d))
UPDATE_PARTIAL_OVERLAP = _workload(
    lambda n, d, writes: (other := {i: i for i in range(n // 2, n + n // 2)}, d | other)
)
#: New items, one more than the bidict contains.
UPDATE_LARGER = _workload(lambda n, d, writes: (other := {-i: -i for i in range(1, n + 2)}, d | other))
# Failing updates, whose failing item's value is already contained. Every item before it is new,
# so it gets written, and must then be rolled back.
FAILING_UPDATE_EARLY = _workload(
    lambda n, d, writes: (dict([(-1, -1), (-2, 0), *((-i, -i) for i in range(3, n + 1))]), d)
)
FAILING_UPDATE_LATE = _workload(lambda n, d, writes: ({-i: -i for i in range(1, n)} | {-n: 0}, d))


def _last_two_swapped(d: dict[int, int]) -> dict[int, int]:
    *items, secondlast, last = d.items()
    return dict([*items, last, secondlast])


SWAPPED_DICTS = {n: _last_two_swapped(d) for n, d in INT_DICTS.items()}


def _setitem(bi: bidict.MutableBidict[int, int], items: list[tuple[int, int]], _expected: dict[int, int]) -> None:
    for key, val in items:
        bi[key] = val


def _forceput(bi: bidict.bidict[int, int], items: list[tuple[int, int]], _expected: dict[int, int]) -> None:
    for key, val in items:
        bi.forceput(key, val)


def _update(bi: bidict.bidict[int, int], other: dict[int, int], _expected: dict[int, int]) -> None:
    bi.update(other)


def _failing_update(bi: bidict.bidict[int, int], other: dict[int, int], _expected: dict[int, int]) -> None:
    with pytest.raises(bidict.DuplicationError):
        bi.update(other)


def _pop(bi: bidict.MutableBidict[int, int], keys: list[int], _expected: dict[int, int]) -> None:
    for key in keys:
        bi.pop(key)


def _del(bi: bidict.bidict[int, int], keys: list[int], _expected: dict[int, int]) -> None:
    for key in keys:
        del bi[key]


def _popitem(bi: bidict.MutableBidict[int, int], count: int, _expected: dict[int, int]) -> None:
    for _ in range(count):
        bi.popitem()


def _move_to_end(ob: bidict.OrderedBidict[int, int], keys: list[int], _expected: dict[int, int]) -> None:
    for key in keys:
        ob.move_to_end(key)


def _assert_mapping_matches(*args: t.Any) -> None:
    assert dict(args[0]) == args[-1]


def _setup(workload: dict[int, t.Any], n: int, bidicts: dict[int, t.Any] = INT_BIDICTS, inverse: bool = False) -> Setup:
    bi = bidicts[n].copy()
    # Each int maps to itself, so the inverse has the same items.
    return (bi.inverse if inverse else bi, *workload[n]), {}


def _setup_update_partial_overlap(n: int) -> Setup:
    return _setup(UPDATE_PARTIAL_OVERLAP, n)


def _setup_update_larger(n: int) -> Setup:
    return _setup(UPDATE_LARGER, n)


def _setup_failing_update_early(n: int) -> Setup:
    return _setup(FAILING_UPDATE_EARLY, n)


def _setup_failing_update_late(n: int) -> Setup:
    return _setup(FAILING_UPDATE_LATE, n)


def _bench_write(benchmark: t.Any, write: t.Any, setup: t.Callable[..., Setup], *args: t.Any, **kw: t.Any) -> None:
    benchmark.pedantic(write, setup=lambda: setup(*args, **kw), teardown=_assert_mapping_matches, rounds=ROUNDS)


def _bench_failing_init(benchmark: t.Any, other: dict[int, int], n: int) -> None:
    def failing_init() -> None:
        with pytest.raises(bidict.DuplicationError):
            bidict.bidict(other)

    benchmark.pedantic(failing_init, rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('kind', DATASET_NAMES)
@pytest.mark.parametrize('n', LENS)
def test_bi_init_from_dict(kind: str, n: int, benchmark: t.Any) -> None:
    benchmark.pedantic(bidict.bidict, args=(DICTS[kind][n],), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_bi_init_from_bi(n: int, benchmark: t.Any) -> None:
    benchmark.pedantic(bidict.bidict, args=(INT_BIDICTS[n],), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_bi_init_fail_early_dupval(n: int, benchmark: t.Any) -> None:
    _bench_failing_init(benchmark, DUPVAL_EARLY[n], n)


@pytest.mark.parametrize('n', LENS)
def test_bi_init_fail_late_dupval(n: int, benchmark: t.Any) -> None:
    _bench_failing_init(benchmark, DUPVAL_LATE[n], n)


@pytest.mark.parametrize('kind', DATASET_NAMES)
@pytest.mark.parametrize('n', LENS)
def test_bi_getitem_present(kind: str, n: int, benchmark: t.Any) -> None:
    key, val = LOOKUP_ITEMS[kind][n]
    getitem = BIDICTS[kind][n].__getitem__
    assert benchmark.pedantic(getitem, args=(key,), rounds=ROUNDS, iterations=CHEAP_ITERATIONS) == val


@pytest.mark.parametrize('kind', DATASET_NAMES)
@pytest.mark.parametrize('n', LENS)
def test_bi_inverse_getitem_present(kind: str, n: int, benchmark: t.Any) -> None:
    key, val = LOOKUP_ITEMS[kind][n]
    getitem = BIDICTS[kind][n].inverse.__getitem__
    assert benchmark.pedantic(getitem, args=(val,), rounds=ROUNDS, iterations=CHEAP_ITERATIONS) == key


@pytest.mark.parametrize('n', LENS)
def test_bi_setitem_new_item(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _setitem, _setup, SETITEM_NEW, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_setitem_replace_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _setitem, _setup, SETITEM_REPLACE, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_forceput_existing_value(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _forceput, _setup, FORCEPUT, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_pop_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _pop, _setup, POP, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_del_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _del, _setup, POP, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_popitem(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _popitem, _setup, POPITEM, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_inverse_pop_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _pop, _setup, POP, n, inverse=True)


@pytest.mark.parametrize('n', LENS)
def test_bi_inverse_popitem(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _popitem, _setup, POPITEM, n, inverse=True)


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_setitem_replace_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _setitem, _setup, SETITEM_REPLACE, n, ORDERED_BIDICTS)


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_pop_existing_key(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _pop, _setup, POP, n, ORDERED_BIDICTS)


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_popitem(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _popitem, _setup, POPITEM, n, ORDERED_BIDICTS)


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_move_to_end(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _move_to_end, _setup, MOVE, n, ORDERED_BIDICTS)


@pytest.mark.parametrize('n', LENS)
def test_bi_update_partial_overlap(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _update, _setup_update_partial_overlap, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_update_larger(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _update, _setup_update_larger, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_update_fail_early_dupval(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _failing_update, _setup_failing_update_early, n)


@pytest.mark.parametrize('n', LENS)
def test_bi_update_fail_late_dupval(n: int, benchmark: t.Any) -> None:
    _bench_write(benchmark, _failing_update, _setup_failing_update_late, n)


@pytest.mark.parametrize(
    'setup',
    [
        _setup_update_partial_overlap,
        _setup_update_larger,
        _setup_failing_update_early,
        _setup_failing_update_late,
    ],
)
@pytest.mark.parametrize('n', LENS)
def test_update_workloads_take_intended_path(setup: t.Any, n: int, monkeypatch: t.Any) -> None:
    """Not a benchmark: check that each update benchmark above writes items in place, recording their unwrites.

    Its data alone doesn't show this: items already contained are never written, so a failing
    update made only of those has nothing to roll back.
    """
    (bi, other, _expected), _ = setup(n)
    unwrites_per_write: list[t.Any] = []
    write = bidict.BidictBase._write

    def spy(self: t.Any, *args: t.Any, unwrites: t.Any) -> None:
        unwrites_per_write.append(unwrites)
        write(self, *args, unwrites=unwrites)

    monkeypatch.setattr(bidict.BidictBase, '_write', spy)
    with contextlib.suppress(bidict.DuplicationError):
        bi.update(other)
    assert unwrites_per_write
    assert all(unwrites is not None for unwrites in unwrites_per_write)


# The iterators and reversed views below are built inside the timed callable: one passed via args
# would already be exhausted by the second of the repeated calls.
@pytest.mark.parametrize('n', LENS)
def test_bi_iter(n: int, benchmark: t.Any) -> None:
    bi = INT_BIDICTS[n]
    benchmark.pedantic(lambda: consume(iter(bi)), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_iter(n: int, benchmark: t.Any) -> None:
    ob = ORDERED_BIDICTS[n]
    benchmark.pedantic(lambda: consume(iter(ob)), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_bi_equals_with_equal_dict(n: int, benchmark: t.Any) -> None:
    equals = INT_BIDICTS[n].__eq__
    assert benchmark.pedantic(equals, args=(SWAPPED_DICTS[n],), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_orderedbi_items_equals_with_equal_dict_items(n: int, benchmark: t.Any) -> None:
    equals = ORDERED_BIDICTS[n].items().__eq__
    items = SWAPPED_DICTS[n].items()
    assert benchmark.pedantic(equals, args=(items,), rounds=ROUNDS, iterations=scaled_iterations(n))


#: The views that bidict implements itself, rather than passing through its backing dict's own.
IMPLEMENTED_VIEWS = ('bi-values', 'orderedbi-keys', 'orderedbi-values', 'orderedbi-items')


def _view(name: str, n: int) -> t.Any:
    bi_type, viewname = name.split('-')
    return getattr(BIDICTS_BY_TYPE[bi_type][n], viewname)()


@pytest.mark.parametrize('viewname', ['keys', 'values', 'items'])
@pytest.mark.parametrize('bi_type', BIDICTS_BY_TYPE)
def test_view(bi_type: str, viewname: str, benchmark: t.Any) -> None:
    make_view = getattr(BIDICTS_BY_TYPE[bi_type][1_000], viewname)
    benchmark.pedantic(make_view, rounds=ROUNDS, iterations=CHEAP_ITERATIONS)


#: Held across calls, so that the benchmarks below measure the query rather than creating the view.
HELD_VIEWS: dict[str, t.Any] = {name: _view(name, 1_000) for name in IMPLEMENTED_VIEWS}
#: A contained element of each held view.
HELD_VIEW_ELEMENTS: dict[str, t.Any] = {name: (0, 0) if name.endswith('items') else 0 for name in IMPLEMENTED_VIEWS}


@pytest.mark.parametrize('name', IMPLEMENTED_VIEWS)
def test_view_contains(name: str, benchmark: t.Any) -> None:
    args = (HELD_VIEWS[name], HELD_VIEW_ELEMENTS[name])
    assert benchmark.pedantic(operator.contains, args=args, rounds=ROUNDS, iterations=CHEAP_ITERATIONS)


@pytest.mark.parametrize('name', IMPLEMENTED_VIEWS)
def test_view_len(name: str, benchmark: t.Any) -> None:
    assert benchmark.pedantic(len, args=(HELD_VIEWS[name],), rounds=ROUNDS, iterations=CHEAP_ITERATIONS) == 1_000


@pytest.mark.parametrize('n', LENS)
@pytest.mark.parametrize('name', IMPLEMENTED_VIEWS)
def test_reversed_view(name: str, n: int, benchmark: t.Any) -> None:
    view = _view(name, n)
    benchmark.pedantic(lambda: consume(reversed(view)), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
@pytest.mark.parametrize('bi_type', BIDICTS_BY_TYPE)
def test_repr(bi_type: str, n: int, benchmark: t.Any) -> None:
    benchmark.pedantic(repr, args=(BIDICTS_BY_TYPE[bi_type][n],), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_copy(n: int, benchmark: t.Any) -> None:
    benchmark.pedantic(INT_BIDICTS[n].copy, rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_pickle(n: int, benchmark: t.Any) -> None:
    benchmark.pedantic(pickle.dumps, args=(INT_BIDICTS[n],), rounds=ROUNDS, iterations=scaled_iterations(n))


@pytest.mark.parametrize('n', LENS)
def test_unpickle(n: int, benchmark: t.Any) -> None:
    bp = pickle.dumps(INT_BIDICTS[n])
    benchmark.pedantic(pickle.loads, args=(bp,), rounds=ROUNDS, iterations=scaled_iterations(n))
