"""Inputs to :class:`bidict.frozenbidict`'s hash whose results are recorded on the original."""

from __future__ import annotations

import copy
import pickle
import typing as t
from collections.abc import Hashable

from typing_extensions import override

from bidict import BidictBase
from bidict import DuplicationError
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict


def items_hash(items: t.Any) -> int:
    return hash(frozenset(dict(items).items()))


def scenario_empty_frozenbidict_and_its_inverse() -> t.Any:
    empty: t.Any = frozenbidict()
    return [
        hash(empty) == hash(frozenset()),
        hash(empty.inverse) == hash(frozenset()),
        len({empty, empty.inverse, frozenbidict({})}),
        repr(empty),
    ]


def scenario_one_item_hashed_three_times() -> t.Any:
    fb: t.Any = frozenbidict({1: -1})
    hashes = [hash(fb), hash(fb), hash(fb)]
    return [len(set(hashes)), hashes[0] == hash(frozenset({(1, -1)})), isinstance(hashes[0], int), repr(fb)]


def scenario_same_items_in_two_orders_in_one_set() -> t.Any:
    first: t.Any = frozenbidict([(1, -1), (2, -2), (3, -3)])
    second: t.Any = frozenbidict([(3, -3), (2, -2), (1, -1)])
    both = {first, second}
    return [hash(first) == hash(second), len(both), [repr(fb) for fb in both], first == second]


def scenario_dict_key_looked_up_by_equal_and_unequal_frozenbidict() -> t.Any:
    lookup: t.Any = {frozenbidict({1: -1, 2: -2}): 'found'}
    return [
        lookup.get(frozenbidict({2: -2, 1: -1})),
        lookup.get(frozenbidict({1: -1})),
        lookup.get(frozenbidict({-1: 1, -2: 2})),
        lookup.get(frozenbidict({-1: 1, -2: 2}).inverse),
    ]


def scenario_key_and_value_swapped() -> t.Any:
    forward: t.Any = frozenbidict({1: 2})
    swapped: t.Any = frozenbidict({2: 1})
    return [
        hash(forward) == hash(frozenset({(1, 2)})),
        hash(swapped) == hash(frozenset({(2, 1)})),
        hash(forward.inverse) == hash(swapped),
        forward == swapped,
        forward.inverse == swapped,
        len({forward, swapped, forward.inverse, swapped.inverse}),
    ]


def scenario_item_assignment_after_hash() -> t.Any:
    fb: t.Any = frozenbidict({1: 'one'})
    hash(fb)
    fb[2] = 'two'
    return repr(fb)


def scenario_item_deletion_after_hash() -> t.Any:
    fb: t.Any = frozenbidict({1: 'one'})
    hash(fb)
    del fb[1]
    return repr(fb)


def scenario_mutating_methods_looked_up_after_hash() -> t.Any:
    fb: t.Any = frozenbidict({1: 'one'})
    before = hash(fb)
    names = ['put', 'putall', 'forceput', 'forceupdate', 'update', 'pop', 'popitem', 'clear', 'setdefault']
    found = {name: hasattr(fb, name) for name in names}
    return [found, hash(fb) == before, repr(fb)]


def scenario_augmented_merge_of_hashed_frozenbidict() -> t.Any:
    fb: t.Any = frozenbidict({1: 'one'})
    alias = fb
    before = hash(fb)
    fb |= {2: 'two'}
    return [
        repr(alias),
        repr(fb),
        hash(alias) == before,
        hash(fb) == items_hash({1: 'one', 2: 'two'}),
        type(fb).__name__,
    ]


def scenario_merge_that_duplicates_a_value_after_hash() -> t.Any:
    fb: t.Any = frozenbidict({1: 'one'})
    before = hash(fb)
    try:
        merged = fb | {2: 'one'}
    except DuplicationError as exc:
        return [type(exc).__name__, str(exc), repr(fb), hash(fb) == before]
    return repr(merged)


def scenario_mutable_bidict_changed_after_frozen_copy_was_hashed() -> t.Any:
    mutable: t.Any = bidict({1: 'one', 2: 'two'})
    frozen: t.Any = frozenbidict(mutable)
    before = hash(frozen)
    mutable[3] = 'three'
    mutable.forceput(1, 'uno')
    return [
        repr(mutable),
        repr(frozen),
        repr(frozen.inverse),
        hash(frozen) == before,
        hash(frozen) == items_hash({1: 'one', 2: 'two'}),
        frozen == mutable,
    ]


def scenario_hash_of_mutable_bidict_after_its_frozen_copy() -> t.Any:
    mutable: t.Any = bidict({1: 'one'})
    frozen_hash = hash(frozenbidict(mutable))
    return [frozen_hash == items_hash({1: 'one'}), hash(mutable)]


def scenario_pickle_round_trip_of_hashed_frozenbidict() -> t.Any:
    fb: t.Any = frozenbidict({1: -1, 2: -2})
    before = hash(fb)
    loaded = pickle.loads(pickle.dumps(fb))
    return [
        repr(loaded),
        repr(loaded.inverse),
        hash(loaded) == before,
        hash(loaded.inverse) == hash(fb.inverse),
        loaded == fb,
        len({loaded, fb}),
    ]


