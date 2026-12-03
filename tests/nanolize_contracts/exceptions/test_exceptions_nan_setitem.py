"""Stands for tests/test_bidict.py::test_setitem_existing_is_noop_with_nonreflexive_eq.

The steps and the assertions are those of the original. The bidict types are the mutable
ones of the original that the public interface alone can make.
"""

from __future__ import annotations

import typing as t

import pytest

from bidict import KeyAndValueDuplicationError
from bidict import OrderedBidict
from bidict import bidict


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')

MBT = type[bidict[KT, VT]] | type[OrderedBidict[KT, VT]]
mutable_bidict_types: tuple[MBT[t.Any, t.Any], ...] = (bidict, OrderedBidict)


@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_setitem_existing_is_noop_with_nonreflexive_eq(bi_t: MBT[t.Any, t.Any]) -> None:
    """Setting an existing (key, val) pair should be a no-op even when key == key is False.

    Float NaN has non-reflexive equality (nan != nan), so it exercises
    the identity-based same-item check.
    """
    nan = float('nan')
    # NaN as key: b[nan] = 'a' again must not raise
    b1 = bi_t()
    b1[nan] = 'a'
    b1[nan] = 'a'
    assert len(b1) == 1
    assert b1[nan] == 'a'
    # NaN as value: b['x'] = nan again must not raise
    b2 = bi_t()
    b2['x'] = nan
    b2['x'] = nan
    assert len(b2) == 1
    assert b2['x'] is nan
    # A key or value that duplicates an existing item's key and an existing
    # *different* item's value must still raise, even when it's the same NaN object:
    b3 = bi_t()
    b3[nan] = 'a'
    b3['x'] = nan
    with pytest.raises(KeyAndValueDuplicationError):
        b3[nan] = nan
