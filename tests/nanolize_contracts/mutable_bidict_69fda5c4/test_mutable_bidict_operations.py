"""Tests of the mutating operations of MutableBidict, through bidict and OrderedBidict."""

from __future__ import annotations

import typing as t
from collections.abc import MutableMapping

import pytest

from bidict import DROP_NEW
from bidict import DROP_OLD
from bidict import ON_DUP_DROP_OLD
from bidict import RAISE
from bidict import KeyAndValueDuplicationError
from bidict import KeyDuplicationError
from bidict import MutableBidict
from bidict import OnDup
from bidict import OrderedBidict
from bidict import ValueDuplicationError
from bidict import bidict
from bidict import frozenbidict


mutable_types: tuple[t.Any, ...] = (bidict, OrderedBidict)
both = pytest.mark.parametrize('bi_t', mutable_types)


def assert_state(bi: t.Any, expected: dict[t.Any, t.Any]) -> None:
    """*bi* holds exactly *expected*, and its inverse exactly the inverted items."""
    assert dict(bi) == expected
    assert dict(bi.inverse) == {v: k for (k, v) in expected.items()}
    assert len(bi) == len(expected)


@both
def test_mutable_types_are_mutable_bidicts(bi_t: t.Any) -> None:
    assert issubclass(bi_t, MutableBidict)
    assert issubclass(bi_t, MutableMapping)
    assert isinstance(bi_t(), MutableBidict)
    assert not issubclass(frozenbidict, MutableBidict)


@both
def test_setitem_new_same_and_replacing(bi_t: t.Any) -> None:
    bi = bi_t()
    bi[1] = 'a'
    assert_state(bi, {1: 'a'})
    bi[1] = 'a'  # already associated: no-op
    assert_state(bi, {1: 'a'})
    bi[2] = 'b'
    assert_state(bi, {1: 'a', 2: 'b'})
    bi[1] = 'c'  # existing key, new value: the old value is replaced, as with dict
    assert_state(bi, {1: 'c', 2: 'b'})
    assert 'a' not in bi.inverse


