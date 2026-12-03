# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Tests of :class:`bidict.frozenbidict`'s hash over sequences of calls, in subclasses and as a key."""

from __future__ import annotations

import copy
import pickle
import typing as t
from collections.abc import Hashable

import pytest
from typing_extensions import override

from bidict import BidictBase
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict


def items_hash(items: t.Any) -> int:
    return hash(frozenset(dict(items).items()))


def test_hash_called_directly_is_the_builtin_hash() -> None:
    fb: t.Any = frozenbidict({1: 'one', 2: 'two'})
    direct = frozenbidict.__hash__(fb)
    assert isinstance(direct, int)
    assert direct == hash(fb) == fb.__hash__() == items_hash({1: 'one', 2: 'two'})


def test_hash_is_unchanged_by_reads_between_two_calls() -> None:
    items = {1: 'one', 2: 'two', 3: 'three'}
    fb = frozenbidict(items)
    first = hash(fb)
    assert first == items_hash(items)
    assert fb[2] == 'two'
    assert fb.inverse['three'] == 3
    assert list(fb.keys()) == [1, 2, 3]
    assert list(fb.values()) == ['one', 'two', 'three']
    assert sorted(fb.items()) == [(1, 'one'), (2, 'two'), (3, 'three')]
    assert repr(fb) == "frozenbidict({1: 'one', 2: 'two', 3: 'three'})"
    assert fb == items
    assert hash(fb) == first
    assert hash(fb.inverse.inverse) == first


def test_hash_of_the_inverse_is_that_of_the_inverted_items() -> None:
    fb = frozenbidict({1: 'one', 2: 'two'})
    inv = fb.inverse
    assert isinstance(inv, frozenbidict)
    assert isinstance(inv, Hashable)
    assert hash(inv) == items_hash({'one': 1, 'two': 2})
    assert hash(fb) == items_hash({1: 'one', 2: 'two'})
    # Hashing the one does not change the hash of the other.
    assert hash(inv) == items_hash({'one': 1, 'two': 2})
    assert {inv: 'by inverse'}[frozenbidict({'two': 2, 'one': 1})] == 'by inverse'


def test_hash_of_a_bidict_that_is_its_own_inverse() -> None:
    fb = frozenbidict({1: 1, 2: 2})
    assert fb == fb.inverse
    assert hash(fb) == hash(fb.inverse) == items_hash({1: 1, 2: 2})
    assert len({fb, fb.inverse}) == 1
    empty: frozenbidict[t.Any, t.Any] = frozenbidict()
    assert hash(empty) == hash(empty.inverse) == hash(frozenset())
    assert len({empty, empty.inverse, frozenbidict({})}) == 1


def test_copies_hash_like_the_original_before_and_after_it_was_hashed() -> None:
    items = {1: 'one', 2: 'two'}
    fb = frozenbidict(items)
    unhashed_copy = fb.copy()
    expected = items_hash(items)
    assert hash(fb) == expected
    for dup in (unhashed_copy, fb.copy(), copy.copy(fb), copy.deepcopy(fb), frozenbidict(fb)):
        assert isinstance(dup, frozenbidict)
        assert dup == fb
        assert hash(dup) == expected
    assert len({fb, unhashed_copy, fb.copy(), copy.copy(fb), frozenbidict(fb)}) == 1


def test_pickled_frozenbidict_hashes_like_the_original() -> None:
    items = {1: -1, 2: -2, 3: -3}
    fb = frozenbidict(items)
    expected = items_hash(items)
    never_hashed = pickle.loads(pickle.dumps(fb))
    assert hash(fb) == expected
    after_hash = pickle.loads(pickle.dumps(fb))
    for loaded in (never_hashed, after_hash):
        assert isinstance(loaded, frozenbidict)
        assert loaded == fb
        assert dict(loaded.inverse) == {-1: 1, -2: 2, -3: 3}
        assert hash(loaded) == expected
        assert hash(loaded.inverse) == items_hash({-1: 1, -2: 2, -3: 3})


