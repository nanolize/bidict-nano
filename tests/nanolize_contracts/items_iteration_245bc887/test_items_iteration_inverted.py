"""Tests of :func:`bidict.inverted` through the public interface."""

from __future__ import annotations

import typing as t
from collections import Counter
from collections import OrderedDict
from collections import UserDict
from collections.abc import Iterator
from itertools import count
from itertools import islice
from types import MappingProxyType

import pytest

from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict
from bidict import inverted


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


class HasInvertedMethod:
    """Not iterable and no mapping: all it has is an __inverted__ method."""

    def __init__(self, result: t.Any) -> None:
        self.result = result

    def __inverted__(self) -> t.Any:
        return self.result


class DictWithInvertedMethod(dict[t.Any, t.Any]):
    def __inverted__(self) -> Iterator[tuple[t.Any, t.Any]]:
        return iter([('from __inverted__', 0)])


class DictWithInvertedNone(dict[t.Any, t.Any]):
    __inverted__ = None


class DictWithInvertedString(dict[t.Any, t.Any]):
    __inverted__ = 'not callable'


class InvertedMethodRaises:
    def __inverted__(self) -> t.Any:
        raise LookupError('no inverse here')


def test_dict_yields_each_item_swapped_in_order() -> None:
    assert list(inverted({1: 'one', 2: 'two', 3: 'three'})) == [('one', 1), ('two', 2), ('three', 3)]


def test_dict_with_one_item() -> None:
    it = inverted({1: 'one'})
    assert next(it) == ('one', 1)
    assert dict(inverted({1: 'one'})) == {'one': 1}


def test_list_of_pairs() -> None:
    assert list(inverted([(1, 'one'), (2, 'two')])) == [('one', 1), ('two', 2)]


def test_tuple_of_pairs() -> None:
    assert list(inverted(((2, 4), (3, 9)))) == [(4, 2), (9, 3)]


def test_generator_of_pairs() -> None:
    assert list(inverted((i * i, i) for i in range(2, 5))) == [(2, 4), (3, 9), (4, 16)]


def test_iterator_of_pairs_is_used_up() -> None:
    source = iter([(1, 'one'), (2, 'two')])
    assert list(inverted(source)) == [('one', 1), ('two', 2)]
    assert list(source) == []


@pytest.mark.parametrize(
    'make_empty',
    [dict, list, tuple, frozenset, OrderedDict, bidict, frozenbidict, OrderedBidict, lambda: iter(())],
    ids=['dict', 'list', 'tuple', 'frozenset', 'OrderedDict', 'bidict', 'frozenbidict', 'OrderedBidict', 'iterator'],
)
def test_empty_argument_yields_nothing(make_empty: t.Any) -> None:
    it = inverted(make_empty())
    assert list(it) == []
    with pytest.raises(StopIteration):
        next(iter(inverted(make_empty())))


def test_repeated_keys_and_values_are_all_kept() -> None:
    pairs = [(1, 'a'), (1, 'b'), (2, 'a'), (1, 'a')]
    assert list(inverted(pairs)) == [('a', 1), ('b', 1), ('a', 2), ('a', 1)]
    assert list(inverted({1: 'a', 2: 'a'})) == [('a', 1), ('a', 2)]


def test_values_need_not_be_hashable() -> None:
    assert list(inverted({1: [1, 2], 2: {'k': None}})) == [([1, 2], 1), ({'k': None}, 2)]


def test_none_and_tuples_as_keys_and_values() -> None:
    assert list(inverted({None: (1, 2), (3, 4): None})) == [((1, 2), None), (None, (3, 4))]


def test_items_given_as_lists_come_out_as_tuples() -> None:
    arg: t.Any = [[1, 'one'], [2, 'two']]
    assert list(inverted(arg)) == [('one', 1), ('two', 2)]


def test_inverting_twice_gives_the_items_back() -> None:
    pairs = [(1, 'a'), (1, 'b'), (2, 'a')]
    assert list(inverted(inverted(pairs))) == pairs
    assert list(inverted(inverted({1: 'one', 2: 'two'}))) == [(1, 'one'), (2, 'two')]
    assert list(inverted(inverted(inverted(pairs)))) == [('a', 1), ('b', 1), ('a', 2)]


