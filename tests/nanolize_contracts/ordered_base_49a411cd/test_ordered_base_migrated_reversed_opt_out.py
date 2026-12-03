# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""An ordered bidict that opts out of reversed() cannot be reversed through its views either."""

from __future__ import annotations

import typing as t
from collections.abc import Reversible

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import OrderedBidict
from bidict import OrderedBidictBase


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict.

    Uses a permissive on_dup so that even a bulk __init__ can overwrite an existing item.
    """

    on_dup = ON_DUP_DROP_OLD


@pytest.mark.parametrize('bi_t', [OrderedBidict, UserOrderedBiBase])
def test_orderedbidict_reversed_opt_out_is_honored_by_its_views(bi_t: t.Any) -> None:
    """An ordered bidict that opts out of reversed() cannot be reversed through its views either."""

    class OptedOut(bi_t):
        __reversed__ = None

    ob: t.Any = OptedOut({1: 'one'})
    assert not isinstance(ob, Reversible)
    for b in (ob, ob.inverse):
        for view in (b.keys(), b.values(), b.items()):
            assert not isinstance(view, Reversible), view  # never advertising a reversed() that raises
            with pytest.raises(TypeError):  # and the claim is not a lie
                reversed(view)
