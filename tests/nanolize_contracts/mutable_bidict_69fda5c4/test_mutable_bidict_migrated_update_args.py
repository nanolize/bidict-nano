"""Original tests of init/update argument handling, rewritten against the public interface.

The parameters of the originals that need a subclass with private backing-mapping
attributes are left out; the built-in bidict types and the user-defined immutable
ordered bidict with a permissive on_dup are kept.
"""

from __future__ import annotations

import typing as t
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import MutableBidict
from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict
from bidict import inverted


class LegacySequence:
    """A sequence of items that is iterable only via the legacy __getitem__ protocol (no __iter__)."""

    def __init__(self, items: Iterable[tuple[t.Any, t.Any]] = ()) -> None:
        self.stored = list(items)

    def __getitem__(self, index: int) -> tuple[t.Any, t.Any]:
        return self.stored[index]


class KeysViaGetattr:
    """A mapping proxy whose keys() is supplied by __getattr__."""

    def __init__(self, *args: t.Any, **kw: t.Any) -> None:
        self.mapping: dict[t.Any, t.Any] = dict(*args, **kw)

    def __getattr__(self, name: str) -> t.Any:
        return getattr(self.mapping, name)

    def __getitem__(self, key: t.Any) -> t.Any:
        return self.mapping[key]

    def __iter__(self) -> Iterator[t.Any]:
        return iter(self.mapping)


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict.

    Uses a permissive on_dup so that even a bulk __init__ can overwrite an existing item.
    """

    on_dup = ON_DUP_DROP_OLD


bidict_types: tuple[t.Any, ...] = (bidict, frozenbidict, OrderedBidict, UserOrderedBiBase)


def assert_mappings_are_inverse(m1: Mapping[t.Any, t.Any], m2: Mapping[t.Any, t.Any]) -> None:
    assert len(m1) == len(m2)
    assert all(k == m2[v] for (k, v) in m1.items())
    assert m1.keys() == frozenset(m2.values())
    assert frozenset(m1.values()) == m2.keys()


def assert_bi_and_inv_are_inverse(bi: t.Any) -> None:
    assert_mappings_are_inverse(bi, bi.inv)
    assert bi is bi.inv.inv
    assert bi.inv is bi.inv.inv.inv


@pytest.mark.parametrize('bi_t', bidict_types)
def test_init_and_update_with_bad_args(bi_t: t.Any) -> None:
    bad_args: t.Any
    for bad_args in ((None,), (0,), (False,), (True,), ({}, {})):
        with pytest.raises(TypeError):
            bi_t(*bad_args)
        if not issubclass(bi_t, MutableBidict):
            continue
        bi = bi_t()
        with pytest.raises(TypeError):
            bi.update(*bad_args)


@pytest.mark.parametrize('bi_t', bidict_types)
def test_init_and_update_accept_legacy_sequence(bi_t: t.Any) -> None:
    """Like dict, accept an arg that is iterable only via the legacy __getitem__ sequence protocol."""
    items = [(1, 'one'), (2, 'two')]
    arg: t.Any = LegacySequence(items)
    expected = dict(arg)
    assert expected == dict(items)
    assert bi_t(arg) == expected
    if not issubclass(bi_t, MutableBidict):
        return
    for update in (bi_t.update, bi_t.forceupdate, bi_t.putall):
        bi = bi_t({0: 'zero'})
        update(bi, arg)
        assert bi == {0: 'zero', **expected}
        assert_bi_and_inv_are_inverse(bi)


@pytest.mark.parametrize('bi_t', bidict_types)
def test_init_and_update_accept_keys_via_getattr(bi_t: t.Any) -> None:
    """Like dict, treat an arg as a mapping when it has keys(), even if only via __getattr__."""
    arg: t.Any = KeysViaGetattr({'ab': 1, 'cd': 2})
    expected = dict(arg)
    assert expected == {'ab': 1, 'cd': 2}
    assert bi_t(arg) == expected
    assert list(inverted(arg)) == [(1, 'ab'), (2, 'cd')]
    if not issubclass(bi_t, MutableBidict):
        return
    for update in (bi_t.update, bi_t.forceupdate, bi_t.putall):
        bi = bi_t({'ef': 0})
        update(bi, arg)
        assert bi == {'ef': 0, **expected}
        assert_bi_and_inv_are_inverse(bi)
