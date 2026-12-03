# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""The abstract ``inverse`` of :class:`bidict.BidirectionalMapping`, reached from an override."""

from __future__ import annotations

import typing as t
from collections.abc import Iterator

import pytest
from typing_extensions import override

from bidict import BidirectionalMapping
from bidict import inverted


def test_bimap_bad_inverse() -> None:
    # Overrides `inverse`, but merely calls the abstract superclass implementation.
    class BimapBadInverse(BidirectionalMapping[t.Any, t.Any]):
        __getitem__ = __iter__ = __len__ = ...

        @property
        @override
        def inverse(self) -> t.Any:
            return super().inverse

    bi = BimapBadInverse()
    with pytest.raises(NotImplementedError):
        bi.inverse  # ruff: ignore[useless-expression]  # evaluating it is the point: it must raise


class DefersToAbstractInverse(BidirectionalMapping[t.Any, t.Any]):
    """A bimap over two dicts whose `inverse` merely calls the abstract superclass implementation."""

    def __init__(self, fwd: dict[t.Any, t.Any], inv: dict[t.Any, t.Any]) -> None:
        self.fwd = fwd
        self.inv = inv

    @property
    @override
    def inverse(self) -> t.Any:
        return super().inverse

    @override
    def __getitem__(self, key: t.Any) -> t.Any:
        return self.fwd[key]

    @override
    def __iter__(self) -> Iterator[t.Any]:
        return iter(self.fwd)

    @override
    def __len__(self) -> int:
        return len(self.fwd)


class SuppliesInverse(DefersToAbstractInverse):
    """The same bimap, with an `inverse` of its own in place of the deferring one."""

    @property
    @override
    def inverse(self) -> t.Any:
        return SuppliesInverse(self.inv, self.fwd)


def test_deferring_inverse_fails_where_an_inverse_of_its_own_works() -> None:
    # The inverse lists its items in another order than the forward direction does,
    # which shows that it is the inverse's items that `__inverted__` iterates over.
    fwd, inv = {1: 'one', 2: 'two'}, {'two': 2, 'one': 1}

    bad = DefersToAbstractInverse(fwd, inv)
    assert list(bad.items()) == [(1, 'one'), (2, 'two')]  # the forward direction is unaffected
    with pytest.raises(NotImplementedError):
        bad.inverse  # ruff: ignore[useless-expression]  # evaluating it is the point: it must raise
    # `__inverted__` goes through `inverse`, and so fails the same way, as does `inverted()`.
    with pytest.raises(NotImplementedError):
        list(bad.__inverted__())
    with pytest.raises(NotImplementedError):
        list(inverted(bad))
    # A failed access leaves nothing behind: the next one fails again, and the forward direction still works.
    with pytest.raises(NotImplementedError):
        bad.inverse  # ruff: ignore[useless-expression]  # evaluating it is the point: it must raise
    assert bad[2] == 'two'
    assert len(bad) == 2

    good = SuppliesInverse(fwd, inv)
    assert good.inverse == {'two': 2, 'one': 1}
    assert list(good.inverse.items()) == [('two', 2), ('one', 1)]
    assert list(good.__inverted__()) == [('two', 2), ('one', 1)]
    assert list(good.inverse.__inverted__()) == [(1, 'one'), (2, 'two')]
    assert list(inverted(good)) == [('two', 2), ('one', 1)]


def test_deferring_inverse_of_an_empty_bimap_still_raises() -> None:
    bad = DefersToAbstractInverse({}, {})
    assert len(bad) == 0
    with pytest.raises(NotImplementedError):
        bad.inverse  # ruff: ignore[useless-expression]  # evaluating it is the point: it must raise
    with pytest.raises(NotImplementedError):
        list(bad.__inverted__())
    good = SuppliesInverse({}, {})
    assert list(good.__inverted__()) == []
    assert len(good.inverse) == 0
