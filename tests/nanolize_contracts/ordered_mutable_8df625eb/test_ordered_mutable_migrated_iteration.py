"""Iteration of an OrderedBidict while it is written to, or after a call that changes nothing.

These stand for tests of tests/test_bidict.py, with the inputs and expected values they have there.
"""

from __future__ import annotations

import typing as t

import pytest

from bidict import OrderedBidict


@pytest.mark.parametrize('inv', [False, True], ids=['fwd', 'inv'])
@pytest.mark.parametrize('view', [None, 'keys', 'items', 'values'])
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_orderedbidict_iteration_allows_value_only_update(iterate: t.Any, view: str | None, inv: bool) -> None:
    """Updating an existing key's value changes none of the keys being iterated, so it must not raise."""
    ob = OrderedBidict({1: 'one', 2: 'two'})
    b: OrderedBidict[t.Any, t.Any] = ob.inverse if inv else ob
    keys = list(b)
    new_vals = [10, 11] if inv else ['updated0', 'updated1']
    visited = 0
    for _ in iterate(b if view is None else getattr(b, view)()):
        b[keys[visited]] = new_vals[visited]
        visited += 1
    assert visited == len(keys)
    assert list(b.items()) == list(zip(keys, new_vals, strict=True))


#: Changes to the keys of an ordered bidict *b* (which may itself be an inverse). The last two replace a
#: key in place: the item keeps its position, but b's keys change.
KEY_CHANGES: t.Any = {
    'insert': lambda b: b.__setitem__(object(), object()),
    'replace_key_in_place': lambda b: b.forceput(object(), next(iter(b.values()))),
    'replace_key_via_the_inverse': lambda b: b.inverse.__setitem__(next(iter(b.values())), object()),
}


@pytest.mark.parametrize('mutate', KEY_CHANGES.values(), ids=list(KEY_CHANGES))
@pytest.mark.parametrize('inv', [False, True], ids=['fwd', 'inv'])
@pytest.mark.parametrize('view', [None, 'keys', 'items', 'values'])
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_orderedbidict_iterator_created_before_mutation_raises(
    view: str | None, iterate: t.Any, inv: bool, mutate: t.Any
) -> None:
    """A change of the keys made after the iterator was created, but before it ran, must be caught."""
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    b: OrderedBidict[t.Any, t.Any] = ob.inverse if inv else ob
    it = iterate(b if view is None else getattr(b, view)())
    mutate(b)
    with pytest.raises(RuntimeError):
        list(it)


#: (items, call) pairs, each call leaving an ordered bidict exactly as it was.
NO_OP_MUTATIONS: t.Any = {
    'move_last_to_end': ({1: 'one', 2: 'two'}, lambda ob: ob.move_to_end(2)),
    'move_first_to_start': ({1: 'one', 2: 'two'}, lambda ob: ob.move_to_end(1, last=False)),
    'move_last_to_end_via_the_inverse': ({1: 'one', 2: 'two'}, lambda ob: ob.inv.move_to_end('two')),
    'move_only_item_to_start': ({1: 'one'}, lambda ob: ob.move_to_end(1, last=False)),
    'clear_when_empty': ({}, lambda ob: ob.clear()),
}


@pytest.mark.parametrize(('items', 'call'), NO_OP_MUTATIONS.values(), ids=list(NO_OP_MUTATIONS))
@pytest.mark.parametrize('inv', [False, True], ids=['fwd', 'inv'])
@pytest.mark.parametrize('view', [None, 'keys', 'items', 'values'])
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_orderedbidict_no_op_does_not_invalidate_iterators(
    items: dict[int, str], call: t.Any, inv: bool, view: str | None, iterate: t.Any
) -> None:
    """A call that changes nothing must not invalidate iterators."""
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict(items)
    b: OrderedBidict[t.Any, t.Any] = ob.inverse if inv else ob

    def iterate_b() -> t.Any:
        return iterate(b if view is None else getattr(b, view)())

    expected = list(iterate_b())
    it = iterate_b()
    call(ob)  # before the first next() call
    assert list(it) == expected
    # Bounded, so that a failure to detect the end fails the test rather than hanging it.
    for i, _ in enumerate(iterate_b()):
        assert i < 100, 'iteration did not terminate after mutation'
        call(ob)
    assert list(ob.items()) == list(items.items())
