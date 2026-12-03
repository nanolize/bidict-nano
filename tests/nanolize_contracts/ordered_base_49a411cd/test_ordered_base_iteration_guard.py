# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""An ordered bidict's iterators detect a change to the keys they iterate."""

from __future__ import annotations

import typing as t

import pytest

from bidict import OrderedBidict


MUTATED = 'ordered bidict mutated during iteration'
VIEWS = [None, 'keys', 'values', 'items']


def iterator_of(b: t.Any, view: str | None, iterate: t.Any) -> t.Any:
    return iterate(b if view is None else getattr(b, view)())


@pytest.mark.parametrize('view', VIEWS)
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
@pytest.mark.parametrize('inv', [False, True], ids=['fwd', 'inv'])
def test_insert_after_the_iterator_was_made_raises(view: str | None, iterate: t.Any, inv: bool) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    b = ob.inverse if inv else ob
    it = iterator_of(b, view, iterate)
    ob[3] = 'three'
    with pytest.raises(RuntimeError, match=MUTATED):
        next(it)
    # An iterator made after the change sees the new state.
    assert len(list(iterator_of(b, view, iterate))) == 3
    assert list(ob.items()) == [(1, 'one'), (2, 'two'), (3, 'three')]


@pytest.mark.parametrize('view', VIEWS)
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_delete_while_iterating_raises(view: str | None, iterate: t.Any) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    it = iterator_of(ob, view, iterate)
    next(it)
    del ob[2]
    with pytest.raises(RuntimeError, match=MUTATED):
        next(it)
    assert list(ob) == [1, 3]
    assert list(reversed(ob)) == [3, 1]


def test_insert_while_visiting_the_last_item_raises() -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    it = iter(ob)
    assert next(it) == 1
    assert next(it) == 2
    ob[3] = 'three'
    with pytest.raises(RuntimeError, match=MUTATED):
        next(it)


def test_moving_the_last_visited_item_to_the_end_raises() -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    it = iter(ob)
    assert next(it) == 1
    ob.move_to_end(1)
    with pytest.raises(RuntimeError, match=MUTATED):
        next(it)
    assert list(ob) == [2, 3, 1]


@pytest.mark.parametrize('view', VIEWS)
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_replacing_a_value_keeps_iterators_over_the_keys_valid(view: str | None, iterate: t.Any) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    visited = 0
    for _ in iterator_of(ob, view, iterate):
        ob[1] = f'uno{visited}'
        visited += 1
    assert visited == 2
    assert list(ob.items()) == [(1, 'uno1'), (2, 'two')]
    assert list(ob.inverse.items()) == [('uno1', 1), ('two', 2)]


@pytest.mark.parametrize('view', VIEWS)
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_replacing_a_value_invalidates_iterators_over_the_inverse(view: str | None, iterate: t.Any) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    it = iterator_of(ob.inverse, view, iterate)
    ob[1] = 'uno'  # replaces the inverse's key 'one' by 'uno'
    with pytest.raises(RuntimeError, match=MUTATED):
        list(it)
    assert list(ob.inverse) == ['uno', 'two']


@pytest.mark.parametrize('view', VIEWS)
@pytest.mark.parametrize('iterate', [iter, reversed], ids=['forward', 'reverse'])
def test_writing_an_item_that_is_already_there_keeps_iterators_valid(view: str | None, iterate: t.Any) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    expected = list(iterator_of(ob, view, iterate))
    it = iterator_of(ob, view, iterate)
    ob[1] = 'one'
    ob.inverse['two'] = 2
    assert list(it) == expected


def test_clearing_an_empty_bidict_keeps_iterators_valid() -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict()
    it = iter(ob)
    ob.clear()
    assert list(it) == []


def test_clearing_a_filled_bidict_invalidates_iterators() -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one'})
    it = iter(ob)
    rit = reversed(ob.inverse)
    ob.clear()
    with pytest.raises(RuntimeError, match=MUTATED):
        next(it)
    with pytest.raises(RuntimeError, match=MUTATED):
        next(rit)
    assert list(ob) == []
    assert list(ob.inverse) == []


def test_another_bidict_does_not_invalidate_iterators() -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one', 2: 'two'})
    other: OrderedBidict[t.Any, t.Any] = OrderedBidict({3: 'three'})
    keys = []
    for key in ob:
        other[key] = f'x{key}'
        keys.append(key)
    assert keys == [1, 2]
    assert list(other) == [3, 1, 2]
