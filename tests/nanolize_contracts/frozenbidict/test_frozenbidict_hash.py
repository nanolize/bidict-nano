# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Tests of :class:`bidict.frozenbidict`: it can be hashed, by its items, and cannot be changed."""

from __future__ import annotations

import typing as t
from collections.abc import Hashable
from collections.abc import MutableMapping

import pytest

from bidict import BidictBase
from bidict import bidict
from bidict import frozenbidict


def test_hash_is_that_of_the_frozenset_of_items() -> None:
    for items in ({}, {1: 'one'}, {1: 'one', 2: 'two'}, {'a': (1, 2), 'b': None}):
        fb = frozenbidict(items)
        assert isinstance(hash(fb), int)
        assert hash(fb) == hash(frozenset(items.items()))
        assert hash(fb) == hash(fb)


def test_hash_ignores_order_and_follows_equality() -> None:
    fb1 = frozenbidict([(1, 'one'), (2, 'two')])
    fb2 = frozenbidict([(2, 'two'), (1, 'one')])
    assert fb1 == fb2
    assert hash(fb1) == hash(fb2)
    assert len({fb1, fb2}) == 1
    assert {fb1: 'found'}[fb2] == 'found'
    assert hash(fb1.inverse) == hash(frozenset({('one', 1), ('two', 2)}))
    assert hash(fb1.inverse.inverse) == hash(fb1)


def test_unhashable_value_is_rejected_at_construction() -> None:
    with pytest.raises(TypeError):
        frozenbidict({1: []})


def test_frozenbidict_is_a_hashable_bidict_without_mutators() -> None:
    fb: t.Any = frozenbidict({1: 'one'})
    assert isinstance(fb, BidictBase)
    assert isinstance(fb, Hashable)
    assert not isinstance(fb, MutableMapping)
    assert not isinstance(bidict({1: 'one'}), Hashable)
    for name in ('put', 'forceput', 'update', 'pop', 'popitem', 'clear', 'putall', 'forceupdate'):
        assert not hasattr(fb, name), name
    with pytest.raises(TypeError):
        fb[2] = 'two'
    with pytest.raises(TypeError):
        del fb[1]
    assert dict(fb) == {1: 'one'}
    assert hash(fb) == hash(frozenset({(1, 'one')}))
    with pytest.raises(TypeError):
        hash(bidict({1: 'one'}))
