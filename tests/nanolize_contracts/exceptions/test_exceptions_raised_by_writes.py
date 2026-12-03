"""Which duplication error a write raises, what it holds, and what the bidict holds after it."""

from __future__ import annotations

import operator
import typing as t

import pytest

from bidict import DROP_NEW
from bidict import DROP_OLD
from bidict import ON_DUP_DEFAULT
from bidict import ON_DUP_DROP_OLD
from bidict import ON_DUP_RAISE
from bidict import RAISE
from bidict import BidictException
from bidict import DuplicationError
from bidict import KeyAndValueDuplicationError
from bidict import KeyDuplicationError
from bidict import OnDup
from bidict import OrderedBidict
from bidict import ValueDuplicationError
from bidict import bidict
from bidict import frozenbidict


MBT = type[bidict[t.Any, t.Any]] | type[OrderedBidict[t.Any, t.Any]]
BT = MBT | type[frozenbidict[t.Any, t.Any]]

mutable_types: tuple[MBT, ...] = (bidict, OrderedBidict)
all_types: tuple[BT, ...] = (bidict, OrderedBidict, frozenbidict)


def is_exactly(exc: BaseException, exc_t: type[DuplicationError]) -> bool:
    """Whether *exc* is the given duplication error and not the more specific combined one."""
    if issubclass(exc_t, KeyAndValueDuplicationError):
        return isinstance(exc, KeyAndValueDuplicationError)
    return isinstance(exc, exc_t) and not isinstance(exc, KeyAndValueDuplicationError)