def scenario_copies_of_hashed_frozenbidict() -> t.Any:
    fb: t.Any = frozenbidict({1: -1, 2: -2})
    before = hash(fb)
    copies = [fb.copy(), copy.copy(fb), copy.deepcopy(fb), frozenbidict(fb), fb.inverse.inverse]
    return [[repr(dup) for dup in copies], [hash(dup) == before for dup in copies], len({fb, *copies})]


def scenario_frozenbidict_as_key_of_frozenbidict() -> t.Any:
    inner: t.Any = frozenbidict({1: 2})
    outer: t.Any = frozenbidict([(inner, 'x')])
    return [
        repr(outer),
        repr(outer.inverse),
        outer[frozenbidict({1: 2})],
        repr(outer.inverse['x']),
        frozenbidict({2: 1}) in outer,
        hash(outer) == hash(frozenset({(frozenbidict({1: 2}), 'x')})),
    ]


def scenario_mutable_bidict_as_key_of_frozenbidict() -> t.Any:
    hashed = hash(frozenbidict([(frozenbidict({1: 2}), 'x')]))
    return [isinstance(hashed, int), frozenbidict([(bidict({1: 2}), 'x')])]


def scenario_bool_int_and_float_keys() -> t.Any:
    as_int: t.Any = frozenbidict({1: 'a', 0: 'b'})
    as_bool: t.Any = frozenbidict({True: 'a', False: 'b'})
    as_float: t.Any = frozenbidict({1.0: 'a', 0.0: 'b'})
    members = {as_int, as_bool, as_float}
    return [
        hash(as_int) == hash(as_bool),
        hash(as_bool) == hash(as_float),
        len(members),
        [repr(fb) for fb in members],
    ]


def scenario_plain_subclass_mixed_with_frozenbidict() -> t.Any:
    class Sub(frozenbidict[t.Any, t.Any]):
        pass

    sub: t.Any = Sub({1: -1, 2: -2})
    plain: t.Any = frozenbidict({2: -2, 1: -1})
    return [
        hash(sub) == hash(plain),
        hash(sub.inverse) == hash(plain.inverse),
        len({sub, plain}),
        {plain: 'found'}.get(sub),
        repr(sub),
        type(sub.inverse.inverse).__name__,
    ]


def scenario_subclass_overriding_eq_with_and_without_hash() -> t.Any:
    class Unhashable(frozenbidict[t.Any, t.Any]):
        @override
        def __eq__(self, other: object) -> bool:
            return super().__eq__(other)

    class Rehashed(frozenbidict[t.Any, t.Any]):
        @override
        def __eq__(self, other: object) -> bool:
            return super().__eq__(other)

        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    rehashed: t.Any = Rehashed({1: -1})
    unhashable: t.Any = Unhashable({1: -1})
    return [
        hash(rehashed) == hash(frozenbidict({1: -1})),
        isinstance(rehashed, Hashable),
        isinstance(unhashable, Hashable),
        unhashable == rehashed,
    ]


def scenario_hash_borrowed_by_base_and_ordered_subclasses() -> t.Any:
    class HashableBase(BidictBase[t.Any, t.Any]):
        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    class HashableOrdered(OrderedBidictBase[t.Any, t.Any]):
        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    based: t.Any = HashableBase({1: -1, 2: -2})
    ordered: t.Any = HashableOrdered([(1, -1), (2, -2)])
    reordered: t.Any = HashableOrdered([(2, -2), (1, -1)])
    expected = hash(frozenset({(1, -1), (2, -2)}))
    return [
        hash(based) == expected,
        hash(ordered) == expected,
        hash(reordered) == expected,
        ordered.equals_order_sensitive(reordered),
        len({based, ordered, reordered, frozenbidict({1: -1, 2: -2})}),
        [repr(ordered), repr(reordered)],
    ]


def scenario_hashable_abc_membership() -> t.Any:
    fb: t.Any = frozenbidict({1: -1})
    return [
        hash(fb) == hash(frozenset({(1, -1)})),
        isinstance(fb, Hashable),
        isinstance(fb.inverse, Hashable),
        issubclass(frozenbidict, Hashable),
        isinstance(bidict({1: -1}), Hashable),
        isinstance(BidictBase({1: -1}), Hashable),
    ]


def scenario_hash_called_as_a_function_of_the_class() -> t.Any:
    fb: t.Any = frozenbidict({1: -1, 2: -2})
    direct = frozenbidict.__hash__(fb)
    return [direct == hash(fb), direct == fb.__hash__(), direct == hash(frozenset({(1, -1), (2, -2)}))]


def scenario_five_hundred_items_forward_and_reversed() -> t.Any:
    items = [(i, -i) for i in range(1, 501)]
    forward: t.Any = frozenbidict(items)
    backward: t.Any = frozenbidict(reversed(items))
    return [
        hash(forward) == hash(frozenset(items)),
        hash(backward) == hash(frozenset(items)),
        hash(forward.inverse) == hash(frozenset((v, k) for (k, v) in items)),
        len({forward, backward, frozenbidict(items[:-1])}),
    ]