def test_argument_is_left_unchanged() -> None:
    mapping = {1: 'one', 2: 'two'}
    pairs = [(1, 'one'), (2, 'two')]
    ordered = OrderedBidict(pairs)
    assert list(inverted(mapping)) == [('one', 1), ('two', 2)]
    assert list(inverted(pairs)) == [('one', 1), ('two', 2)]
    assert list(inverted(ordered)) == [('one', 1), ('two', 2)]
    assert mapping == {1: 'one', 2: 'two'}
    assert pairs == [(1, 'one'), (2, 'two')]
    assert list(ordered.items()) == [(1, 'one'), (2, 'two')]
    assert list(ordered.inverse.items()) == [('one', 1), ('two', 2)]


@pytest.mark.parametrize(
    'make_arg',
    [
        lambda: {1: 'one', 2: 'two'},
        lambda: [(1, 'one'), (2, 'two')],
        lambda: OrderedBidict({1: 'one', 2: 'two'}),
        lambda: OrderedBidict({'one': 1, 'two': 2}).inverse,
    ],
    ids=['dict', 'list', 'OrderedBidict', 'inverse of OrderedBidict'],
)
def test_result_is_an_iterator_that_is_read_once(make_arg: t.Any) -> None:
    it = inverted(make_arg())
    assert isinstance(it, Iterator)
    assert next(it) == ('one', 1)
    assert list(it) == [('two', 2)]
    assert list(it) == []
    with pytest.raises(StopIteration):
        next(it)
    # A second call starts over from the first item.
    assert next(inverted(make_arg())) == ('one', 1)


@pytest.mark.parametrize('bidict_t', [bidict, frozenbidict, OrderedBidict])
def test_result_for_a_bidict_is_an_iterator_that_is_read_once(bidict_t: t.Any) -> None:
    it = inverted(bidict_t({1: 'one'}))
    assert isinstance(it, Iterator)
    assert next(it) == ('one', 1)
    assert list(it) == []
    with pytest.raises(StopIteration):
        next(it)


def test_items_are_inverted_as_they_are_read_from_an_endless_generator() -> None:
    it = inverted((i, i * i) for i in count(2))
    assert list(islice(it, 3)) == [(4, 2), (9, 3), (16, 4)]
    assert next(it) == (25, 5)


@pytest.mark.parametrize(
    'make_mapping',
    [OrderedDict, UserDict, MappingProxyType, Counter],
    ids=['OrderedDict', 'UserDict', 'MappingProxyType', 'Counter'],
)
def test_other_mappings(make_mapping: t.Any) -> None:
    assert list(inverted(make_mapping({'a': 1, 'b': 2}))) == [(1, 'a'), (2, 'b')]


def test_object_with_keys_and_getitem_only() -> None:
    arg: t.Any = KeysAndGetItem({'ab': 1, 'cd': 2, 'ef': 1})
    assert list(inverted(arg)) == [(1, 'ab'), (2, 'cd'), (1, 'ef')]
    empty: t.Any = KeysAndGetItem({})
    assert list(inverted(empty)) == []


def test_object_with_keys_from_getattr_is_read_as_a_mapping() -> None:
    # Read as an iterable of items, the two-character keys would give ('b', 'a') and ('d', 'c').
    arg: t.Any = KeysViaGetattr({'ab': 1, 'cd': 2})
    assert list(inverted(arg)) == [(1, 'ab'), (2, 'cd')]


def test_sequence_with_getitem_only() -> None:
    arg: t.Any = LegacySequence([(1, 'one'), (2, 'two')])
    assert list(inverted(arg)) == [('one', 1), ('two', 2)]
    empty: t.Any = LegacySequence([])
    assert list(inverted(empty)) == []


def test_bidict_yields_the_items_of_its_inverse() -> None:
    assert dict(inverted(bidict({1: 'one'}))) == {'one': 1}
    assert list(inverted(bidict({1: 'one'}))) == [('one', 1)]
    assert sorted(inverted(bidict({1: 'one', 2: 'two', 3: 'three'}))) == [('one', 1), ('three', 3), ('two', 2)]
    assert sorted(inverted(frozenbidict({1: 'one', 2: 'two'}))) == [('one', 1), ('two', 2)]
    assert sorted(inverted(bidict({1: 'one', 2: 'two'}).inverse)) == [(1, 'one'), (2, 'two')]


