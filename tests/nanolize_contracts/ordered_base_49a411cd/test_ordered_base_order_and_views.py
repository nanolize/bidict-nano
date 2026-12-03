# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Construction, ordered and reversed iteration, views and equality of :class:`bidict.OrderedBidictBase`."""

from __future__ import annotations

import typing as t
from collections.abc import ItemsView
from collections.abc import KeysView
from collections.abc import Reversible
from collections.abc import ValuesView
from itertools import product

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import BidictBase
from bidict import BidictKeysView
from bidict import BidirectionalMapping
from bidict import KeyAndValueDuplicationError
from bidict import OrderedBidictBase
from bidict import ValueDuplicationError
from bidict import bidict


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')


class DropOldOrderedBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict whose items may overwrite earlier ones while it is being built."""

    on_dup = ON_DUP_DROP_OLD


def model_put(items: list[tuple[int, int]], key: int, val: int) -> None:
    """Apply one overwriting put to *items*, an ordered list of pairs with unique keys and unique values."""
    by_key = [i for (i, (k, _)) in enumerate(items) if k == key]
    by_val = [i for (i, (_, v)) in enumerate(items) if v == val]
    if by_key and by_val:
        if by_key == by_val:
            return  # the item is already there
        items[by_key[0]] = (key, val)  # the item with the key keeps its place
        del items[by_val[0]]  # and the one that had the value goes
    elif by_key:
        items[by_key[0]] = (key, val)
    elif by_val:
        items[by_val[0]] = (key, val)
    else:
        items.append((key, val))


def test_empty() -> None:
    empty_args: list[t.Any] = [(), [], {}]
    obs: list[OrderedBidictBase[t.Any, t.Any]] = [OrderedBidictBase(), *(OrderedBidictBase(arg) for arg in empty_args)]
    for ob in obs:
        assert len(ob) == 0
        assert list(ob) == []
        assert list(reversed(ob)) == []
        assert list(ob.keys()) == []
        assert list(ob.values()) == []
        assert list(ob.items()) == []
        assert list(ob.inverse) == []
        assert ob == {}


def test_is_a_bidict_base() -> None:
    ob = OrderedBidictBase({1: 'a'})
    assert issubclass(OrderedBidictBase, BidictBase)
    assert isinstance(ob, BidictBase)
    assert isinstance(ob, BidirectionalMapping)
    assert isinstance(ob, Reversible)
    assert isinstance(ob.inverse, OrderedBidictBase)


def test_init_keeps_the_order_items_are_passed_in() -> None:
    pairs = [(3, 'c'), (1, 'a'), (2, 'b')]
    args: list[t.Any] = [pairs, tuple(pairs), dict(pairs), iter(pairs), bidict(pairs), OrderedBidictBase(pairs)]
    for arg in args:
        ob: OrderedBidictBase[int, str] = OrderedBidictBase(arg)
        assert list(ob) == [3, 1, 2]
        assert list(ob.items()) == pairs
        assert len(ob) == 3
        assert ob[1] == 'a'
        assert ob.inverse['a'] == 1


def test_init_with_keyword_arguments_after_the_positional_one() -> None:
    ob: OrderedBidictBase[t.Any, t.Any] = OrderedBidictBase({1: 'a'}, b=2, a=1)
    assert list(ob.items()) == [(1, 'a'), ('b', 2), ('a', 1)]
    assert list(OrderedBidictBase(z=26, y=25).items()) == [('z', 26), ('y', 25)]
    # The positional parameter is positional-only, so its name is free for an ordinary item.
    assert list(OrderedBidictBase(arg=1, other=2).items()) == [('arg', 1), ('other', 2)]


def test_init_from_the_inverse_of_an_ordered_bidict() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    inv_copy = OrderedBidictBase(ob.inverse)
    assert list(inv_copy.items()) == [('c', 3), ('a', 1), ('b', 2)]
    assert list(inv_copy.inverse.items()) == [(3, 'c'), (1, 'a'), (2, 'b')]


def test_init_takes_one_positional_argument_at_most() -> None:
    ob_t: t.Any = OrderedBidictBase
    with pytest.raises(TypeError):
        ob_t([(1, 'a')], [(2, 'b')])
    assert list(ob_t([(1, 'a')]).items()) == [(1, 'a')]


def test_init_duplicate_key_replaces_the_value_in_place() -> None:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b'), (1, 'c')])
    assert list(ob.items()) == [(1, 'c'), (2, 'b')]
    assert list(ob.inverse.items()) == [('c', 1), ('b', 2)]
    assert 'a' not in ob.inverse


def test_init_duplicate_value_raises_by_default() -> None:
    with pytest.raises(ValueDuplicationError) as excinfo:
        OrderedBidictBase([(1, 'a'), (2, 'a')])
    assert excinfo.value.args == ('a',)
    with pytest.raises(ValueDuplicationError):
        OrderedBidictBase(x=3, y=3)


def test_init_duplicate_key_and_value_raises_by_default() -> None:
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        OrderedBidictBase([(1, 'a'), (2, 'b'), (1, 'b')])
    assert excinfo.value.args == (1, 'b')


def test_init_same_item_twice_is_one_item() -> None:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b'), (1, 'a')])
    assert list(ob.items()) == [(1, 'a'), (2, 'b')]


@pytest.mark.parametrize(
    ('pairs', 'expected'),
    [
        ([(1, -1), (2, -2), (3, -1)], [(3, -1), (2, -2)]),  # a duplicate value: the new key takes the old one's place
        ([(0, 1), (2, 3), (2, 4)], [(0, 1), (2, 4)]),  # a duplicate key: the new value takes the old one's place
        ([(0, 1), (2, 3), (0, 3)], [(0, 3)]),  # both: two items collapse into the place of the one with the key
        ([(0, 1), (2, 3), (4, 5), (4, 1)], [(2, 3), (4, 1)]),
        ([(0, 1), (2, 3), (4, 5), (0, 5)], [(0, 5), (2, 3)]),
    ],
)
def test_init_overwrites_keep_the_place_of_the_item_they_change(
    pairs: list[tuple[int, int]], expected: list[tuple[int, int]]
) -> None:
    ob = DropOldOrderedBase(pairs)
    inv = ob.inverse
    assert list(ob.items()) == expected
    assert list(ob) == [k for (k, _) in expected]
    assert list(ob.keys()) == [k for (k, _) in expected]
    assert list(ob.values()) == [v for (_, v) in expected]
    assert list(inv.items()) == [(v, k) for (k, v) in expected]
    assert list(inv) == [v for (_, v) in expected]
    assert list(reversed(ob.items())) == expected[::-1]
    assert list(reversed(inv.values())) == [k for (k, _) in expected][::-1]
    assert len(ob) == len(inv) == len(expected)


def test_init_overwrites_match_a_model_for_every_short_sequence() -> None:
    universe = list(product((1, 2, 3), (-1, -2, -3)))
    count = 0
    for length in range(4):
        for pairs in product(universe, repeat=length):
            expected: list[tuple[int, int]] = []
            for key, val in pairs:
                model_put(expected, key, val)
            ob = DropOldOrderedBase(pairs)
            assert list(ob.items()) == expected, pairs
            assert list(ob.inverse.items()) == [(v, k) for (k, v) in expected], pairs
            assert list(reversed(ob)) == [k for (k, _) in expected][::-1], pairs
            assert len(ob) == len(ob.inverse) == len(expected), pairs
            assert dict(ob) == dict(expected), pairs
            count += 1
    assert count == 1 + 9 + 81 + 729


def test_iter_and_reversed_yield_keys_in_order() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    assert list(ob) == [3, 1, 2]
    assert list(reversed(ob)) == [2, 1, 3]
    assert list(ob.inverse) == ['c', 'a', 'b']
    assert list(reversed(ob.inverse)) == ['b', 'a', 'c']
    # A second pass starts over, and iterating does not use the bidict up.
    assert list(ob) == [3, 1, 2]
    assert list(reversed(ob)) == [2, 1, 3]


def test_iterators_are_independent_and_stay_exhausted() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    fwd, rev = iter(ob), reversed(ob)
    assert next(fwd) == 3
    assert next(rev) == 2
    assert next(fwd) == 1
    assert next(rev) == 1
    assert next(fwd) == 2
    assert next(rev) == 3
    for it in (fwd, rev):
        with pytest.raises(StopIteration):
            next(it)
        with pytest.raises(StopIteration):
            next(it)
        assert list(it) == []


def test_single_item() -> None:
    ob = OrderedBidictBase({1: 'a'})
    assert list(ob) == list(reversed(ob)) == [1]
    assert list(ob.values()) == list(reversed(ob.values())) == ['a']
    assert list(ob.items()) == list(reversed(ob.items())) == [(1, 'a')]


def test_views_are_ordered_and_reversible() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    keys, values, items = ob.keys(), ob.values(), ob.items()
    assert list(keys) == [3, 1, 2]
    assert list(values) == ['c', 'a', 'b']
    assert list(items) == [(3, 'c'), (1, 'a'), (2, 'b')]
    assert list(reversed(keys)) == [2, 1, 3]
    assert list(reversed(values)) == ['b', 'a', 'c']
    assert list(reversed(items)) == [(2, 'b'), (1, 'a'), (3, 'c')]
    for view in (keys, values, items):
        assert isinstance(view, Reversible)
        assert len(view) == 3
    # The views of the inverse follow the same order.
    inv = ob.inverse
    assert list(inv.keys()) == ['c', 'a', 'b']
    assert list(inv.values()) == [3, 1, 2]
    assert list(inv.items()) == [('c', 3), ('a', 1), ('b', 2)]
    assert list(reversed(inv.keys())) == ['b', 'a', 'c']
    assert list(reversed(inv.values())) == [2, 1, 3]
    assert list(reversed(inv.items())) == [('b', 2), ('a', 1), ('c', 3)]


def test_views_are_set_like() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    keys, values, items = ob.keys(), ob.values(), ob.items()
    assert isinstance(keys, KeysView)
    assert isinstance(items, ItemsView)
    assert isinstance(values, ValuesView)
    assert isinstance(values, BidictKeysView)  # the values are the keys of the inverse
    assert keys == {1, 2, 3}
    assert values == {'a', 'b', 'c'}
    assert items == {(1, 'a'), (2, 'b'), (3, 'c')}
    assert keys & {1, 3, 9} == {1, 3}
    assert values - {'a'} == {'b', 'c'}
    assert items ^ {(1, 'a')} == {(2, 'b'), (3, 'c')}
    assert keys | {9} == {1, 2, 3, 9}
    assert keys.isdisjoint({7, 8})
    assert not values.isdisjoint({'a', 'z'})


def test_view_membership() -> None:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    assert 1 in ob.keys()
    assert 'a' not in ob.keys()
    assert 'a' in ob.values()
    assert 1 not in ob.values()
    assert (1, 'a') in ob.items()
    assert (1, 'b') not in ob.items()
    assert (9, 'a') not in ob.items()


def test_eq_ignores_order_and_equals_order_sensitive_does_not() -> None:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'c')])
    same = OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'c')])
    other_order = OrderedBidictBase([(3, 'c'), (2, 'b'), (1, 'a')])
    assert ob == same
    assert ob == other_order
    assert ob == {3: 'c', 1: 'a', 2: 'b'}
    assert ob != {1: 'a', 2: 'b'}
    assert ob != OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'x')])
    assert ob.equals_order_sensitive(same) is True
    assert ob.equals_order_sensitive(other_order) is False
    assert ob.inverse.equals_order_sensitive(same.inverse) is True
    assert ob.inverse.equals_order_sensitive(other_order.inverse) is False
    assert ob.equals_order_sensitive({1: 'a', 2: 'b', 3: 'c'}) is True
    assert ob.equals_order_sensitive({2: 'b', 1: 'a', 3: 'c'}) is False
    assert ob.equals_order_sensitive(bidict({1: 'a', 2: 'b', 3: 'c'})) is True
    assert ob.equals_order_sensitive(OrderedBidictBase([(1, 'a'), (2, 'b')])) is False  # a prefix is not equal
    assert ob.equals_order_sensitive([(1, 'a'), (2, 'b'), (3, 'c')]) is False  # not a mapping
    assert OrderedBidictBase().equals_order_sensitive({}) is True


def test_equals_order_sensitive_follows_the_bidicts_order_after_an_overwrite() -> None:
    ob = DropOldOrderedBase([(1, -1), (2, -2), (3, -1)])  # the key 3 takes the place of the key 1
    assert ob.equals_order_sensitive({3: -1, 2: -2}) is True
    assert ob.equals_order_sensitive({2: -2, 3: -1}) is False
    assert ob.inverse.equals_order_sensitive({-1: 3, -2: 2}) is True
    assert ob.inverse.equals_order_sensitive({-2: 2, -1: 3}) is False
    assert ob == {2: -2, 3: -1}