@pytest.mark.parametrize('bi_t', mutable_types)
def test_setitem_duplicate_value_raises_value_duplication_error(bi_t: MBT) -> None:
    bi = bi_t({1: 'a'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi[2] = 'a'
    assert is_exactly(excinfo.value, ValueDuplicationError)
    assert not isinstance(excinfo.value, KeyDuplicationError)
    assert excinfo.value.args == ('a',)
    assert str(excinfo.value) == 'a'
    assert dict(bi) == {1: 'a'}
    assert dict(bi.inverse) == {'a': 1}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_setitem_duplicate_key_only_overwrites_without_error(bi_t: MBT) -> None:
    # The default policy drops the old item on a duplicate key, so no error is raised.
    bi = bi_t({1: 'a'})
    bi[1] = 'b'
    assert dict(bi) == {1: 'b'}
    assert dict(bi.inverse) == {'b': 1}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_setitem_duplicate_key_and_value_raises_combined_error(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        bi[1] = 'b'
    assert excinfo.value.args == (1, 'b')
    assert str(excinfo.value) == "(1, 'b')"
    assert isinstance(excinfo.value, KeyDuplicationError)
    assert isinstance(excinfo.value, ValueDuplicationError)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    assert list(bi.inverse.items()) == [('a', 1), ('b', 2)]


@pytest.mark.parametrize('bi_t', mutable_types)
def test_put_duplicate_key_raises_key_duplication_error(bi_t: MBT) -> None:
    bi = bi_t({1: 'a'})
    with pytest.raises(KeyDuplicationError) as excinfo:
        bi.put(1, 'b')
    assert is_exactly(excinfo.value, KeyDuplicationError)
    assert not isinstance(excinfo.value, ValueDuplicationError)
    assert excinfo.value.args == (1,)
    assert str(excinfo.value) == '1'
    assert dict(bi) == {1: 'a'}
    assert dict(bi.inverse) == {'a': 1}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_put_duplicate_value_raises_value_duplication_error(bi_t: MBT) -> None:
    bi = bi_t({1: 'a'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi.put(2, 'a')
    assert is_exactly(excinfo.value, ValueDuplicationError)
    assert excinfo.value.args == ('a',)
    assert dict(bi) == {1: 'a'}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_put_duplicate_key_and_value_raises_combined_error(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        bi.put(2, 'a')
    assert excinfo.value.args == (2, 'a')
    assert dict(bi) == {1: 'a', 2: 'b'}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_put_existing_item_is_no_duplication(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    bi.put(1, 'a')
    bi.put(2, 'b', ON_DUP_RAISE)
    bi[1] = 'a'
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]


# What put(key, val, OnDup(key=..., val=...)) does to {1: 'a', 2: 'b'}:
# the error it raises with its arguments, or else the items it leaves.
PutCase = tuple[str, tuple[int, str], OnDup, type[DuplicationError] | None, tuple[t.Any, ...], dict[int, str]]
PUT_CASES: list[PutCase] = [
    # A key-only duplicate follows on_dup.key alone.
    ('key_raise', (1, 'c'), OnDup(key=RAISE, val=DROP_OLD), KeyDuplicationError, (1,), {}),
    ('key_raise_val_drop_new', (1, 'c'), OnDup(key=RAISE, val=DROP_NEW), KeyDuplicationError, (1,), {}),
    ('key_drop_old', (1, 'c'), OnDup(key=DROP_OLD, val=RAISE), None, (), {1: 'c', 2: 'b'}),
    ('key_drop_new', (1, 'c'), OnDup(key=DROP_NEW, val=RAISE), None, (), {1: 'a', 2: 'b'}),
    # A value-only duplicate follows on_dup.val alone.
    ('val_raise', (3, 'a'), OnDup(key=DROP_OLD, val=RAISE), ValueDuplicationError, ('a',), {}),
    ('val_raise_key_drop_new', (3, 'a'), OnDup(key=DROP_NEW, val=RAISE), ValueDuplicationError, ('a',), {}),
    ('val_drop_old', (3, 'a'), OnDup(key=RAISE, val=DROP_OLD), None, (), {3: 'a', 2: 'b'}),
    ('val_drop_new', (3, 'a'), OnDup(key=RAISE, val=DROP_NEW), None, (), {1: 'a', 2: 'b'}),
    # A duplicate of one item's key and another's value follows on_dup.val, whatever on_dup.key is.
    ('both_val_raise', (1, 'b'), OnDup(key=DROP_OLD, val=RAISE), KeyAndValueDuplicationError, (1, 'b'), {}),
    ('both_val_raise_key_raise', (1, 'b'), OnDup(key=RAISE, val=RAISE), KeyAndValueDuplicationError, (1, 'b'), {}),
    ('both_val_drop_old_key_raise', (1, 'b'), OnDup(key=RAISE, val=DROP_OLD), None, (), {1: 'b'}),
    ('both_val_drop_new_key_raise', (1, 'b'), OnDup(key=RAISE, val=DROP_NEW), None, (), {1: 'a', 2: 'b'}),
]


@pytest.mark.parametrize('bi_t', mutable_types)
@pytest.mark.parametrize(
    ('item', 'on_dup', 'exc_t', 'exc_args', 'items_after'),
    [case[1:] for case in PUT_CASES],
    ids=[case[0] for case in PUT_CASES],
)
def test_put_follows_on_dup(
    bi_t: MBT,
    item: tuple[int, str],
    on_dup: OnDup,
    exc_t: type[DuplicationError] | None,
    exc_args: tuple[t.Any, ...],
    items_after: dict[int, str],
) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    if exc_t is None:
        bi.put(*item, on_dup)
        assert dict(bi) == items_after
        assert dict(bi.inverse) == {v: k for (k, v) in items_after.items()}
        return
    with pytest.raises(DuplicationError) as excinfo:
        bi.put(*item, on_dup)
    assert is_exactly(excinfo.value, exc_t)
    assert excinfo.value.args == exc_args
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    assert list(bi.inverse.items()) == [('a', 1), ('b', 2)]


def test_named_policies_raise_where_they_say() -> None:
    # ON_DUP_DEFAULT: drop the old item on a duplicate key, raise on a duplicate value.
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'c', ON_DUP_DEFAULT)
    assert dict(bi) == {1: 'c', 2: 'b'}
    with pytest.raises(ValueDuplicationError) as val_info:
        bi.put(3, 'b', ON_DUP_DEFAULT)
    assert val_info.value.args == ('b',)
    # ON_DUP_RAISE: raise on either.
    with pytest.raises(KeyDuplicationError) as key_info:
        bi.put(1, 'd', ON_DUP_RAISE)
    assert key_info.value.args == (1,)
    assert not isinstance(key_info.value, ValueDuplicationError)
    # ON_DUP_DROP_OLD: never raise.
    bi.put(1, 'b', ON_DUP_DROP_OLD)
    assert dict(bi) == {1: 'b'}


@pytest.mark.parametrize('bi_t', all_types)
def test_init_with_duplicate_value_raises_value_duplication_error(bi_t: BT) -> None:
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi_t([(1, 'a'), (2, 'a')])
    assert is_exactly(excinfo.value, ValueDuplicationError)
    assert excinfo.value.args == ('a',)
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi_t({1: 'a', 2: 'b', 3: 'a'})
    assert excinfo.value.args == ('a',)
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi_t({1: 'a'}, b='a')
    assert excinfo.value.args == ('a',)


@pytest.mark.parametrize('bi_t', all_types)
def test_init_with_duplicate_key_and_value_raises_combined_error(bi_t: BT) -> None:
    # (1, 'b') comes after (1, 'a') and (2, 'b'): it has the key of one and the value of the other.
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        bi_t([(1, 'a'), (2, 'b'), (1, 'b')])
    assert excinfo.value.args == (1, 'b')


@pytest.mark.parametrize('bi_t', all_types)
def test_init_with_duplicate_key_only_or_repeated_item_raises_nothing(bi_t: BT) -> None:
    assert dict(bi_t([(1, 'a'), (1, 'b')])) == {1: 'b'}
    assert dict(bi_t([(1, 'a'), (1, 'a')])) == {1: 'a'}
    assert dict(bi_t([])) == {}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_update_raises_and_leaves_bidict_as_it_was(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi.update([(3, 'c'), (4, 'a')])
    assert is_exactly(excinfo.value, ValueDuplicationError)
    assert excinfo.value.args == ('a',)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    assert list(bi.inverse.items()) == [('a', 1), ('b', 2)]
    with pytest.raises(KeyAndValueDuplicationError) as both_info:
        bi.update({3: 'c', 1: 'b'})
    assert both_info.value.args == (1, 'b')
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    with pytest.raises(ValueDuplicationError) as ior_info:
        bi |= {5: 'b'}
    assert ior_info.value.args == ('b',)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]


@pytest.mark.parametrize('bi_t', mutable_types)
def test_putall_raises_by_on_dup_and_leaves_bidict_as_it_was(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    with pytest.raises(KeyDuplicationError) as key_info:
        bi.putall([(3, 'c'), (1, 'd')])
    assert is_exactly(key_info.value, KeyDuplicationError)
    assert key_info.value.args == (1,)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    with pytest.raises(ValueDuplicationError) as val_info:
        bi.putall([(3, 'c'), (4, 'b')], OnDup(key=DROP_OLD, val=RAISE))
    assert val_info.value.args == ('b',)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    with pytest.raises(KeyAndValueDuplicationError) as both_info:
        bi.putall([(3, 'c'), (2, 'a')])
    assert both_info.value.args == (2, 'a')
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    # The items of one call are checked against each other as well.
    with pytest.raises(ValueDuplicationError) as within_info:
        bi.putall([(3, 'c'), (4, 'c')])
    assert within_info.value.args == ('c',)
    assert list(bi.items()) == [(1, 'a'), (2, 'b')]
    bi.putall([(3, 'c'), (1, 'b')], ON_DUP_DROP_OLD)
    assert dict(bi) == {1: 'b', 3: 'c'}


@pytest.mark.parametrize('bi_t', all_types)
def test_union_operators_raise_value_duplication_error(bi_t: BT) -> None:
    bi = bi_t({1: 'a'})
    with pytest.raises(ValueDuplicationError) as excinfo:
        operator.or_(bi, {2: 'a'})
    assert excinfo.value.args == ('a',)
    with pytest.raises(ValueDuplicationError) as rexcinfo:
        operator.or_({2: 'a'}, bi)
    assert rexcinfo.value.args == ('a',)
    assert dict(bi) == {1: 'a'}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_inverse_reports_duplication_from_its_own_side(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    inv = bi.inverse
    # In the inverse, 'c' is a new key and 1 the value of an existing item.
    with pytest.raises(ValueDuplicationError) as val_info:
        inv['c'] = 1
    assert is_exactly(val_info.value, ValueDuplicationError)
    assert val_info.value.args == (1,)
    with pytest.raises(KeyDuplicationError) as key_info:
        inv.put('a', 3)
    assert is_exactly(key_info.value, KeyDuplicationError)
    assert key_info.value.args == ('a',)
    with pytest.raises(KeyAndValueDuplicationError) as both_info:
        inv['a'] = 2
    assert both_info.value.args == ('a', 2)
    assert dict(bi) == {1: 'a', 2: 'b'}
    assert dict(inv) == {'a': 1, 'b': 2}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_same_write_raises_again_until_the_duplicate_is_removed(bi_t: MBT) -> None:
    bi = bi_t({1: 'a'})
    for _ in range(2):
        with pytest.raises(ValueDuplicationError) as excinfo:
            bi[2] = 'a'
        assert excinfo.value.args == ('a',)
        assert dict(bi) == {1: 'a'}
    del bi[1]
    bi[2] = 'a'
    assert dict(bi) == {2: 'a'}
    # Now the first key is free and the write that was the duplicate's is the one refused.
    with pytest.raises(ValueDuplicationError) as excinfo:
        bi[1] = 'a'
    assert excinfo.value.args == ('a',)
    bi.forceput(1, 'a')
    assert dict(bi) == {1: 'a'}
    bi.clear()
    bi.put(1, 'a')
    bi.put(2, 'b')
    assert dict(bi) == {1: 'a', 2: 'b'}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_force_writes_never_raise(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b', 3: 'c'})
    bi.forceput(1, 'b')
    assert dict(bi) == {1: 'b', 3: 'c'}
    bi.forceupdate([(4, 'c'), (1, 'd')])
    assert dict(bi) == {1: 'd', 4: 'c'}


@pytest.mark.parametrize('bi_t', mutable_types)
def test_duplication_errors_are_caught_by_their_bases(bi_t: MBT) -> None:
    bi = bi_t({1: 'a', 2: 'b'})
    for handler in (DuplicationError, BidictException, Exception):
        with pytest.raises(handler) as excinfo:
            bi[3] = 'a'
        assert is_exactly(excinfo.value, ValueDuplicationError)
    for handler in (KeyDuplicationError, ValueDuplicationError, DuplicationError, BidictException):
        with pytest.raises(handler) as excinfo:
            bi[1] = 'b'
        assert isinstance(excinfo.value, KeyAndValueDuplicationError)
    # A duplication error is no KeyError or ValueError: a handler for one of those lets it pass.
    with pytest.raises(KeyDuplicationError) as key_info:
        bi.put(1, 'z')
    assert not isinstance(key_info.value, (KeyError, ValueError))
    assert key_info.value.args == (1,)


@pytest.mark.parametrize('bi_t', mutable_types)
def test_error_holds_the_key_and_value_that_were_passed(bi_t: MBT) -> None:
    # 1.0 == 1 and hashes alike, so it duplicates the key 1; the error holds what the caller passed.
    bi = bi_t({1: 'a', 2: ('t', 0)})
    with pytest.raises(KeyDuplicationError) as key_info:
        bi.put(1.0, 'c')
    assert key_info.value.args == (1.0,)
    assert isinstance(key_info.value.args[0], float)
    with pytest.raises(ValueDuplicationError) as val_info:
        bi.put(3, ('t', 0))
    assert val_info.value.args == (('t', 0),)
    assert str(val_info.value) == "('t', 0)"
    with pytest.raises(KeyAndValueDuplicationError) as none_info:
        bi_t({None: 1, 2: None}).put(None, None)
    assert none_info.value.args == (None, None)
    assert str(none_info.value) == '(None, None)'
