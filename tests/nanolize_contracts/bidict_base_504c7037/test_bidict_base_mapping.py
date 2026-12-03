"""Construction, lookup, repr and duplicate detection of the read-only bidict behaviour."""

from __future__ import annotations

import operator
import typing as t
from collections import UserDict

import pytest

from bidict import DROP_NEW
from bidict import DROP_OLD
from bidict import ON_DUP_RAISE
from bidict import RAISE
from bidict import BidictBase
from bidict import DuplicationError
from bidict import KeyAndValueDuplicationError
from bidict import KeyDuplicationError
from bidict import OnDup
from bidict import OrderedBidict
from bidict import ValueDuplicationError
from bidict import bidict
from bidict import frozenbidict


BASE_TYPES: list[t.Any] = [BidictBase, bidict, frozenbidict]
ALL_TYPES: list[t.Any] = [BidictBase, bidict, frozenbidict, OrderedBidict]
MUTABLE_TYPES: list[t.Any] = [bidict, OrderedBidict]


class KeysAndGetItem:
    """Not a Mapping and not iterable: only keys() and __getitem__, which dict() accepts."""

    def __init__(self, data: dict[t.Any, t.Any]) -> None:
        self.data = data

    def keys(self) -> list[t.Any]:
        return list(self.data)

    def __getitem__(self, key: t.Any) -> t.Any:
        return self.data[key]


class LegacySequence:
    """Iterable only through the legacy __getitem__ protocol."""

    def __init__(self, items: list[tuple[t.Any, t.Any]]) -> None:
        self.items = items

    def __getitem__(self, index: int) -> tuple[t.Any, t.Any]:
        return self.items[index]


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_empty_construction(bi_t: t.Any) -> None:
    for empty in (bi_t(), bi_t({}), bi_t([]), bi_t(())):
        assert len(empty) == 0
        assert list(empty) == []
        assert dict(empty) == {}
        assert not empty
        assert len(empty.inverse) == 0
        assert 1 not in empty


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_construction_from_mapping_items_and_keywords(bi_t: t.Any) -> None:
    expected = {'a': 1, 'b': 2}
    made = (
        bi_t({'a': 1, 'b': 2}),
        bi_t([('a', 1), ('b', 2)]),
        bi_t(a=1, b=2),
        bi_t({'a': 1}, b=2),
        bi_t([('a', 1)], b=2),
        bi_t(bi_t(expected)),
        bi_t(pair for pair in [('a', 1), ('b', 2)]),
        bi_t(KeysAndGetItem({'a': 1, 'b': 2})),
        bi_t(LegacySequence([('a', 1), ('b', 2)])),
    )
    for b in made:
        assert dict(b) == expected
        assert list(b.items()) == [('a', 1), ('b', 2)]
        assert dict(b.inverse) == {1: 'a', 2: 'b'}
        assert len(b) == 2


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_positional_items_are_processed_before_keywords(bi_t: t.Any) -> None:
    b = bi_t([('z', 26), ('y', 25)], a=1)
    assert list(b) == ['z', 'y', 'a']
    assert list(b.inverse) == [26, 25, 1]


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_two_character_strings_are_taken_as_items(bi_t: t.Any) -> None:
    assert dict(bi_t(['ab', 'cd'])) == {'a': 'b', 'c': 'd'}


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_falsy_positional_argument_is_treated_as_empty(bi_t: t.Any) -> None:
    b = bi_t(UserDict(), a=1)
    assert dict(b) == {'a': 1}
    assert len(bi_t(UserDict())) == 0


