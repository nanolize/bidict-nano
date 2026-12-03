"""The items of a mapping, an iterable of pairs and keyword arguments, as the bidict types read them.

The helper that yields those items has no public name of its own. A bidict's constructor and
its update methods read their arguments through it, so this file shows it through them.
"""

from __future__ import annotations

import typing as t
from collections import OrderedDict
from collections.abc import Iterator

import pytest

from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict


class KeysAndGetItem:
    """Has keys() and __getitem__ and nothing else of a mapping: no items(), no __iter__, no __len__."""

    def __init__(self, data: dict[t.Any, t.Any]) -> None:
        self.data = data

    def keys(self) -> list[t.Any]:
        return list(self.data)

    def __getitem__(self, key: t.Any) -> t.Any:
        return self.data[key]


class KeysViaGetattr:
    """A proxy that gets keys() through __getattr__ and iterates over its keys, as a dict does."""

    def __init__(self, data: dict[t.Any, t.Any]) -> None:
        self.data = data

    def __getattr__(self, name: str) -> t.Any:
        return getattr(self.data, name)

    def __getitem__(self, key: t.Any) -> t.Any:
        return self.data[key]

    def __iter__(self) -> Iterator[t.Any]:
        return iter(self.data)


class LegacySequence:
    """Iterable only through the legacy protocol: __getitem__ with indices from 0, and no __iter__."""

    def __init__(self, items: list[tuple[t.Any, t.Any]]) -> None:
        self.items = items

    def __getitem__(self, index: int) -> tuple[t.Any, t.Any]:
        return self.items[index]


def keys_and_getitem(data: dict[t.Any, t.Any]) -> t.Any:
    return KeysAndGetItem(data)


def keys_via_getattr(data: dict[t.Any, t.Any]) -> t.Any:
    return KeysViaGetattr(data)


def legacy_sequence(items: list[tuple[t.Any, t.Any]]) -> t.Any:
    return LegacySequence(items)


BIDICT_TYPES: list[t.Any] = [bidict, frozenbidict, OrderedBidict]
MUTABLE_BIDICT_TYPES: list[t.Any] = [bidict, OrderedBidict]


def test_ordered_bidict_from_mapping_keeps_the_order_of_its_items() -> None:
    ordered = OrderedBidict({'c': 3, 'a': 1, 'b': 2})
    assert list(ordered.items()) == [('c', 3), ('a', 1), ('b', 2)]
    assert list(ordered.inverse.items()) == [(3, 'c'), (1, 'a'), (2, 'b')]
    again = OrderedBidict(OrderedDict([('z', 26), ('y', 25)]))
    assert list(again.items()) == [('z', 26), ('y', 25)]


def test_ordered_bidict_from_pairs_keeps_the_order_given() -> None:
    assert list(OrderedBidict([('c', 3), ('a', 1), ('b', 2)]).items()) == [('c', 3), ('a', 1), ('b', 2)]
    assert list(OrderedBidict((k, -k) for k in (3, 1, 2)).items()) == [(3, -3), (1, -1), (2, -2)]
    assert list(OrderedBidict(iter([(1, 'one')])).items()) == [(1, 'one')]


def test_ordered_bidict_from_keyword_arguments_keeps_the_order_given() -> None:
    assert list(OrderedBidict(c=3, a=1, b=2).items()) == [('c', 3), ('a', 1), ('b', 2)]


def test_keyword_arguments_follow_the_positional_argument() -> None:
    from_mapping = OrderedBidict({'z': 26, 'y': 25}, c=3, a=1)
    assert list(from_mapping.items()) == [('z', 26), ('y', 25), ('c', 3), ('a', 1)]
    from_pairs = OrderedBidict([('z', 26), ('y', 25)], c=3, a=1)
    assert list(from_pairs.items()) == [('z', 26), ('y', 25), ('c', 3), ('a', 1)]
    from_empty = OrderedBidict([], c=3, a=1)
    assert list(from_empty.items()) == [('c', 3), ('a', 1)]


