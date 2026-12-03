# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Duplicating a bidict preserves its iteration order, and an ordered bidict's inverse's order too."""

from __future__ import annotations

import pickle
import typing as t
from copy import copy
from copy import deepcopy

import pytest

from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict


def pickle_copy(b: t.Any) -> t.Any:
    return pickle.loads(pickle.dumps(b))


@pytest.mark.parametrize('bi_t', [bidict, OrderedBidict])
@pytest.mark.parametrize('roundtrip', [copy, deepcopy, pickle_copy], ids=['copy', 'deepcopy', 'pickle'])
def test_roundtrip_preserves_iteration_order(bi_t: t.Any, roundtrip: t.Any) -> None:
    """Duplicating a bidict must preserve its own iteration order.

    An ordered bidict preserves its inverse's order too, since both read the same linked list.
    A non-ordered one does not: its inverse gets rebuilt by inverting the forward mapping, which
    leaves it in the forward mapping's order -- the same thing that happens whenever a bidict is
    built from items, and the reason to reach for an OrderedBidict when order matters.
    """
    bi = bi_t({1: -1, 2: -2, 3: -3})
    bi.forceput(4, -2)  # a value-duplicating overwrite, which skews the inverse's order
    cp = roundtrip(bi)
    assert cp.equals_order_sensitive(bi)
    if isinstance(bi, OrderedBidictBase):
        assert cp.inv.equals_order_sensitive(bi.inv)