@both
def test_setitem_duplicate_value_raises_and_changes_nothing(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi[3] = 'a'
    assert excinfo.value.args == ('a',)
    assert_state(bi, {1: 'a', 2: 'b'})
    with pytest.raises(KeyAndValueDuplicationError) as excinfo2:
        bi[1] = 'b'
    assert excinfo2.value.args == (1, 'b')
    assert_state(bi, {1: 'a', 2: 'b'})


@both
def test_setitem_through_inverse_changes_both_directions(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.inverse['a'] = 5
    assert_state(bi, {5: 'a', 2: 'b'})
    del bi.inverse['b']
    assert_state(bi, {5: 'a'})
    assert bi.inverse.pop('a') == 5
    assert_state(bi, {})


@both
def test_delitem_removes_item_and_missing_key_raises(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    del bi[1]
    assert_state(bi, {2: 'b'})
    with pytest.raises(KeyError) as excinfo:
        del bi[1]
    assert excinfo.value.args == (1,)
    assert_state(bi, {2: 'b'})
    del bi[2]
    assert_state(bi, {})
    bi[3] = 'a'  # a removed value is free again
    assert_state(bi, {3: 'a'})


@both
def test_put_raises_on_each_kind_of_duplication_by_default(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(KeyDuplicationError) as key_exc:
        bi.put(1, 'c')
    assert key_exc.value.args == (1,)
    with pytest.raises(ValueDuplicationError) as val_exc:
        bi.put(3, 'a')
    assert val_exc.value.args == ('a',)
    with pytest.raises(KeyAndValueDuplicationError) as both_exc:
        bi.put(1, 'b')
    assert both_exc.value.args == (1, 'b')
    assert_state(bi, {1: 'a', 2: 'b'})
    assert bi.put(1, 'a') is None  # the item is already there: no-op, no error
    assert_state(bi, {1: 'a', 2: 'b'})
    assert bi.put(3, 'c') is None
    assert_state(bi, {1: 'a', 2: 'b', 3: 'c'})


@both
def test_put_honors_on_dup_for_key_duplication(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.put(1, 'z', OnDup(key=DROP_NEW))
    assert_state(bi, {1: 'a', 2: 'b'})
    bi.put(1, 'z', OnDup(key=DROP_OLD))
    assert_state(bi, {1: 'z', 2: 'b'})
    with pytest.raises(KeyDuplicationError):
        bi.put(1, 'y', OnDup(key=RAISE))
    assert_state(bi, {1: 'z', 2: 'b'})


@both
def test_put_honors_on_dup_for_value_duplication(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.put(3, 'a', OnDup(val=DROP_NEW))
    assert_state(bi, {1: 'a', 2: 'b'})
    bi.put(3, 'a', OnDup(val=DROP_OLD))
    assert_state(bi, {3: 'a', 2: 'b'})
    with pytest.raises(ValueDuplicationError):
        bi.put(4, 'a', OnDup(key=DROP_OLD, val=RAISE))
    assert_state(bi, {3: 'a', 2: 'b'})


@both
def test_put_key_and_value_duplication_follows_on_dup_val(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.put(1, 'b', OnDup(key=DROP_OLD, val=DROP_NEW))
    assert_state(bi, {1: 'a', 2: 'b'})
    with pytest.raises(KeyAndValueDuplicationError):
        bi.put(1, 'b', OnDup(key=DROP_OLD, val=RAISE))
    assert_state(bi, {1: 'a', 2: 'b'})
    bi.put(1, 'b', OnDup(key=RAISE, val=DROP_OLD))
    assert_state(bi, {1: 'b'})


@both
def test_put_unhashable_raises_type_error_and_changes_nothing(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a'})
    with pytest.raises(TypeError):
        bi.put([], 'b')
    with pytest.raises(TypeError):
        bi[2] = []
    assert_state(bi, {1: 'a'})


@both
def test_forceput_replaces_whatever_duplicates(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b', 3: 'c'})
    assert bi.forceput(4, 'd') is None  # nothing duplicated
    assert_state(bi, {1: 'a', 2: 'b', 3: 'c', 4: 'd'})
    bi.forceput(1, 'z')  # key duplicated
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c', 4: 'd'})
    bi.forceput(5, 'b')  # value duplicated
    assert_state(bi, {1: 'z', 5: 'b', 3: 'c', 4: 'd'})
    bi.forceput(3, 'd')  # key and value duplicate different items: both are replaced
    assert_state(bi, {1: 'z', 5: 'b', 3: 'd'})
    bi.forceput(3, 'd')  # the item itself
    assert_state(bi, {1: 'z', 5: 'b', 3: 'd'})


@both
def test_putall_inserts_all_or_nothing(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    assert bi.putall([]) is None
    assert_state(bi, {1: 'a', 2: 'b'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi.putall([(3, 'c'), (4, 'a')])
    assert excinfo.value.args == ('a',)
    assert_state(bi, {1: 'a', 2: 'b'})  # (3, 'c') was not inserted either
    with pytest.raises(KeyDuplicationError):
        bi.putall({3: 'c', 1: 'z'})
    assert_state(bi, {1: 'a', 2: 'b'})
    bi.putall([(3, 'c'), (4, 'd')])
    assert_state(bi, {1: 'a', 2: 'b', 3: 'c', 4: 'd'})


@both
def test_putall_honors_on_dup(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.putall([(3, 'c'), (1, 'z'), (4, 'a')], OnDup(DROP_NEW, DROP_NEW))
    assert_state(bi, {1: 'a', 2: 'b', 3: 'c'})
    bi.putall([(5, 'e'), (4, 'a')], ON_DUP_DROP_OLD)
    assert_state(bi, {2: 'b', 3: 'c', 4: 'a', 5: 'e'})
    bi.putall({2: 'y'}, on_dup=OnDup(key=DROP_OLD))
    assert_state(bi, {2: 'y', 3: 'c', 4: 'a', 5: 'e'})


@both
def test_update_replaces_values_of_existing_keys_and_raises_on_duplicate_values(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    assert bi.update() is None
    assert_state(bi, {1: 'a', 2: 'b'})
    bi.update([(1, 'z'), (3, 'c')])
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi.update([(5, 'e'), (4, 'z')])
    assert excinfo.value.args == ('z',)
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c'})  # (5, 'e') was not inserted either
    with pytest.raises(KeyAndValueDuplicationError):
        bi.update({1: 'b'})
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c'})


@both
def test_update_takes_mapping_and_keywords(bi_t: t.Any) -> None:
    bi = bi_t({'x': 1})
    bi.update({'y': 2}, z=3, x=9)
    assert_state(bi, {'x': 9, 'y': 2, 'z': 3})
    bi.update(w=4)
    assert_state(bi, {'x': 9, 'y': 2, 'z': 3, 'w': 4})
    with pytest.raises(ValueDuplicationError):
        bi.update(v=2)
    assert_state(bi, {'x': 9, 'y': 2, 'z': 3, 'w': 4})
    with pytest.raises(TypeError):
        bi.update(5)
    assert_state(bi, {'x': 9, 'y': 2, 'z': 3, 'w': 4})


@both
def test_forceupdate_is_a_bulk_forceput(bi_t: t.Any) -> None:
    bi = bi_t()
    assert bi.forceupdate() is None
    assert_state(bi, {})
    bi.forceupdate([(1, 'a'), (2, 'b'), (3, 'a')])
    assert_state(bi, {2: 'b', 3: 'a'})
    bi.forceupdate({2: 'a'})
    assert_state(bi, {2: 'a'})
    bi.forceupdate({7: 'q'}, k='a')
    assert_state(bi, {'k': 'a', 7: 'q'})


@both
def test_pop_returns_value_and_removes_item(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    assert bi.pop(1) == 'a'
    assert_state(bi, {2: 'b'})
    with pytest.raises(KeyError) as excinfo:
        bi.pop(1)
    assert excinfo.value.args == (1,)
    assert bi.pop(1, None) is None
    assert bi.pop(1, 'default') == 'default'
    assert bi.pop(2, 'default') == 'b'
    assert_state(bi, {})
    with pytest.raises(KeyError):
        bi.pop(2)


@both
def test_popitem_until_empty_then_raises(bi_t: t.Any) -> None:
    start = {1: 'a', 2: 'b', 3: 'c'}
    bi = bi_t(start)
    remaining = dict(start)
    for _ in range(3):
        key, val = bi.popitem()
        assert remaining.pop(key) == val
        assert_state(bi, remaining)
    assert remaining == {}
    with pytest.raises(KeyError):
        bi.popitem()
    assert_state(bi, {})


@both
def test_popitem_of_single_item(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a'})
    assert bi.popitem() == (1, 'a')
    assert_state(bi, {})
    bi[2] = 'a'
    assert bi.inverse.popitem() == ('a', 2)
    assert_state(bi, {})


@both
def test_clear_empties_both_directions_and_can_be_repeated(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    inv = bi.inverse
    assert bi.clear() is None
    assert_state(bi, {})
    assert dict(inv) == {}
    bi.clear()  # clearing an empty bidict is fine
    assert_state(bi, {})
    bi[9] = 'a'  # values that were cleared are free again
    assert_state(bi, {9: 'a'})
    bi.inverse.clear()
    assert_state(bi, {})


@both
def test_ior_updates_in_place_like_update(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    alias = bi
    bi |= {3: 'c', 1: 'z'}
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c'})
    assert_state(alias, {1: 'z', 2: 'b', 3: 'c'})  # the object itself was updated
    assert isinstance(bi, bi_t)
    bi |= {}
    assert_state(bi, {1: 'z', 2: 'b', 3: 'c'})
    bi |= bi_t({4: 'd'})
    assert_state(alias, {1: 'z', 2: 'b', 3: 'c', 4: 'd'})


@both
def test_ior_with_duplicate_value_raises_and_changes_nothing(bi_t: t.Any) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi |= {8: 'x', 9: 'a'}
    assert excinfo.value.args == ('a',)
    assert_state(bi, {1: 'a', 2: 'b'})


def test_ordered_bidict_keeps_position_when_an_item_is_overwritten() -> None:
    bi: t.Any = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    bi[2] = 'z'
    assert list(bi.items()) == [(1, 'a'), (2, 'z'), (3, 'c')]
    assert list(bi.inverse.items()) == [('a', 1), ('z', 2), ('c', 3)]
    bi.forceput(3, 'a')
    assert list(bi.items()) == [(2, 'z'), (3, 'a')]
    bi.putall([(4, 'd'), (5, 'e')])
    assert list(bi.items()) == [(2, 'z'), (3, 'a'), (4, 'd'), (5, 'e')]
    del bi[3]
    assert bi.pop(4) == 'd'
    assert list(bi.items()) == [(2, 'z'), (5, 'e')]


def test_bidict_iterates_keys_in_insertion_order_after_mutation() -> None:
    bi: t.Any = bidict({1: 'a', 2: 'b', 3: 'c'})
    bi[2] = 'z'
    bi.update({4: 'd'})
    del bi[1]
    assert list(bi.items()) == [(2, 'z'), (3, 'c'), (4, 'd')]
    assert list(bi.values()) == ['z', 'c', 'd']
    assert repr(bi) == "bidict({2: 'z', 3: 'c', 4: 'd'})"
