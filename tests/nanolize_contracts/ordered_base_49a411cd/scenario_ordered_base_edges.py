# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Inputs to :class:`bidict.OrderedBidictBase` whose results are recorded on the original."""

from __future__ import annotations

import pickle
import typing as t
from copy import copy
from copy import deepcopy

from bidict import ON_DUP_DROP_OLD
from bidict import DuplicationError
from bidict import OrderedBidict
from bidict import OrderedBidictBase


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')


class DropOldOrderedBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict whose items may overwrite earlier ones while it is being built."""

    on_dup = ON_DUP_DROP_OLD


def both_ways(ob: t.Any) -> list[t.Any]:
    return [list(ob.items()), list(ob.inverse.items()), list(reversed(ob)), list(reversed(ob.inverse)), len(ob)]


def scenario_repr_of_empty() -> t.Any:
    return [repr(OrderedBidictBase()), repr(OrderedBidictBase().inverse)]


def scenario_repr_follows_insertion_order() -> t.Any:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    return [repr(ob), repr(ob.inverse)]


def scenario_repr_after_value_duplicating_overwrite() -> t.Any:
    ob = DropOldOrderedBase([(1, -1), (2, -2), (3, -1)])
    return [repr(ob), repr(ob.inverse)]


def scenario_init_duplicate_value() -> t.Any:
    return OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'a')])


def scenario_init_duplicate_key_and_value() -> t.Any:
    return OrderedBidictBase([(1, 'a'), (2, 'b'), (1, 'b')])


def scenario_init_duplicate_value_among_keyword_arguments() -> t.Any:
    return OrderedBidictBase({'x': 1}, y=1)


def scenario_init_keyword_overwrites_positional_key() -> t.Any:
    ob: OrderedBidictBase[str, int] = OrderedBidictBase([('a', 1), ('b', 2)], a=3, c=4)
    return both_ways(ob)


def scenario_init_generator_and_keywords() -> t.Any:
    ob: OrderedBidictBase[t.Any, t.Any] = OrderedBidictBase(((n, -n) for n in (2, 0, 1)), x=9)
    return both_ways(ob)


def scenario_init_empty_positional_with_keywords() -> t.Any:
    ob: OrderedBidictBase[t.Any, t.Any] = OrderedBidictBase({}, b=1, a=2)
    return both_ways(ob)


def scenario_init_drop_old_four_items_two_collapses() -> t.Any:
    return both_ways(DropOldOrderedBase([(1, -1), (2, -2), (3, -3), (4, -4), (1, -4), (3, -2)]))


def scenario_init_drop_old_key_replaced_twice() -> t.Any:
    return both_ways(DropOldOrderedBase([(1, -1), (2, -2), (3, -1), (4, -1), (5, -5)]))


def scenario_init_from_ordered_bidict_after_overwrites() -> t.Any:
    ob: OrderedBidict[int, int] = OrderedBidict({1: -1, 2: -2, 3: -3})
    ob.forceput(4, -2)
    ob[1] = -9
    return [both_ways(OrderedBidictBase(ob)), both_ways(OrderedBidictBase(ob.inverse))]


def scenario_copy_after_overwrites() -> t.Any:
    ob = DropOldOrderedBase([(1, -1), (2, -2), (3, -3), (4, -2)])
    return [both_ways(copy(ob)), both_ways(deepcopy(ob)), both_ways(ob.copy()), type(ob.copy()).__name__]


def scenario_pickle_roundtrip_of_inverse_after_overwrites() -> t.Any:
    ob: OrderedBidict[int, int] = OrderedBidict({1: -1, 2: -2, 3: -3})
    ob.forceput(4, -2)
    return both_ways(pickle.loads(pickle.dumps(ob.inverse)))


def scenario_or_with_dict_that_overwrites_and_adds() -> t.Any:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'c')])
    merged = ob | {9: 'z', 1: 'q'}
    return [both_ways(merged), type(merged).__name__, both_ways(ob)]


def scenario_dict_or_ordered_base() -> t.Any:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b'), (3, 'c')])
    merged = {9: 'z', 2: 'y'} | ob
    return [both_ways(merged), type(merged).__name__]


def scenario_delete_then_reinsert_goes_to_the_end() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    del ob[1]
    ob[1] = 'a'
    return both_ways(ob)


def scenario_forceput_collapsing_two_items_through_the_inverse() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    ob.inverse.forceput('c', 1)
    return both_ways(ob)


def scenario_views_reflect_later_changes() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b'})
    keys, values, items = ob.keys(), ob.values(), ob.items()
    ob[3] = 'c'
    ob.move_to_end(1)
    return [list(keys), list(values), list(items), list(reversed(values)), len(keys), len(values), len(items)]


def scenario_items_view_membership_of_non_pairs() -> t.Any:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b')])
    candidates: list[t.Any] = [(1, 'a'), (1, 'b'), [1, 'a'], 1, (1,), (1, 'a', 0), (3, 'c')]
    return [candidate in ob.items() for candidate in candidates]


def scenario_view_set_operations_sorted() -> t.Any:
    ob = OrderedBidictBase([(3, 'c'), (1, 'a'), (2, 'b')])
    return [
        sorted(ob.keys() & {1, 3, 9}),
        sorted(ob.keys() | {9}),
        sorted(ob.values() - {'a'}),
        sorted(ob.values() ^ {'a', 'z'}),
        sorted(ob.items() & {(1, 'a'), (2, 'x')}),
        ob.keys() <= {1, 2, 3, 4},
        ob.values() < {'a', 'b', 'c'},
        ob.keys() == ob.inverse.values(),
    ]


def scenario_ordered_comparison_with_other_kinds_of_object() -> t.Any:
    ob = OrderedBidictBase([(1, 'a'), (2, 'b')])
    others: list[t.Any] = [
        {1: 'a', 2: 'b'},
        {2: 'b', 1: 'a'},
        OrderedBidict([(2, 'b'), (1, 'a')]),
        [(1, 'a'), (2, 'b')],
        None,
        {1: 'a'},
        {1: 'a', 2: 'b', 3: 'c'},
        {1: 'a', 2: 'x'},
    ]
    return [[ob.equals_order_sensitive(other), ob == other] for other in others]


def scenario_next_on_iterator_after_insert() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a'})
    it = iter(ob)
    ob[2] = 'b'
    return next(it)


def scenario_next_on_reversed_values_after_pop() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    it = reversed(ob.values())
    first = next(it)
    ob.pop(2)
    return [first, next(it)]


def scenario_iteration_continues_after_value_replacement() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    seen = []
    for key, val in ob.items():
        ob[key] = val.upper()
        seen.append((key, val))
    return [seen, both_ways(ob)]


def scenario_iterator_survives_failed_duplicate_write() -> t.Any:
    ob: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b'})
    it = iter(ob)
    try:
        ob[3] = 'a'
    except DuplicationError as exc:
        outcome = type(exc).__name__
    else:
        outcome = 'written'
    return [outcome, list(it), both_ways(ob)]


def scenario_next_past_the_end() -> t.Any:
    it = iter(OrderedBidictBase([(1, 'a')]))
    first = next(it)
    return [first, next(it, 'done'), next(it, 'done')]
