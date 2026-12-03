# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""The read-only test of tests/test_bidict.py, entered through the public names of :mod:`bidict` alone.

The original runs over every bidict type and hashes none of them. The last test of this file
gives the frozenbidict of that list the same refused assignments and shows what they leave
of it: the items, the inverse and the hash it had before.
"""

from __future__ import annotations

import typing as t

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import BidictBase
from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')
BT = type[BidictBase[KT, VT]]


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict."""

    on_dup = ON_DUP_DROP_OLD


bidict_types: tuple[BT[t.Any, t.Any], ...] = (bidict, frozenbidict, OrderedBidict, UserOrderedBiBase)


@pytest.mark.parametrize('bi_t', bidict_types)
def test_inv_attrs_readonly(bi_t: BT[KT, VT]) -> None:
    """Attempting to set .inverse or .inv should raise AttributeError."""
    bi: t.Any = bi_t()
    with pytest.raises(AttributeError):
        bi.inverse = 'foo'
    with pytest.raises(AttributeError):
        bi.inv = 'foo'


def test_refused_inverse_assignment_leaves_frozenbidict_and_its_hash_unchanged() -> None:
    """A frozenbidict hashes as before once setting .inverse and .inv was refused."""
    items = {1: 'one', 2: 'two'}
    inv_items = {'one': 1, 'two': 2}
    bi: t.Any = frozenbidict(items)
    before = hash(bi)
    inv_before = hash(bi.inverse)
    assert before == hash(frozenset(items.items()))
    assert inv_before == hash(frozenset(inv_items.items()))
    with pytest.raises(AttributeError):
        bi.inverse = 'foo'
    with pytest.raises(AttributeError):
        bi.inv = 'foo'
    assert dict(bi) == items
    assert dict(bi.inverse) == inv_items
    assert dict(bi.inv) == inv_items
    assert hash(bi) == before
    assert hash(bi.inverse) == inv_before
    assert hash(bi.inv) == inv_before
    assert {bi: 'found'}[frozenbidict(items)] == 'found'
    # The same holds for one that was never hashed before the refused assignments.
    fresh: t.Any = frozenbidict(items)
    with pytest.raises(AttributeError):
        fresh.inverse = 'foo'
    with pytest.raises(AttributeError):
        fresh.inv = 'foo'
    assert hash(fresh) == before
    assert hash(fresh.inverse) == inv_before
