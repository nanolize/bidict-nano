# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Tests for the :class:`bidict.BidirectionalMapping` and :class:`bidict.MutableBidirectionalMapping` ABCs."""

from __future__ import annotations

import operator
import typing as t
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import MutableMapping

import pytest
from typing_extensions import override

from bidict import BidirectionalMapping
from bidict import MutableBidirectionalMapping
from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict
from bidict import inverted


class PairBimap(BidirectionalMapping[t.Any, t.Any]):
    """An immutable bimap over two dicts that the caller supplies, one for each direction."""

    def __init__(self, fwd: dict[t.Any, t.Any], inv: dict[t.Any, t.Any]) -> None:
        self.fwd = fwd
        self.inv = inv

    @property
    @override
    def inverse(self) -> PairBimap:
        return PairBimap(self.inv, self.fwd)

    @override
    def __getitem__(self, key: t.Any) -> t.Any:
        return self.fwd[key]

    @override
    def __iter__(self) -> Iterator[t.Any]:
        return iter(self.fwd)

    @override
    def __len__(self) -> int:
        return len(self.fwd)


class MutablePairBimap(MutableBidirectionalMapping[t.Any, t.Any]):
    """A mutable bimap over two dicts, which its inverse shares with it."""

    def __init__(self, fwd: dict[t.Any, t.Any], inv: dict[t.Any, t.Any]) -> None:
        self.fwd = fwd
        self.inv = inv

    @property
    @override
    def inverse(self) -> MutablePairBimap:
        return MutablePairBimap(self.inv, self.fwd)

    @override
    def __getitem__(self, key: t.Any) -> t.Any:
        return self.fwd[key]

    @override
    def __iter__(self) -> Iterator[t.Any]:
        return iter(self.fwd)

    @override
    def __len__(self) -> int:
        return len(self.fwd)

    @override
    def __setitem__(self, key: t.Any, val: t.Any) -> None:
        if key in self.fwd:
            del self.inv[self.fwd[key]]
        self.fwd[key] = val
        self.inv[val] = key

    @override
    def __delitem__(self, key: t.Any) -> None:
        del self.inv[self.fwd.pop(key)]


IMMUTABLE_MEMBERS: dict[str, t.Any] = {
    '__init__': PairBimap.__init__,
    'inverse': PairBimap.inverse,
    '__getitem__': PairBimap.__getitem__,
    '__iter__': PairBimap.__iter__,
    '__len__': PairBimap.__len__,
}
MUTABLE_MEMBERS: dict[str, t.Any] = {
    '__init__': MutablePairBimap.__init__,
    'inverse': MutablePairBimap.inverse,
    '__getitem__': MutablePairBimap.__getitem__,
    '__iter__': MutablePairBimap.__iter__,
    '__len__': MutablePairBimap.__len__,
    '__setitem__': MutablePairBimap.__setitem__,
    '__delitem__': MutablePairBimap.__delitem__,
}


@pytest.mark.parametrize('missing', ['inverse', '__getitem__', '__iter__', '__len__'])
def test_subclass_lacking_one_abstract_member_is_not_instantiable(missing: str) -> None:
    members = {name: member for name, member in IMMUTABLE_MEMBERS.items() if name != missing}
    incomplete: type[t.Any] = type('Incomplete', (BidirectionalMapping,), members)
    with pytest.raises(TypeError):
        incomplete({1: 'one'}, {'one': 1})


@pytest.mark.parametrize('missing', ['inverse', '__getitem__', '__iter__', '__len__', '__setitem__', '__delitem__'])
def test_mutable_subclass_lacking_one_abstract_member_is_not_instantiable(missing: str) -> None:
    members = {name: member for name, member in MUTABLE_MEMBERS.items() if name != missing}
    incomplete: type[t.Any] = type('Incomplete', (MutableBidirectionalMapping,), members)
    with pytest.raises(TypeError):
        incomplete({1: 'one'}, {'one': 1})


def test_subclass_with_the_four_abstract_members_is_instantiable() -> None:
    complete: type[t.Any] = type('Complete', (BidirectionalMapping,), dict(IMMUTABLE_MEMBERS))
    bi = complete({1: 'one'}, {'one': 1})
    assert isinstance(bi, BidirectionalMapping)
    assert not isinstance(bi, MutableBidirectionalMapping)
    assert bi.inverse == {'one': 1}
    assert bi[1] == 'one'
    assert list(bi) == [1]
    assert len(bi) == 1
    assert list(bi.__inverted__()) == [('one', 1)]


def test_immutable_members_do_not_suffice_for_the_mutable_abc() -> None:
    incomplete: type[t.Any] = type('Incomplete', (MutableBidirectionalMapping,), dict(IMMUTABLE_MEMBERS))
    with pytest.raises(TypeError):
        incomplete({1: 'one'}, {'one': 1})
    complete: type[t.Any] = type('Complete', (MutableBidirectionalMapping,), dict(MUTABLE_MEMBERS))
    bi = complete({1: 'one'}, {'one': 1})
    assert isinstance(bi, MutableBidirectionalMapping)
    assert isinstance(bi, BidirectionalMapping)
    assert list(bi.__inverted__()) == [('one', 1)]


