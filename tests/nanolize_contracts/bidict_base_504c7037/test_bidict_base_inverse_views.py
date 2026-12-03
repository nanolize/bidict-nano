"""The inverse and the set-like views of the read-only bidict behaviour."""

from __future__ import annotations

import typing as t
from collections.abc import ItemsView
from collections.abc import KeysView
from collections.abc import Mapping
from collections.abc import Reversible
from collections.abc import Set
from collections.abc import ValuesView

import pytest

from bidict import BidictBase
from bidict import BidictKeysView
from bidict import BidirectionalMapping
from bidict import GeneratedBidictInverse
from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict


BASE_TYPES: list[t.Any] = [BidictBase, bidict, frozenbidict]
ALL_TYPES: list[t.Any] = [BidictBase, bidict, frozenbidict, OrderedBidict]


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_inverse_maps_values_to_keys(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    inv = b.inverse
    assert dict(inv) == {'one': 1, 'two': 2}
    assert inv['one'] == 1
    assert list(inv.items()) == [('one', 1), ('two', 2)]
    assert isinstance(inv, BidictBase)
    assert isinstance(inv, bi_t)
    assert inv.__class__.__name__ == bi_t.__name__
    assert dict(inv.inverse) == {1: 'one', 2: 'two'}
    assert inv.inverse == b
    assert len(bi_t().inverse) == 0


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_inv_is_an_alias_for_inverse(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    assert dict(b.inv) == {'one': 1, 'two': 2}
    assert b.inv == b.inverse
    assert b.inv.inv == b
    assert b.inverse.inv == b.inv.inverse


def test_bidict_base_is_a_bidirectional_mapping() -> None:
    b: t.Any = BidictBase({1: 'one'})
    assert issubclass(BidictBase, BidirectionalMapping)
    assert issubclass(BidictBase, Mapping)
    assert isinstance(b, BidirectionalMapping)
    assert isinstance(b.inverse, BidirectionalMapping)
    assert issubclass(bidict, BidictBase)
    assert issubclass(frozenbidict, BidictBase)


def test_inverse_shares_state_with_a_mutable_bidict() -> None:
    b: t.Any = bidict({1: 'one'})
    inv = b.inverse
    b[2] = 'two'
    assert dict(inv) == {'one': 1, 'two': 2}
    inv['three'] = 3
    assert dict(b) == {1: 'one', 2: 'two', 3: 'three'}
    del inv['one']
    assert 1 not in b
    assert len(b) == 2
    # The inverse read again after the changes shows the same items.
    assert dict(b.inverse) == {'two': 2, 'three': 3}
    assert dict(b.inverse.inverse) == {2: 'two', 3: 'three'}


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_inverse_of_provided_types_is_not_a_generated_class(bi_t: t.Any) -> None:
    b = bi_t({1: 'one'})
    assert not issubclass(bi_t, GeneratedBidictInverse)
    assert not isinstance(b.inverse, GeneratedBidictInverse)
    assert not isinstance(b, GeneratedBidictInverse)


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_views_of_an_empty_bidict(bi_t: t.Any) -> None:
    b = bi_t()
    for view in (b.keys(), b.values(), b.items()):
        assert len(view) == 0
        assert list(view) == []
        assert view == set()
        assert 1 not in view


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_keys_view(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    keys = b.keys()
    assert isinstance(keys, KeysView)
    assert isinstance(keys, Set)
    assert isinstance(keys, Reversible)
    assert list(keys) == [1, 2]
    assert list(reversed(keys)) == [2, 1]
    assert len(keys) == 2
    assert 1 in keys
    assert 'one' not in keys
    assert keys == {1, 2}
    assert keys != {1}
    assert keys & {1, 9} == {1}
    assert keys | {9} == {1, 2, 9}
    assert keys - {1} == {2}
    assert keys ^ {1, 9} == {2, 9}
    assert keys.isdisjoint({8, 9})
    assert not keys.isdisjoint({2, 9})
    assert keys <= {1, 2}
    assert keys < {1, 2, 3}
    assert keys == b.inverse.values()


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_values_view_is_a_set_like_bidict_keys_view(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    values = b.values()
    assert isinstance(values, BidictKeysView)
    assert isinstance(values, KeysView)
    assert isinstance(values, ValuesView)
    assert isinstance(values, Set)
    assert list(values) == ['one', 'two']
    assert list(reversed(values)) == ['two', 'one']
    assert len(values) == 2
    assert 'one' in values
    assert 1 not in values
    assert 'three' not in values
    assert values == {'one', 'two'}
    assert values != {'one'}
    assert values != ['one', 'two']
    assert values == b.inverse.keys()
    assert values & {'one', 'x'} == {'one'}
    assert values | {'x'} == {'one', 'two', 'x'}
    assert values - {'one', 'x'} == {'two'}
    assert values ^ {'one', 'x'} == {'two', 'x'}
    assert {'one', 'x'} - values == {'x'}
    assert values.isdisjoint({'x'})
    assert not values.isdisjoint({'two'})
    assert values < {'one', 'two', 'x'}
    assert values <= {'one', 'two'}
    assert values >= {'one'}
    assert not values > {'one', 'two'}


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_items_view(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    items = b.items()
    assert isinstance(items, ItemsView)
    assert isinstance(items, Set)
    assert isinstance(items, Reversible)
    assert list(items) == [(1, 'one'), (2, 'two')]
    assert list(reversed(items)) == [(2, 'two'), (1, 'one')]
    assert len(items) == 2
    assert (1, 'one') in items
    assert (1, 'two') not in items
    assert ('one', 1) not in items
    assert (3, 'three') not in items
    assert [1, 'one'] not in items
    assert 1 not in items
    assert (1, 'one', 2) not in items
    assert items == {(1, 'one'), (2, 'two')}
    assert items & {(1, 'one'), (2, 'x')} == {(1, 'one')}
    assert items - {(1, 'one')} == {(2, 'two')}
    assert items | {(3, 'three')} == {(1, 'one'), (2, 'two'), (3, 'three')}
    assert list(b.inverse.items()) == [('one', 1), ('two', 2)]


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_values_follow_the_order_of_keys_after_an_overwritten_key(bi_t: t.Any) -> None:
    b = bi_t([(1, 'a'), (2, 'b'), (1, 'c')])
    assert list(b.keys()) == [1, 2]
    assert list(b.values()) == ['c', 'b']
    assert list(b.items()) == [(1, 'c'), (2, 'b')]
    assert list(zip(b.keys(), b.values(), strict=True)) == list(b.items())
    assert list(reversed(b.values())) == ['b', 'c']
    inv = b.inverse
    assert list(zip(inv.keys(), inv.values(), strict=True)) == list(inv.items())
    assert sorted(inv.items()) == [('b', 2), ('c', 1)]
    assert b.values() == {'b', 'c'}
    assert 'a' not in b.values()


def test_inverse_order_of_an_unordered_bidict_after_an_overwritten_key() -> None:
    b: t.Any = bidict([(1, 'a'), (2, 'b'), (1, 'c')])
    assert list(b.inverse.items()) == [('b', 2), ('c', 1)]
    assert list(b.inverse.values()) == [2, 1]
    assert repr(b.inverse) == "bidict({'b': 2, 'c': 1})"


def test_views_reflect_later_changes() -> None:
    b: t.Any = bidict({1: 'one'})
    keys, values, items = b.keys(), b.values(), b.items()
    assert (len(keys), len(values), len(items)) == (1, 1, 1)
    b[2] = 'two'
    assert list(keys) == [1, 2]
    assert list(values) == ['one', 'two']
    assert list(items) == [(1, 'one'), (2, 'two')]
    assert 'two' in values
    del b[1]
    assert list(keys) == [2]
    assert list(values) == ['two']
    assert 'one' not in values
    assert len(values) == 1
    b.clear()
    assert (len(keys), len(values), len(items)) == (0, 0, 0)
    assert list(values) == []


def test_bidict_keys_view_class() -> None:
    assert issubclass(BidictKeysView, KeysView)
    assert issubclass(BidictKeysView, ValuesView)
    assert issubclass(BidictKeysView, Set)
    b: t.Any = bidict({1: 'one', 2: 'two'})
    view: t.Any = BidictKeysView(b)
    assert isinstance(view, KeysView)
    assert isinstance(view, ValuesView)
    assert list(view) == [1, 2]
    assert len(view) == 2
    assert 1 in view
    assert 'one' not in view
    assert view == {1, 2}
    assert view & {1, 9} == {1}
    assert repr(view) == "BidictKeysView(bidict({1: 'one', 2: 'two'}))"
    b[3] = 'three'
    assert list(view) == [1, 2, 3]
    assert list(BidictKeysView(bidict())) == []


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_dict_backed_bidict_is_reversible(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two', 3: 'three'})
    assert isinstance(b, Reversible)
    assert list(reversed(b)) == [3, 2, 1]
    assert list(reversed(b.inverse)) == ['three', 'two', 'one']
    assert list(reversed(bi_t())) == []
