# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Scenarios for the :class:`bidict.BidirectionalMapping` and :class:`bidict.MutableBidirectionalMapping` ABCs."""

from __future__ import annotations

import typing as t
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import MutableMapping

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


class DefersToAbstractInverse(BidirectionalMapping[t.Any, t.Any]):
    """Overrides `inverse`, but merely calls the abstract superclass implementation."""

    __getitem__ = __iter__ = __len__ = ...

    @property
    @override
    def inverse(self) -> t.Any:
        return super().inverse


class MutableDefersToAbstractInverse(MutableBidirectionalMapping[t.Any, t.Any]):
    """Like DefersToAbstractInverse, below the mutable ABC."""

    __getitem__ = __iter__ = __len__ = __setitem__ = __delitem__ = ...

    @property
    @override
    def inverse(self) -> t.Any:
        return super().inverse


def scenario_dunder_inverted_inverse_in_other_order_than_forward() -> list[t.Any]:
    bi = PairBimap({1: 'one', 2: 'two', 3: 'three'}, {'three': 3, 'one': 1, 'two': 2})
    return list(bi.__inverted__())


def scenario_dunder_inverted_empty_bimap() -> list[t.Any]:
    return list(PairBimap({}, {}).__inverted__())


def scenario_dunder_inverted_single_item() -> list[t.Any]:
    return list(PairBimap({'key': 'val'}, {'val': 'key'}).__inverted__())


def scenario_dunder_inverted_one_iterator_read_twice() -> list[t.Any]:
    it = PairBimap({1: 'one', 2: 'two'}, {'one': 1, 'two': 2}).__inverted__()
    return [list(it), list(it)]


def scenario_dunder_inverted_called_twice() -> list[t.Any]:
    bi = PairBimap({1: 'one', 2: 'two'}, {'one': 1, 'two': 2})
    return [list(bi.__inverted__()), list(bi.__inverted__())]


def scenario_dunder_inverted_next_past_the_end() -> t.Any:
    it = PairBimap({1: 'one'}, {'one': 1}).__inverted__()
    next(it)
    return next(it)


def scenario_dunder_inverted_of_inverse_and_of_its_inverse() -> list[t.Any]:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    return [list(bi.inverse.__inverted__()), list(bi.inverse.inverse.__inverted__())]


def scenario_dunder_inverted_after_setitem_replace_and_delitem() -> list[t.Any]:
    bi = MutablePairBimap({}, {})
    seen = [list(bi.__inverted__())]
    bi[1] = 'one'
    bi[2] = 'two'
    seen.append(list(bi.__inverted__()))
    bi[1] = 'ONE'
    seen.append(list(bi.__inverted__()))
    del bi[2]
    seen.append(list(bi.__inverted__()))
    return seen


def scenario_dunder_inverted_after_update_pop_and_clear() -> list[t.Any]:
    bi = MutablePairBimap({}, {})
    bi.update({1: 'one', 2: 'two', 3: 'three'})
    seen = [list(bi.__inverted__())]
    bi.pop(2)
    seen.append(list(bi.__inverted__()))
    bi.clear()
    seen.append(list(bi.__inverted__()))
    return seen


def scenario_dunder_inverted_after_write_through_inverse() -> list[t.Any]:
    bi = MutablePairBimap({1: 'one'}, {'one': 1})
    bi.inverse['two'] = 2
    return [list(bi.__inverted__()), list(bi.inverse.__inverted__())]


def scenario_inverted_function_on_custom_bimap() -> list[t.Any]:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    return [list(inverted(bi)), list(inverted(bi.inverse)), list(inverted(inverted(bi)))]


def scenario_inverted_function_on_empty_custom_bimap() -> list[t.Any]:
    return list(inverted(PairBimap({}, {})))


def scenario_dunder_inverted_on_library_bidicts() -> dict[str, t.Any]:
    items = {1: 'one', 2: 'two', 3: 'three'}
    return {
        'bidict': list(bidict(items).__inverted__()),
        'frozenbidict': list(frozenbidict(items).__inverted__()),
        'OrderedBidict': list(OrderedBidict(items).__inverted__()),
        'bidict.inverse': list(bidict(items).inverse.__inverted__()),
        'empty': list(bidict().__inverted__()),
    }


def scenario_dunder_inverted_on_ordered_bidict_after_move_to_end() -> list[t.Any]:
    bi = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    bi.move_to_end(1)
    return list(bi.__inverted__())


def scenario_super_inverse_from_overriding_property() -> t.Any:
    return DefersToAbstractInverse().inverse


def scenario_super_inverse_from_overriding_property_of_mutable_subclass() -> t.Any:
    return MutableDefersToAbstractInverse().inverse


def scenario_dunder_inverted_when_inverse_defers_to_abstract_base() -> t.Any:
    return DefersToAbstractInverse().__inverted__()


def scenario_instantiate_bidirectional_mapping() -> t.Any:
    abstract: type[t.Any] = BidirectionalMapping
    return abstract()


def scenario_instantiate_mutable_bidirectional_mapping() -> t.Any:
    abstract: type[t.Any] = MutableBidirectionalMapping
    return abstract()


def scenario_instantiate_subclass_without_inverse() -> t.Any:
    members = {
        '__getitem__': PairBimap.__getitem__,
        '__iter__': PairBimap.__iter__,
        '__len__': PairBimap.__len__,
    }
    incomplete: type[t.Any] = type('NoInverse', (BidirectionalMapping,), members)
    return incomplete()