def test_merge_gives_a_new_frozenbidict_and_keeps_the_hash_of_its_operands() -> None:
    fb: t.Any = frozenbidict({1: 'one', 2: 'two'})
    before = hash(fb)
    merged = fb | {3: 'three'}
    assert isinstance(merged, frozenbidict)
    assert dict(merged) == {1: 'one', 2: 'two', 3: 'three'}
    assert hash(merged) == items_hash({1: 'one', 2: 'two', 3: 'three'})
    rmerged = {0: 'zero'} | fb
    assert isinstance(rmerged, frozenbidict)
    assert hash(rmerged) == items_hash({0: 'zero', 1: 'one', 2: 'two'})
    assert dict(fb) == {1: 'one', 2: 'two'}
    assert hash(fb) == before == items_hash({1: 'one', 2: 'two'})
    # Merging with nothing new gives an equal bidict with an equal hash.
    same = fb | {}
    assert same == fb
    assert hash(same) == before


def test_augmented_merge_rebinds_the_name_and_leaves_the_frozenbidict_as_it_was() -> None:
    fb: t.Any = frozenbidict({1: 'one'})
    alias = fb
    before = hash(fb)
    fb |= {2: 'two'}
    assert dict(fb) == {1: 'one', 2: 'two'}
    assert hash(fb) == items_hash({1: 'one', 2: 'two'})
    assert dict(alias) == {1: 'one'}
    assert hash(alias) == before == items_hash({1: 'one'})
    assert alias != fb
    assert len({alias, fb}) == 2


def test_frozen_copy_of_a_bidict_keeps_its_hash_when_the_bidict_changes() -> None:
    mutable: bidict[int, str] = bidict({1: 'one', 2: 'two'})
    frozen = frozenbidict(mutable)
    before = hash(frozen)
    assert before == items_hash({1: 'one', 2: 'two'})
    assert frozen == mutable
    mutable[3] = 'three'
    mutable.forceput(1, 'uno')
    del mutable[2]
    assert dict(mutable) == {1: 'uno', 3: 'three'}
    assert dict(frozen) == {1: 'one', 2: 'two'}
    assert dict(frozen.inverse) == {'one': 1, 'two': 2}
    assert hash(frozen) == before
    assert frozen != mutable
    refrozen = frozenbidict(mutable)
    assert hash(refrozen) == items_hash({1: 'uno', 3: 'three'})
    assert len({frozen, refrozen}) == 2


def test_hash_depends_on_values_as_well_as_keys() -> None:
    by_key = frozenbidict({1: 2})
    other_value = frozenbidict({1: 3})
    swapped = frozenbidict({2: 1})
    assert hash(by_key) == hash(frozenset({(1, 2)}))
    assert hash(other_value) == hash(frozenset({(1, 3)}))
    assert hash(swapped) == hash(frozenset({(2, 1)}))
    assert hash(by_key.inverse) == hash(swapped)
    assert len({by_key, other_value, swapped}) == 3
    lookup = {by_key: 'a', other_value: 'b', swapped: 'c'}
    assert lookup[frozenbidict({1: 3})] == 'b'
    assert lookup[frozenbidict({1: 2}).inverse] == 'c'
    assert frozenbidict({1: 4}) not in lookup


def test_equal_keys_of_different_types_give_equal_bidicts_and_hashes() -> None:
    as_int: t.Any = frozenbidict({1: 'a', 0: 'b'})
    as_bool: t.Any = frozenbidict({True: 'a', False: 'b'})
    as_float: t.Any = frozenbidict({1.0: 'a', 0.0: 'b'})
    assert as_int == as_bool == as_float
    assert hash(as_int) == hash(as_bool) == hash(as_float) == items_hash({1: 'a', 0: 'b'})
    assert len({as_int, as_bool, as_float}) == 1


def test_many_items_hash_like_their_frozenset_in_any_order() -> None:
    items = [(i, -i) for i in range(1, 501)]
    forward = frozenbidict(items)
    backward = frozenbidict(reversed(items))
    assert len(forward) == len(backward) == 500
    assert hash(forward) == hash(backward) == hash(frozenset(items))
    assert hash(forward.inverse) == hash(frozenset((v, k) for (k, v) in items))
    one_less = frozenbidict(items[:-1])
    assert one_less != forward
    assert hash(one_less) == hash(frozenset(items[:-1]))
    assert len({forward, backward, one_less}) == 2