def test_class_relationships() -> None:
    assert issubclass(BidirectionalMapping, Mapping)
    assert not issubclass(BidirectionalMapping, MutableMapping)
    assert not issubclass(BidirectionalMapping, MutableBidirectionalMapping)
    assert issubclass(MutableBidirectionalMapping, BidirectionalMapping)
    assert issubclass(MutableBidirectionalMapping, MutableMapping)
    assert issubclass(MutableBidirectionalMapping, Mapping)
    assert not issubclass(dict, BidirectionalMapping)
    assert not issubclass(Mapping, BidirectionalMapping)
    assert not issubclass(MutableMapping, MutableBidirectionalMapping)


def test_dunder_inverted_iterates_over_the_items_of_inverse() -> None:
    # The inverse lists its items in another order than the forward direction does,
    # which shows that it is the inverse's items that are iterated over.
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    it = bi.__inverted__()
    assert isinstance(it, Iterator)
    assert next(it) == ('two', 2)
    assert next(it) == ('one', 1)
    with pytest.raises(StopIteration):
        next(it)
    assert list(it) == []
    # Every call starts over.
    assert list(bi.__inverted__()) == [('two', 2), ('one', 1)]
    assert list(bi.__inverted__()) == [('two', 2), ('one', 1)]
    assert list(bi.items()) == [(1, 'one'), (2, 'two')]


def test_dunder_inverted_of_inverse_gives_forward_items() -> None:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    assert list(bi.inverse.__inverted__()) == [(1, 'one'), (2, 'two')]
    assert list(bi.inverse.inverse.__inverted__()) == [('two', 2), ('one', 1)]


def test_dunder_inverted_of_empty_bimap() -> None:
    bi = PairBimap({}, {})
    it = bi.__inverted__()
    assert isinstance(it, Iterator)
    with pytest.raises(StopIteration):
        next(it)
    assert list(bi.__inverted__()) == []


def test_dunder_inverted_of_single_item_bimap() -> None:
    bi = PairBimap({None: ()}, {(): None})
    assert list(bi.__inverted__()) == [((), None)]


def test_dunder_inverted_follows_mutations() -> None:
    bi = MutablePairBimap({}, {})
    assert list(bi.__inverted__()) == []
    bi[1] = 'one'
    bi[2] = 'two'
    assert list(bi.__inverted__()) == [('one', 1), ('two', 2)]
    bi[1] = 'ONE'  # replaces the item with key 1; its new inverse item comes last in the inverse
    assert list(bi.__inverted__()) == [('two', 2), ('ONE', 1)]
    assert list(bi.inverse.__inverted__()) == [(1, 'ONE'), (2, 'two')]
    del bi[2]
    assert list(bi.__inverted__()) == [('ONE', 1)]
    bi.clear()
    assert list(bi.__inverted__()) == []
    assert list(bi.inverse.__inverted__()) == []


def test_inverted_function_uses_dunder_inverted_of_a_subclass() -> None:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    assert list(inverted(bi)) == [('two', 2), ('one', 1)]
    assert list(inverted(bi.inverse)) == [(1, 'one'), (2, 'two')]
    assert list(inverted(PairBimap({}, {}))) == []
    mutable = MutablePairBimap({}, {})
    mutable.update({3: 'three', 4: 'four'})
    assert list(inverted(mutable)) == [('three', 3), ('four', 4)]
    assert dict(inverted(mutable)) == {'three': 3, 'four': 4}


@pytest.mark.parametrize('bidict_cls', [bidict, frozenbidict, OrderedBidict])
def test_dunder_inverted_of_library_bidicts(bidict_cls: type[t.Any]) -> None:
    bi = bidict_cls({1: 'one', 2: 'two'})
    it = bi.__inverted__()
    assert isinstance(it, Iterator)
    assert list(it) == [('one', 1), ('two', 2)]
    assert list(it) == []
    assert list(bi.inverse.__inverted__()) == [(1, 'one'), (2, 'two')]
    assert list(bidict_cls().__inverted__()) == []


def test_dunder_inverted_of_library_bidict_follows_mutations() -> None:
    bi = bidict({1: 'one'})
    assert list(bi.__inverted__()) == [('one', 1)]
    bi[2] = 'two'
    assert list(bi.__inverted__()) == [('one', 1), ('two', 2)]
    bi.forceput(3, 'one')
    assert sorted(bi.__inverted__()) == [('one', 3), ('two', 2)]
    bi.clear()
    assert list(bi.__inverted__()) == []


def test_library_bidicts_are_instances() -> None:
    for mutable in (bidict({1: 'one'}), OrderedBidict({1: 'one'})):
        assert isinstance(mutable, BidirectionalMapping)
        assert isinstance(mutable, MutableBidirectionalMapping)
        assert isinstance(mutable.inverse, BidirectionalMapping)
        assert isinstance(mutable.inverse, MutableBidirectionalMapping)
    frozen = frozenbidict({1: 'one'})
    assert isinstance(frozen, BidirectionalMapping)
    assert not isinstance(frozen, MutableBidirectionalMapping)
    assert isinstance(frozen.inverse, BidirectionalMapping)
    assert not isinstance(frozen.inverse, MutableBidirectionalMapping)
    assert not isinstance({1: 'one'}, BidirectionalMapping)
    assert not isinstance({1: 'one'}, MutableBidirectionalMapping)