def scenario_instantiate_mutable_subclass_with_inverse_only() -> t.Any:
    incomplete: type[t.Any] = type('InverseOnly', (MutableBidirectionalMapping,), {'inverse': PairBimap.inverse})
    return incomplete()


def scenario_abstract_method_names_of_bidirectional_mapping() -> list[str]:
    return sorted(BidirectionalMapping.__abstractmethods__)


def scenario_abstract_method_names_of_mutable_bidirectional_mapping() -> list[str]:
    return sorted(MutableBidirectionalMapping.__abstractmethods__)


def scenario_subclass_relations_of_the_two_classes() -> dict[str, bool]:
    return {
        'bimap is a Mapping': issubclass(BidirectionalMapping, Mapping),
        'bimap is a MutableMapping': issubclass(BidirectionalMapping, MutableMapping),
        'bimap is a mutable bimap': issubclass(BidirectionalMapping, MutableBidirectionalMapping),
        'mutable bimap is a bimap': issubclass(MutableBidirectionalMapping, BidirectionalMapping),
        'mutable bimap is a MutableMapping': issubclass(MutableBidirectionalMapping, MutableMapping),
        'dict is a bimap': issubclass(dict, BidirectionalMapping),
    }


def scenario_isinstance_of_library_bidicts_and_dict() -> dict[str, list[bool]]:
    objs: dict[str, object] = {
        'bidict': bidict(),
        'frozenbidict': frozenbidict(),
        'OrderedBidict': OrderedBidict(),
        'bidict.inverse': bidict().inverse,
        'frozenbidict.inverse': frozenbidict().inverse,
        'dict': {},
    }
    return {
        name: [isinstance(obj, BidirectionalMapping), isinstance(obj, MutableBidirectionalMapping)]
        for name, obj in objs.items()
    }


def scenario_isinstance_of_unregistered_class_with_inverse_attribute() -> list[bool]:
    class Unrelated:
        """Has an `inverse` and an `__inverted__`, but is no subclass and is not registered."""

        inverse = None
        __inverted__ = None

    return [
        issubclass(Unrelated, BidirectionalMapping),
        isinstance(Unrelated(), BidirectionalMapping),
        isinstance(Unrelated(), MutableBidirectionalMapping),
    ]


def scenario_register_plain_class_with_bidirectional_mapping() -> list[t.Any]:
    class Registered:
        pass

    before = [isinstance(Registered(), BidirectionalMapping), isinstance(Registered(), Mapping)]
    returned = BidirectionalMapping.register(Registered)
    after = [
        isinstance(Registered(), BidirectionalMapping),
        isinstance(Registered(), Mapping),
        isinstance(Registered(), MutableBidirectionalMapping),
        isinstance(Registered(), MutableMapping),
    ]
    return [before, returned.__name__, after]


def scenario_register_plain_class_with_mutable_bidirectional_mapping() -> list[t.Any]:
    class Registered:
        pass

    before = [isinstance(Registered(), MutableBidirectionalMapping), isinstance(Registered(), BidirectionalMapping)]
    returned = MutableBidirectionalMapping.register(Registered)
    after = [
        isinstance(Registered(), MutableBidirectionalMapping),
        isinstance(Registered(), BidirectionalMapping),
        isinstance(Registered(), MutableMapping),
        isinstance(Registered(), Mapping),
    ]
    return [before, returned.__name__, after]


def scenario_register_same_class_twice() -> list[bool]:
    class Registered:
        pass

    BidirectionalMapping.register(Registered)
    BidirectionalMapping.register(Registered)
    return [isinstance(Registered(), BidirectionalMapping), isinstance(Registered(), MutableBidirectionalMapping)]


def scenario_mapping_methods_of_custom_bimap() -> dict[str, t.Any]:
    bi = PairBimap({1: 'one', 2: 'two'}, {'two': 2, 'one': 1})
    return {
        'contains key': 1 in bi,
        'contains value': 'one' in bi,
        'get missing': bi.get(3),
        'get default': bi.get(3, 'three'),
        'keys': list(bi.keys()),
        'values': list(bi.values()),
        'items': list(bi.items()),
        'inverse items': list(bi.inverse.items()),
        'equals dict': bi == {2: 'two', 1: 'one'},
        'inverse equals dict': bi.inverse == {'one': 1, 'two': 2},
        'equals smaller dict': bi == {1: 'one'},
    }


def scenario_getitem_of_missing_key_on_custom_bimap() -> t.Any:
    return PairBimap({1: 'one'}, {'one': 1})['missing']


def scenario_mutable_mapping_methods_of_custom_bimap() -> dict[str, t.Any]:
    bi = MutablePairBimap({}, {})
    bi.update({1: 'one', 2: 'two'})
    shown: dict[str, t.Any] = {'setdefault new': bi.setdefault(3, 'three')}
    shown['setdefault old'] = bi.setdefault(3, 'THREE')
    shown['pop'] = bi.pop(1)
    shown['pop default'] = bi.pop(1, 'gone')
    shown['items'] = list(bi.items())
    shown['inverted'] = list(bi.__inverted__())
    bi.clear()
    shown['len after clear'] = [len(bi), len(bi.inverse)]
    shown['inverted after clear'] = list(bi.__inverted__())
    return shown


def scenario_repr_of_the_two_classes_and_a_subscripted_one() -> list[str]:
    return [
        repr(BidirectionalMapping),
        repr(MutableBidirectionalMapping),
        repr(BidirectionalMapping[int, str]),
        repr(MutableBidirectionalMapping[str, int]),
    ]