def test_frozenbidict_as_key_and_value_of_a_frozenbidict() -> None:
    inner = frozenbidict({1: 2})
    outer: t.Any = frozenbidict({inner: 'x', 'y': frozenbidict({3: 4})})
    assert outer[frozenbidict({1: 2})] == 'x'
    assert outer.inverse['x'] == inner
    assert outer.inverse[frozenbidict({3: 4})] == 'y'
    assert frozenbidict({2: 1}) not in outer
    assert hash(outer) == hash(frozenset({(inner, 'x'), ('y', frozenbidict({3: 4}))}))
    assert hash(outer) == hash(frozenbidict({'y': frozenbidict({3: 4}), frozenbidict({1: 2}): 'x'}))


def test_mutable_bidict_cannot_be_a_key_but_its_frozen_copy_can() -> None:
    mutable: t.Any = bidict({1: 2})
    with pytest.raises(TypeError):
        frozenbidict([(mutable, 'x')])
    with pytest.raises(TypeError):
        frozenbidict([('x', mutable)])
    assert dict(mutable) == {1: 2}
    outer: t.Any = frozenbidict([(frozenbidict(mutable), 'x')])
    assert outer[frozenbidict({1: 2})] == 'x'
    assert hash(outer) == hash(frozenset({(frozenbidict({1: 2}), 'x')}))


def test_plain_subclass_inherits_the_hash() -> None:
    class Sub(frozenbidict[t.Any, t.Any]):
        pass

    sub: t.Any = Sub({1: 'one', 2: 'two'})
    assert isinstance(sub, Hashable)
    assert hash(sub) == items_hash({1: 'one', 2: 'two'})
    assert hash(sub.inverse) == items_hash({'one': 1, 'two': 2})
    assert isinstance(sub.inverse.inverse, Sub)
    assert hash(sub.inverse.inverse) == hash(sub)
    plain = frozenbidict({2: 'two', 1: 'one'})
    assert sub == plain
    assert len({sub, plain}) == 1
    assert {plain: 'found'}[sub] == 'found'


def test_subclass_that_overrides_eq_is_hashable_only_once_it_takes_the_hash_back() -> None:
    class Unhashable(frozenbidict[t.Any, t.Any]):
        @override
        def __eq__(self, other: object) -> bool:
            return super().__eq__(other)

    class Rehashed(frozenbidict[t.Any, t.Any]):
        @override
        def __eq__(self, other: object) -> bool:
            return super().__eq__(other)

        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    unhashable: t.Any = Unhashable({1: 'one'})
    assert unhashable == frozenbidict({1: 'one'})
    assert not isinstance(unhashable, Hashable)
    with pytest.raises(TypeError):
        hash(unhashable)
    rehashed: t.Any = Rehashed({1: 'one'})
    assert isinstance(rehashed, Hashable)
    assert hash(rehashed) == items_hash({1: 'one'})
    assert {rehashed: 'found'}[frozenbidict({1: 'one'})] == 'found'


def test_hash_given_to_other_immutable_bidict_classes() -> None:
    """``__hash__ = frozenbidict.__hash__`` makes another BidictBase subclass hashable, as in the docs."""

    class HashableBase(BidictBase[t.Any, t.Any]):
        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    class HashableOrdered(OrderedBidictBase[t.Any, t.Any]):
        __hash__ = t.cast('t.Any', frozenbidict.__hash__)

    base: t.Any = BidictBase({1: 'one'})
    assert not isinstance(base, Hashable)
    with pytest.raises(TypeError):
        hash(base)
    based: t.Any = HashableBase({1: 'one', 2: 'two'})
    assert isinstance(based, Hashable)
    assert hash(based) == items_hash({1: 'one', 2: 'two'})
    assert hash(based) == hash(frozenbidict({1: 'one', 2: 'two'}))
    assert len({based, frozenbidict({2: 'two', 1: 'one'})}) == 1
    # An ordered bidict's hash does not follow its order: equal ones must hash equal.
    ordered: t.Any = HashableOrdered([(1, 'one'), (2, 'two')])
    reordered: t.Any = HashableOrdered([(2, 'two'), (1, 'one')])
    assert list(ordered) == [1, 2]
    assert list(reordered) == [2, 1]
    assert ordered == reordered
    assert not ordered.equals_order_sensitive(reordered)
    assert hash(ordered) == hash(reordered) == items_hash({1: 'one', 2: 'two'})
