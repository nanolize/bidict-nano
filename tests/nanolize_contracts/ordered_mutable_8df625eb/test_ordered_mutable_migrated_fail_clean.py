"""Writes and removals that fail because a key or value stops hashing must leave the bidict as it was.

These stand for tests of tests/test_bidict.py, with the inputs and expected values they have there.
The state they compare is read through the public views of the bidict and of its inverse.
"""

from __future__ import annotations

import typing as t
from collections.abc import Callable
from itertools import count

import pytest
from typing_extensions import override

from bidict import OrderedBidict
from bidict import bidict


class HashFailed(Exception):
    """The exception that :class:`HashFails` raises."""


def never(call: int) -> bool:
    return call < 0


class HashFails:
    """Hashes by identity, except for the calls that fail_after() or fail_on() select, which raise HashFailed.

    Stands in for a key or value whose hash can fail at any one of the several times
    a write or removal hashes it, e.g. with a MemoryError or RecursionError.
    """

    def __init__(self) -> None:
        self.calls = 0
        self.fails: Callable[[int], bool] = never

    def fail_after(self, n: int = 0) -> None:
        """From now on, every __hash__ call after the next *n* raises."""
        self.calls, self.fails = 0, lambda call: call > n

    def fail_on(self, n: int) -> None:
        """Only the *n*th __hash__ call from now raises."""
        self.calls, self.fails = 0, lambda call: call == n

    def stop(self) -> None:
        """Hash normally again."""
        self.calls, self.fails = 0, never

    @override
    def __hash__(self) -> int:
        self.calls += 1
        if self.fails(self.calls):
            raise HashFailed
        return object.__hash__(self)


def invdict(d: dict[t.Any, t.Any]) -> dict[t.Any, t.Any]:
    return {v: k for (k, v) in d.items()}


@pytest.mark.parametrize('bi_t', [bidict, OrderedBidict])
@pytest.mark.parametrize('use_inv', [False, True], ids=['fwd', 'inv'])
@pytest.mark.parametrize(
    'remove',
    [lambda b: b.__delitem__(1), lambda b: b.pop(1), lambda b: b.popitem()],
    ids=['delitem', 'pop', 'popitem'],
)
def test_remove_fails_clean_when_the_value_stops_hashing(bi_t: t.Any, use_inv: bool, remove: t.Any) -> None:
    """Removing an item whose value can no longer be hashed must fail clean.

    The item is inserted last so popitem() removes it.
    """
    val = HashFails()
    items = [('z', 'zz'), (1, val)]
    b = bi_t((v, k) for (k, v) in items) if use_inv else bi_t(items)
    bi = b.inverse if use_inv else b
    val.fail_after()
    with pytest.raises(HashFailed):
        remove(bi)
    val.stop()
    assert list(bi.items()) == items
    assert dict(bi.inverse.items()) == invdict(dict(bi.items()))
    assert all(bi.inverse[bi[k]] is k for k in bi)


@pytest.mark.parametrize(
    ('init', 'op'),
    [
        # k is the object whose hashing fails. The inv cases go through the inverse.
        (lambda _: {0: 'a'}, lambda b, k: b.__setitem__(k, 'b')),
        (lambda _: {0: 'a'}, lambda b, k: b.putall([(k, 'b')])),
        (lambda _: {0: 'a'}, lambda b, k: b.inv.__setitem__('b', k)),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, k: b.__setitem__(k, 'z')),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, _: b.forceput(1, 'a')),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, k: b.forceput(k, 'b')),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, k: b.forceupdate({k: 'b'})),
        (lambda k: {k: 0, 'b': 1}, lambda b, k: b.inv.forceput(1, k)),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, k: b.pop(k)),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, k: b.__delitem__(k)),
        (lambda k: {k: 'a', 0: 'b'}, lambda b, _: b.inv.pop('a')),
        (lambda k: {0: 'b', k: 'a'}, lambda b, _: b.popitem()),
        (lambda k: {0: 'b', k: 'a'}, lambda b, _: b.inv.popitem()),
    ],
    ids=[
        'no-dup',
        'no-dup-putall',
        'no-dup-inv',
        'dup-key',
        'dup-val',
        'dup-key-and-val',
        'dup-key-and-val-forceupdate',
        'dup-key-and-val-inv',
        'pop',
        'delitem',
        'pop-inv',
        'popitem',
        'popitem-inv',
    ],
)
def test_ordered_write_and_remove_fail_clean_when_hashing_fails(init: t.Any, op: t.Any) -> None:
    """An ordered bidict's write or removal must fail clean whichever of the times it hashes a key or value raises.

    Fails the nth hash of k for each n in turn, until the operation gets through.
    """
    k = HashFails()
    for n in count(1):
        bi: OrderedBidict[t.Any, t.Any] = OrderedBidict(init(k))
        before = list(bi.items()), dict(bi.items()), dict(bi.inverse.items())
        k.fail_on(n)
        try:
            op(bi, k)
        except HashFailed:
            succeeded = False
        else:
            succeeded = True
        k.stop()
        if not succeeded:
            # items() walks the order, so this also catches orphaned or missing positions.
            after = list(bi.items()), dict(bi.items()), dict(bi.inverse.items())
            assert after == before, f'failing hash #{n} left bi changed'
            assert all(bi.inverse[v] is k_ for (k_, v) in before[0]), f'failing hash #{n} replaced a key object'
        assert list(bi.inv.items()) == [(v, k_) for (k_, v) in bi.items()]
        assert len(bi) == len(bi.inv) == len(list(bi))
        if succeeded:
            break
    assert n > 1


@pytest.mark.parametrize('use_inv', [False, True], ids=['fwd', 'inv'])
@pytest.mark.parametrize('method', ['pop', '__delitem__'])
def test_ordered_remove_fails_clean_when_hashing_the_value_keeps_failing(use_inv: bool, method: str) -> None:
    """An ordered bidict's removal must fail clean when hashing the value being removed starts failing part-way through.

    Lets the first n hashes of the value succeed and fails every one after that, for each n in
    turn, until the removal gets through.
    """
    v = HashFails()
    for n in count():
        bi: OrderedBidict[t.Any, t.Any] = OrderedBidict({0: 'a', 1: v, 2: 'c'})
        before = list(bi.items())
        v.fail_after(n)
        try:
            if use_inv:
                getattr(bi.inv, method)(v)
            else:
                getattr(bi, method)(1)
        except HashFailed:
            succeeded = False
        else:
            succeeded = True
        v.stop()
        if not succeeded:
            assert list(bi.items()) == before, f'failing hash #{n + 1} left bi changed'
        assert len(bi) == len(list(bi)) == len(bi.inv) == len(list(bi.inv))
        if succeeded:
            break
    assert n > 0
    assert list(bi.items()) == [(0, 'a'), (2, 'c')]