def test_ordered_bidict_keeps_its_order() -> None:
    ordered = OrderedBidict({2: 4, 3: 9, 1: 1})
    assert list(inverted(ordered)) == [(4, 2), (9, 3), (1, 1)]
    assert list(inverted(ordered.inverse)) == [(2, 4), (3, 9), (1, 1)]
    assert list(inverted(inverted(ordered))) == [(2, 4), (3, 9), (1, 1)]


def test_bidict_is_inverted_as_it_is_at_the_time_of_the_call() -> None:
    ordered = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    assert list(inverted(ordered)) == [('one', 1), ('two', 2), ('three', 3)]
    del ordered[2]
    ordered[4] = 'four'
    ordered.move_to_end(1)
    assert list(inverted(ordered)) == [('three', 3), ('four', 4), ('one', 1)]
    ordered.forceput(5, 'three')
    assert list(inverted(ordered)) == [('three', 5), ('four', 4), ('one', 1)]
    ordered.clear()
    assert list(inverted(ordered)) == []


def test_result_builds_the_inverse_mapping() -> None:
    forward = {1: 'one', 2: 'two'}
    assert dict(inverted(forward)) == {'one': 1, 'two': 2}
    assert bidict(inverted(forward)) == bidict(forward).inverse
    assert list(OrderedBidict(inverted(forward)).items()) == [('one', 1), ('two', 2)]
    assert dict(inverted(bidict(forward))) == {'one': 1, 'two': 2}


def test_inverted_method_result_is_returned_as_it_is() -> None:
    result = [('x', 1), ('y', 2)]
    arg: t.Any = HasInvertedMethod(result)
    assert inverted(arg) == [('x', 1), ('y', 2)]
    assert inverted(arg) == [('x', 1), ('y', 2)]
    result.append(('z', 3))
    assert inverted(arg) == [('x', 1), ('y', 2), ('z', 3)]
    other: t.Any = HasInvertedMethod('anything at all')
    assert inverted(other) == 'anything at all'
    none: t.Any = HasInvertedMethod(None)
    assert inverted(none) is None


def test_inverted_method_comes_before_the_items() -> None:
    arg = DictWithInvertedMethod({1: 'one', 2: 'two'})
    assert list(inverted(arg)) == [('from __inverted__', 0)]
    assert list(arg.items()) == [(1, 'one'), (2, 'two')]


def test_inverted_method_error_is_passed_on() -> None:
    arg: t.Any = InvertedMethodRaises()
    with pytest.raises(LookupError, match='^no inverse here$'):
        inverted(arg)


@pytest.mark.parametrize('dict_t', [DictWithInvertedNone, DictWithInvertedString])
def test_inverted_attribute_that_is_not_callable_is_ignored(dict_t: t.Any) -> None:
    assert list(inverted(dict_t({1: 'one', 2: 'two'}))) == [('one', 1), ('two', 2)]
    assert list(inverted(dict_t())) == []


def test_argument_by_keyword() -> None:
    assert list(inverted(arg={1: 'one'})) == [('one', 1)]


@pytest.mark.parametrize('bad', [5, None, 1.5, object()], ids=['int', 'None', 'float', 'object'])
def test_argument_that_is_not_iterable_is_rejected(bad: t.Any) -> None:
    with pytest.raises(TypeError):
        list(inverted(bad))


def test_items_that_are_not_pairs_are_rejected() -> None:
    arg: t.Any = [1, 2]
    with pytest.raises(TypeError):
        list(inverted(arg))
    mixed: t.Any = [(1, 'one'), None]
    with pytest.raises(TypeError):
        list(inverted(mixed))


def test_call_without_argument_is_rejected() -> None:
    fn: t.Any = inverted
    with pytest.raises(TypeError):
        fn()
    with pytest.raises(TypeError):
        fn({1: 'one'}, {2: 'two'})