def test_mapping_methods_of_an_immutable_subclass() -> None:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    assert isinstance(bi, BidirectionalMapping)
    assert isinstance(bi, Mapping)
    assert not isinstance(bi, MutableBidirectionalMapping)
    assert not isinstance(bi, MutableMapping)
    assert 1 in bi
    assert 3 not in bi
    assert 'one' not in bi
    assert 'one' in bi.inverse
    assert bi.get(2) == 'two'
    assert bi.get(3) is None
    assert bi.get(3, 'three') == 'three'
    assert list(bi.keys()) == [1, 2]
    assert list(bi.values()) == ['one', 'two']
    assert list(bi.items()) == [(1, 'one'), (2, 'two')]
    assert list(bi.inverse.items()) == [('two', 2), ('one', 1)]
    assert bi == {1: 'one', 2: 'two'}
    assert bi != {1: 'one'}
    assert bi.inverse == {'one': 1, 'two': 2}
    assert bi.inverse.inverse == bi
    with pytest.raises(KeyError):
        operator.getitem(bi, 3)


def test_mapping_methods_of_a_mutable_subclass() -> None:
    bi = MutablePairBimap({}, {})
    assert isinstance(bi, MutableBidirectionalMapping)
    assert isinstance(bi, BidirectionalMapping)
    assert isinstance(bi, MutableMapping)
    assert isinstance(bi.inverse, MutableBidirectionalMapping)
    bi.update({1: 'one', 2: 'two'})
    assert bi == {1: 'one', 2: 'two'}
    assert bi.setdefault(3, 'three') == 'three'
    assert bi.setdefault(3, 'THREE') == 'three'
    assert bi.pop(1) == 'one'
    assert bi.pop(1, 'gone') == 'gone'
    with pytest.raises(KeyError):
        bi.pop(1)
    assert list(bi.items()) == [(2, 'two'), (3, 'three')]
    assert list(bi.__inverted__()) == [('two', 2), ('three', 3)]
    # A write through the inverse shows in the forward direction.
    bi.inverse['four'] = 4
    assert bi[4] == 'four'
    assert list(bi.__inverted__()) == [('two', 2), ('three', 3), ('four', 4)]
    popped_key, popped_val = bi.popitem()
    assert (popped_key, popped_val) in {(2, 'two'), (3, 'three'), (4, 'four')}
    assert popped_key not in bi
    assert popped_val not in bi.inverse
    assert len(bi) == 2
    assert len(bi.inverse) == 2
    bi.clear()
    assert len(bi) == 0
    assert list(bi.__inverted__()) == []
    with pytest.raises(KeyError):
        bi.popitem()


def test_inverse_of_mutable_abc_raises_when_reached_from_an_override() -> None:
    # Overrides `inverse`, but merely calls the abstract superclass implementation.
    class DefersToAbstractInverse(MutableBidirectionalMapping[t.Any, t.Any]):
        __getitem__ = __iter__ = __len__ = __setitem__ = __delitem__ = ...

        @property
        @override
        def inverse(self) -> t.Any:
            return super().inverse

    bi = DefersToAbstractInverse()
    assert isinstance(bi, MutableBidirectionalMapping)
    with pytest.raises(NotImplementedError):
        bi.inverse  # ruff: ignore[useless-expression]  # evaluating it is the point: it must raise
    # __inverted__ goes through `inverse`, and so fails the same way.
    with pytest.raises(NotImplementedError):
        bi.__inverted__()


def test_register_makes_a_virtual_subclass() -> None:
    class Unrelated:
        """Has an `inverse`, but neither subclasses the ABC nor is registered with it."""

        inverse = None

    assert not issubclass(Unrelated, BidirectionalMapping)
    assert not isinstance(Unrelated(), BidirectionalMapping)

    class Registered:
        pass

    assert not isinstance(Registered(), BidirectionalMapping)
    assert BidirectionalMapping.register(Registered) == Registered
    assert issubclass(Registered, BidirectionalMapping)
    assert isinstance(Registered(), BidirectionalMapping)
    assert isinstance(Registered(), Mapping)
    assert not isinstance(Registered(), MutableBidirectionalMapping)
    assert not isinstance(Registered(), MutableMapping)
    # Registering one class says nothing of another.
    assert not isinstance(Unrelated(), BidirectionalMapping)


def test_register_with_the_mutable_abc() -> None:
    class Registered:
        pass

    assert not isinstance(Registered(), MutableBidirectionalMapping)
    assert MutableBidirectionalMapping.register(Registered) == Registered
    assert isinstance(Registered(), MutableBidirectionalMapping)
    assert isinstance(Registered(), BidirectionalMapping)
    assert isinstance(Registered(), MutableMapping)
    assert isinstance(Registered(), Mapping)