@pytest.mark.parametrize('bidict_t', BIDICT_TYPES)
def test_each_kind_of_argument_gives_the_same_items(bidict_t: t.Any) -> None:
    expected = {'ab': 1, 'cd': 2}
    assert bidict_t({'ab': 1, 'cd': 2}) == expected
    assert bidict_t([('ab', 1), ('cd', 2)]) == expected
    assert bidict_t(iter([('ab', 1), ('cd', 2)])) == expected
    assert bidict_t(ab=1, cd=2) == expected
    assert bidict_t({'ab': 1}, cd=2) == expected
    assert bidict_t([('ab', 1)], cd=2) == expected
    assert bidict_t(keys_and_getitem({'ab': 1, 'cd': 2})) == expected
    assert bidict_t(keys_via_getattr({'ab': 1, 'cd': 2})) == expected
    assert bidict_t(legacy_sequence([('ab', 1), ('cd', 2)])) == expected
    assert bidict_t(keys_and_getitem({'ab': 1}), cd=2) == expected
    assert bidict_t(bidict_t({'ab': 1}), cd=2) == expected
    assert bidict_t(expected).inverse == {1: 'ab', 2: 'cd'}


@pytest.mark.parametrize('bidict_t', BIDICT_TYPES)
def test_no_items_give_an_empty_bidict(bidict_t: t.Any) -> None:
    for empty in (bidict_t(), bidict_t({}), bidict_t([]), bidict_t(iter(())), bidict_t(keys_and_getitem({}))):
        assert len(empty) == 0
        assert dict(empty) == {}
        assert dict(empty.inverse) == {}


def test_ordered_bidict_reads_keys_in_the_order_keys_gives() -> None:
    assert list(OrderedBidict(keys_and_getitem({'cd': 2, 'ab': 1})).items()) == [('cd', 2), ('ab', 1)]
    # Read as an iterable of items, the two-character keys would give ('c', 'd') and ('a', 'b').
    assert list(OrderedBidict(keys_via_getattr({'cd': 2, 'ab': 1})).items()) == [('cd', 2), ('ab', 1)]
    assert list(OrderedBidict(legacy_sequence([('cd', 2), ('ab', 1)])).items()) == [('cd', 2), ('ab', 1)]


@pytest.mark.parametrize('bidict_t', MUTABLE_BIDICT_TYPES)
def test_update_reads_each_kind_of_argument(bidict_t: t.Any) -> None:
    bi = bidict_t({'zero': 0})
    bi.update({'ab': 1})
    assert bi == {'zero': 0, 'ab': 1}
    bi.update([('cd', 2)], ef=3)
    assert bi == {'zero': 0, 'ab': 1, 'cd': 2, 'ef': 3}
    bi.update(gh=4)
    assert bi == {'zero': 0, 'ab': 1, 'cd': 2, 'ef': 3, 'gh': 4}
    bi.update(keys_and_getitem({'ij': 5}))
    bi.update(keys_via_getattr({'kl': 6}))
    bi.update(legacy_sequence([('mn', 7)]))
    assert bi == {'zero': 0, 'ab': 1, 'cd': 2, 'ef': 3, 'gh': 4, 'ij': 5, 'kl': 6, 'mn': 7}
    assert bi.inverse == {0: 'zero', 1: 'ab', 2: 'cd', 3: 'ef', 4: 'gh', 5: 'ij', 6: 'kl', 7: 'mn'}
    bi.putall(iter([('op', 8)]))
    bi.forceupdate({'qr': 8}, st=9)
    assert bi == {'zero': 0, 'ab': 1, 'cd': 2, 'ef': 3, 'gh': 4, 'ij': 5, 'kl': 6, 'mn': 7, 'qr': 8, 'st': 9}


def test_ordered_bidict_update_appends_in_the_order_given() -> None:
    ordered = OrderedBidict({'zero': 0})
    ordered.update([('cd', 2), ('ab', 1)], gh=4, ef=3)
    assert list(ordered.items()) == [('zero', 0), ('cd', 2), ('ab', 1), ('gh', 4), ('ef', 3)]
    ordered.update(keys_and_getitem({'kl': 6, 'ij': 5}))
    assert list(ordered.items()) == [('zero', 0), ('cd', 2), ('ab', 1), ('gh', 4), ('ef', 3), ('kl', 6), ('ij', 5)]