@pytest.mark.parametrize('bi_t', BASE_TYPES)
@pytest.mark.parametrize('bad_args', [(None,), (0,), (1,), (False,), (True,), ({}, {}), ([1],)])
def test_construction_with_bad_arguments_raises_type_error(bi_t: t.Any, bad_args: t.Any) -> None:
    with pytest.raises(TypeError):
        bi_t(*bad_args)


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_len_iter_getitem_contains(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two', 3: 'three'})
    assert len(b) == 3
    assert len(b.inverse) == 3
    assert list(b) == [1, 2, 3]
    assert list(iter(b.inverse)) == ['one', 'two', 'three']
    assert b[1] == 'one'
    assert b[3] == 'three'
    assert b.inverse['two'] == 2
    assert 1 in b
    assert 'one' not in b
    assert 4 not in b
    assert 'one' in b.inverse
    assert 1 not in b.inverse
    assert bool(b) is True


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_getitem_of_missing_key_raises_key_error_with_the_key(bi_t: t.Any) -> None:
    b = bi_t({1: 'one'})
    with pytest.raises(KeyError) as excinfo:
        operator.getitem(b, 'one')
    assert excinfo.value.args == ('one',)
    with pytest.raises(KeyError) as excinfo:
        operator.getitem(b.inverse, 1)
    assert excinfo.value.args == (1,)
    with pytest.raises(KeyError):
        operator.getitem(bi_t(), 1)


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_unhashable_key_raises_type_error(bi_t: t.Any) -> None:
    b = bi_t({1: 'one'})
    with pytest.raises(TypeError):
        operator.contains(b, [1])
    with pytest.raises(TypeError):
        operator.getitem(b, [1])
    with pytest.raises(TypeError):
        bi_t({1: [1]})


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_repr_and_str(bi_t: t.Any) -> None:
    name = bi_t.__name__
    assert repr(bi_t()) == f'{name}()'
    b = bi_t({1: 'one', 2: 'two'})
    assert repr(b) == name + "({1: 'one', 2: 'two'})"
    assert str(b) == name + "({1: 'one', 2: 'two'})"
    assert repr(b.inverse) == name + "({'one': 1, 'two': 2})"
    assert repr(bi_t().inverse) == f'{name}()'


def test_repr_uses_the_name_of_a_subclass() -> None:
    class Elements(bidict[t.Any, t.Any]):
        pass

    b = Elements(H=1)
    assert repr(b) == "Elements({'H': 1})"
    assert repr(b.inverse) == "Elements({1: 'H'})"
    assert repr(Elements()) == 'Elements()'


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_duplicate_key_at_construction_keeps_the_last_value(bi_t: t.Any) -> None:
    b = bi_t([(1, 'a'), (2, 'b'), (1, 'c')])
    assert dict(b) == {1: 'c', 2: 'b'}
    assert dict(b.inverse) == {'c': 1, 'b': 2}
    assert 'a' not in b.inverse
    assert list(b) == [1, 2]
    assert dict(bi_t({'a': 1}, a=2)) == {'a': 2}


@pytest.mark.parametrize('bi_t', BASE_TYPES)
def test_identical_item_given_twice_is_a_no_op(bi_t: t.Any) -> None:
    b = bi_t([(1, 'a'), (2, 'b'), (1, 'a')])
    assert list(b.items()) == [(1, 'a'), (2, 'b')]
    assert list(b.inverse.items()) == [('a', 1), ('b', 2)]


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_duplicate_value_at_construction_raises(bi_t: t.Any) -> None:
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi_t([(1, 'a'), (2, 'a')])
    assert excinfo.value.args == ('a',)
    assert isinstance(excinfo.value, DuplicationError)
    assert not isinstance(excinfo.value, KeyDuplicationError)
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi_t({'a': 1}, b=1)
    assert excinfo.value.args == (1,)


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_item_duplicating_key_and_value_of_different_items_raises(bi_t: t.Any) -> None:
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        bi_t([(1, 'a'), (2, 'b'), (1, 'b')])
    assert excinfo.value.args == (1, 'b')
    assert isinstance(excinfo.value, KeyDuplicationError)
    assert isinstance(excinfo.value, ValueDuplicationError)


@pytest.mark.parametrize('bi_t', MUTABLE_TYPES)
def test_failed_update_is_rolled_back(bi_t: t.Any) -> None:
    b = bi_t({1: 'a', 2: 'b', 3: 'c'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        b.update([(4, 'd'), (5, 'e'), (6, 'a')])
    assert excinfo.value.args == ('a',)
    assert list(b.items()) == [(1, 'a'), (2, 'b'), (3, 'c')]
    assert list(b.inverse.items()) == [('a', 1), ('b', 2), ('c', 3)]
    assert 4 not in b
    assert 'd' not in b.inverse
    # The same bidict still takes a valid update after the failure.
    b.update([(4, 'd')])
    assert list(b.items()) == [(1, 'a'), (2, 'b'), (3, 'c'), (4, 'd')]
    assert b.inverse['d'] == 4


@pytest.mark.parametrize('bi_t', MUTABLE_TYPES)
def test_failed_putall_is_rolled_back_for_each_kind_of_duplication(bi_t: t.Any) -> None:
    b = bi_t({1: 'a', 2: 'b', 3: 'c'})
    before = list(b.items())
    before_inv = list(b.inverse.items())
    with pytest.raises(KeyDuplicationError) as excinfo:
        b.putall([(4, 'd'), (1, 'z')], ON_DUP_RAISE)
    assert excinfo.value.args == (1,)
    assert list(b.items()) == before
    assert list(b.inverse.items()) == before_inv
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        b.putall([(4, 'd'), (1, 'b')], OnDup(key=DROP_OLD, val=RAISE))
    assert excinfo.value.args == (1, 'b')
    assert list(b.items()) == before
    assert list(b.inverse.items()) == before_inv
    # An overwritten item is restored too, not only an added one removed.
    with pytest.raises(ValueDuplicationError):
        b.putall([(1, 'x'), (9, 'b')], OnDup(key=DROP_OLD, val=RAISE))
    assert list(b.items()) == before
    assert dict(b.inverse) == dict(before_inv)
    assert len(b.inverse) == 3
    assert 'x' not in b.inverse


@pytest.mark.parametrize('bi_t', MUTABLE_TYPES)
def test_update_with_malformed_last_item_is_rolled_back(bi_t: t.Any) -> None:
    b = bi_t({1: 'a'})
    with pytest.raises(TypeError):
        b.update([(2, 'b'), 3])
    assert dict(b) == {1: 'a'}
    assert dict(b.inverse) == {'a': 1}


@pytest.mark.parametrize('bi_t', MUTABLE_TYPES)
def test_drop_new_and_drop_old_duplication_actions(bi_t: t.Any) -> None:
    b = bi_t({1: 'a', 2: 'b'})
    b.putall([(1, 'z'), (3, 'b'), (4, 'd')], OnDup(key=DROP_NEW, val=DROP_NEW))
    assert dict(b) == {1: 'a', 2: 'b', 4: 'd'}
    assert dict(b.inverse) == {'a': 1, 'b': 2, 'd': 4}
    b.putall([(1, 'z'), (3, 'b')], OnDup(key=DROP_OLD, val=DROP_OLD))
    assert dict(b) == {1: 'z', 3: 'b', 4: 'd'}
    assert dict(b.inverse) == {'z': 1, 'b': 3, 'd': 4}
    # (4, 'z') duplicates the key of one item and the value of another: both give way.
    b.putall([(4, 'z')], OnDup(key=DROP_OLD, val=DROP_OLD))
    assert dict(b) == {4: 'z', 3: 'b'}
    assert dict(b.inverse) == {'z': 4, 'b': 3}
