"""Equality, copying, pickling, merging with | and subclassing of the read-only bidict behaviour."""

from __future__ import annotations

import copy
import operator
import pickle
import typing as t
from collections import OrderedDict

import pytest

from bidict import BidictBase
from bidict import GeneratedBidictInverse
from bidict import KeyAndValueDuplicationError
from bidict import OrderedBidict
from bidict import ValueDuplicationError
from bidict import bidict
from bidict import frozenbidict


ALL_TYPES: list[t.Any] = [BidictBase, bidict, frozenbidict, OrderedBidict]


class PicklableSub(bidict[t.Any, t.Any]):
    """A subclass at module level, so that pickle can find it by name."""


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_eq_compares_items_whatever_the_order_or_mapping_type(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    assert b == {1: 'one', 2: 'two'}
    assert b == {2: 'two', 1: 'one'}
    assert {2: 'two', 1: 'one'} == b
    assert b == OrderedDict([(2, 'two'), (1, 'one')])
    for other_t in ALL_TYPES:
        assert b == other_t({2: 'two', 1: 'one'})
        assert b != other_t({1: 'one'})
        assert b != other_t({1: 'one', 2: 'TWO'})
    assert b != {1: 'one'}
    assert b != {1: 'one', 2: 'two', 3: 'three'}
    assert b != {1: 'one', 3: 'two'}
    assert b != b.inverse
    assert b.inverse == {'one': 1, 'two': 2}
    assert bi_t() == {}
    assert bi_t() != b


@pytest.mark.parametrize('bi_t', ALL_TYPES)
@pytest.mark.parametrize('non_mapping', [None, 1, 'x', [(1, 'one')], ((1, 'one'),), {(1, 'one')}])
def test_eq_with_non_mapping(bi_t: t.Any, non_mapping: t.Any) -> None:
    b = bi_t({1: 'one'})
    assert b != non_mapping
    assert not b == non_mapping
    result: t.Any = b.__eq__(non_mapping)
    assert result == NotImplemented
    assert not b.equals_order_sensitive(non_mapping)


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_equals_order_sensitive(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    assert b.equals_order_sensitive({1: 'one', 2: 'two'}) is True
    assert b.equals_order_sensitive({2: 'two', 1: 'one'}) is False
    assert b.equals_order_sensitive({1: 'one'}) is False
    assert b.equals_order_sensitive({1: 'one', 2: 'two', 3: 'three'}) is False
    assert b.equals_order_sensitive({1: 'one', 2: 'TWO'}) is False
    assert b.equals_order_sensitive({}) is False
    for other_t in ALL_TYPES:
        assert b.equals_order_sensitive(other_t({1: 'one', 2: 'two'})) is True
        assert b.equals_order_sensitive(other_t({2: 'two', 1: 'one'})) is False
    assert b.equals_order_sensitive(b) is True
    assert b.equals_order_sensitive(b.inverse) is False
    assert b.inverse.equals_order_sensitive({'one': 1, 'two': 2}) is True
    assert bi_t().equals_order_sensitive({}) is True
    assert bi_t().equals_order_sensitive(b) is False


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_copy_is_equal_and_of_the_same_class(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    for dup in (b.copy(), copy.copy(b), b.__copy__(), copy.deepcopy(b)):
        assert dup == b
        assert dup.equals_order_sensitive(b)
        assert isinstance(dup, bi_t)
        assert repr(dup) == repr(b)
        assert dict(dup.inverse) == {'one': 1, 'two': 2}
    assert repr(bi_t().copy()) == f'{bi_t.__name__}()'
    assert repr(b.inverse.copy()) == bi_t.__name__ + "({'one': 1, 'two': 2})"


@pytest.mark.parametrize('bi_t', [bidict, OrderedBidict])
def test_copy_is_independent_of_the_original(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    dup = b.copy()
    dup[3] = 'three'
    del dup[1]
    assert dict(b) == {1: 'one', 2: 'two'}
    assert dict(b.inverse) == {'one': 1, 'two': 2}
    assert dict(dup) == {2: 'two', 3: 'three'}
    assert dict(dup.inverse) == {'two': 2, 'three': 3}
    b[4] = 'four'
    assert 4 not in dup
    assert 'four' not in dup.inverse
    # A copy of the copy is independent of both.
    again = dup.copy()
    again.clear()
    assert len(dup) == 2
    assert len(again) == 0


def test_copy_keeps_the_order_of_keys_after_an_overwritten_key() -> None:
    b: t.Any = bidict([(1, 'a'), (2, 'b'), (1, 'c')])
    dup = b.copy()
    assert list(dup.items()) == [(1, 'c'), (2, 'b')]
    assert dup.equals_order_sensitive(b)
    assert dict(dup.inverse) == {'c': 1, 'b': 2}


@pytest.mark.parametrize('bi_t', [*ALL_TYPES, PicklableSub])
def test_pickle_round_trip(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    for protocol in range(2, pickle.HIGHEST_PROTOCOL + 1):
        for original in (b, b.inverse, bi_t()):
            loaded = pickle.loads(pickle.dumps(original, protocol))
            assert loaded == original
            assert loaded.equals_order_sensitive(original)
            assert isinstance(loaded, bi_t)
            assert repr(loaded) == repr(original)
            assert loaded.inverse == original.inverse


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_reduce_gives_a_callable_and_arguments_that_rebuild_the_bidict(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    reduced = b.__reduce__()
    assert isinstance(reduced, tuple)
    assert len(reduced) == 2
    assert callable(reduced[0])
    assert reduced[1] == ({1: 'one', 2: 'two'},)
    rebuilt = reduced[0](*reduced[1])
    assert isinstance(rebuilt, bi_t)
    assert repr(rebuilt) == repr(b)
    assert dict(rebuilt.inverse) == {'one': 1, 'two': 2}
    assert bi_t().__reduce__()[1] == ({},)


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_or_merges_into_a_new_bidict_of_the_left_type(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    merged = b | {3: 'three'}
    assert isinstance(merged, bi_t)
    assert repr(merged) == bi_t.__name__ + "({1: 'one', 2: 'two', 3: 'three'})"
    assert dict(merged.inverse) == {'one': 1, 'two': 2, 'three': 3}
    assert repr(b) == bi_t.__name__ + "({1: 'one', 2: 'two'})"
    assert dict(b.inverse) == {'one': 1, 'two': 2}
    assert repr(b | {}) == repr(b)
    assert repr(bi_t() | {}) == f'{bi_t.__name__}()'
    assert repr(b | OrderedBidict({3: 'three'})) == bi_t.__name__ + "({1: 'one', 2: 'two', 3: 'three'})"
    # A key of the right operand that the left one has takes the right one's value.
    overwritten = b | {1: 'uno'}
    assert list(overwritten.items()) == [(1, 'uno'), (2, 'two')]
    assert 'one' not in overwritten.inverse
    assert overwritten.inverse['uno'] == 1
    assert b[1] == 'one'


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_ror_merges_a_mapping_on_the_left_into_a_new_bidict(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    left = {3: 'three'}
    merged = left | b
    assert isinstance(merged, bi_t)
    assert repr(merged) == bi_t.__name__ + "({3: 'three', 1: 'one', 2: 'two'})"
    assert dict(merged.inverse) == {'three': 3, 'one': 1, 'two': 2}
    assert left == {3: 'three'}
    assert repr(b) == bi_t.__name__ + "({1: 'one', 2: 'two'})"
    # A key that both have takes the value of the bidict on the right.
    kept = {1: 'uno'} | b
    assert isinstance(kept, bi_t)
    assert list(kept.items()) == [(1, 'one'), (2, 'two')]
    assert 'uno' not in kept.inverse
    assert repr({} | bi_t()) == f'{bi_t.__name__}()'
    assert repr(b.__ror__({3: 'three'})) == repr(merged)


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_or_with_a_duplicate_value_raises_and_leaves_operands_unchanged(bi_t: t.Any) -> None:
    b = bi_t({1: 'one', 2: 'two'})
    right = {3: 'one'}
    with pytest.raises(ValueDuplicationError) as excinfo:
        operator.or_(b, right)
    assert excinfo.value.args == ('one',)
    with pytest.raises(ValueDuplicationError) as excinfo:
        operator.or_(right, b)
    assert excinfo.value.args == ('one',)
    with pytest.raises(KeyAndValueDuplicationError) as excinfo:
        operator.or_(b, {1: 'two'})
    assert excinfo.value.args == (1, 'two')
    assert list(b.items()) == [(1, 'one'), (2, 'two')]
    assert list(b.inverse.items()) == [('one', 1), ('two', 2)]
    assert right == {3: 'one'}


@pytest.mark.parametrize('bi_t', ALL_TYPES)
@pytest.mark.parametrize('non_mapping', [None, 1, [(3, 'three')], {(3, 'three')}])
def test_or_with_non_mapping_raises_type_error(bi_t: t.Any, non_mapping: t.Any) -> None:
    b = bi_t({1: 'one'})
    with pytest.raises(TypeError):
        operator.or_(b, non_mapping)
    with pytest.raises(TypeError):
        operator.or_(non_mapping, b)
    forward: t.Any = b.__or__(non_mapping)
    backward: t.Any = b.__ror__(non_mapping)
    assert forward == NotImplemented
    assert backward == NotImplemented
    assert dict(b) == {1: 'one'}


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_subclass_is_its_own_inverse_class(bi_t: t.Any) -> None:
    class Sub(bi_t):
        pass

    b: t.Any = Sub({1: 'one'})
    assert isinstance(b, bi_t)
    assert isinstance(b.inverse, Sub)
    assert not isinstance(b.inverse, GeneratedBidictInverse)
    assert b.inverse.__class__.__name__ == 'Sub'
    assert dict(b.inverse) == {'one': 1}
    assert isinstance(b.inverse.inverse, Sub)
    assert isinstance(b.copy(), Sub)
    assert isinstance(b | {2: 'two'}, Sub)
    assert isinstance({2: 'two'} | b, Sub)
    assert repr(b | {2: 'two'}) == "Sub({1: 'one', 2: 'two'})"


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_class_keywords_pass_through_to_a_later_base(bi_t: t.Any) -> None:
    class Labeled:
        label: t.ClassVar[str]

        def __init_subclass__(cls, label: str = '', **kw: t.Any) -> None:
            super().__init_subclass__(**kw)
            cls.label = label

    class Sub(bi_t, Labeled, label='sub'):
        pass

    assert Sub.label == 'sub'
    b: t.Any = Sub({1: -1})
    assert b.inverse[-1] == 1
    assert isinstance(b.inverse, Sub)
    assert b.inverse.__class__.label == 'sub'


@pytest.mark.parametrize('bi_t', ALL_TYPES)
def test_unknown_class_keyword_is_rejected(bi_t: t.Any) -> None:
    with pytest.raises(TypeError):
        type('Sub', (bi_t,), {}, unknown=1)
