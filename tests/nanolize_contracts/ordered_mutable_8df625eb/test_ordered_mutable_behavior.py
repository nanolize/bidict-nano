"""OrderedBidict: popitem(last=...), move_to_end(key, last=...) and clear(), seen through its public interface."""

from __future__ import annotations

import typing as t

import pytest

from bidict import MutableBidict
from bidict import OrderedBidict
from bidict import OrderedBidictBase


def make() -> OrderedBidict[t.Any, t.Any]:
    return OrderedBidict([(1, 'one'), (2, 'two'), (3, 'three')])


def test_orderedbidict_is_an_ordered_and_a_mutable_bidict() -> None:
    ob = make()
    assert issubclass(OrderedBidict, OrderedBidictBase)
    assert issubclass(OrderedBidict, MutableBidict)
    assert isinstance(ob.inverse, OrderedBidict)
    ob.clear()
    assert isinstance(ob, OrderedBidictBase)
    assert isinstance(ob, MutableBidict)


def test_popitem_removes_the_last_item_by_default() -> None:
    ob = make()
    assert ob.popitem() == (3, 'three')
    assert list(ob.items()) == [(1, 'one'), (2, 'two')]
    assert list(ob.inverse.items()) == [('one', 1), ('two', 2)]
    assert 3 not in ob
    assert 'three' not in ob.inverse
    assert len(ob) == len(ob.inverse) == 2


def test_popitem_last_true_and_false_take_opposite_ends() -> None:
    ob = make()
    assert ob.popitem(last=True) == (3, 'three')
    assert ob.popitem(last=False) == (1, 'one')
    assert list(ob.items()) == [(2, 'two')]
    assert list(ob.inverse.items()) == [('two', 2)]
    # With one item left, both ends are that item.
    assert ob.popitem(last=False) == (2, 'two')
    assert list(ob.items()) == []
    assert list(ob.inverse.items()) == []
    assert len(ob) == 0


def test_popitem_takes_last_positionally() -> None:
    ob = make()
    assert ob.popitem(False) == (1, 'one')
    assert ob.popitem(True) == (3, 'three')
    assert list(ob) == [2]


def test_popitem_returns_a_key_value_pair() -> None:
    ob = make()
    item = ob.popitem()
    assert isinstance(item, tuple)
    assert len(item) == 2
    assert item == (3, 'three')


@pytest.mark.parametrize('last', [True, False])
def test_popitem_of_an_empty_bidict_raises_keyerror(last: bool) -> None:
    ob: OrderedBidict[t.Any, t.Any] = OrderedBidict()
    with pytest.raises(KeyError):
        ob.popitem(last=last)
    assert len(ob) == 0
    # Emptied by popitem(), it raises as one that was never filled does, and can be filled again.
    ob[1] = 'one'
    assert ob.popitem(last=last) == (1, 'one')
    with pytest.raises(KeyError):
        ob.popitem(last=last)
    assert list(ob.items()) == []
    ob[2] = 'two'
    assert list(ob.items()) == [(2, 'two')]


def test_popitem_through_the_inverse_returns_value_then_key() -> None:
    ob = make()
    assert ob.inverse.popitem() == ('three', 3)
    assert ob.inverse.popitem(last=False) == ('one', 1)
    assert list(ob.items()) == [(2, 'two')]
    assert list(ob.inverse.items()) == [('two', 2)]


def test_popitem_follows_the_order_and_not_the_time_of_the_last_write() -> None:
    ob = make()
    ob[1] = 'uno'  # A new value for a contained key keeps the item's place.
    assert ob.popitem() == (3, 'three')
    assert ob.popitem() == (2, 'two')
    assert ob.popitem() == (1, 'uno')


def test_item_added_after_popitem_goes_to_the_end() -> None:
    ob = make()
    assert ob.popitem(last=False) == (1, 'one')
    ob[1] = 'one'
    assert list(ob.items()) == [(2, 'two'), (3, 'three'), (1, 'one')]
    assert ob.popitem() == (1, 'one')


def test_move_to_end_moves_to_the_end_by_default() -> None:
    ob = make()
    assert ob.move_to_end(1) is None
    assert list(ob.items()) == [(2, 'two'), (3, 'three'), (1, 'one')]
    assert list(ob.inverse.items()) == [('two', 2), ('three', 3), ('one', 1)]
    assert list(reversed(ob)) == [1, 3, 2]
    assert len(ob) == 3


def test_move_to_end_last_false_moves_to_the_beginning() -> None:
    ob = make()
    ob.move_to_end(3, last=False)
    assert list(ob.items()) == [(3, 'three'), (1, 'one'), (2, 'two')]
    assert list(ob.inverse.items()) == [('three', 3), ('one', 1), ('two', 2)]
    ob.move_to_end(2, False)
    assert list(ob) == [2, 3, 1]
    ob.move_to_end(2, True)
    assert list(ob) == [3, 1, 2]


def test_move_to_end_of_the_middle_item() -> None:
    ob = make()
    ob.move_to_end(2)
    assert list(ob) == [1, 3, 2]
    ob.move_to_end(3, last=False)
    assert list(ob) == [3, 1, 2]
    assert list(ob.values()) == ['three', 'one', 'two']


def test_move_to_end_of_an_item_already_there_changes_nothing() -> None:
    ob = make()
    ob.move_to_end(3)
    ob.move_to_end(1, last=False)
    assert list(ob.items()) == [(1, 'one'), (2, 'two'), (3, 'three')]
    single: OrderedBidict[t.Any, t.Any] = OrderedBidict({1: 'one'})
    single.move_to_end(1)
    single.move_to_end(1, last=False)
    assert list(single.items()) == [(1, 'one')]
    assert list(single.inverse.items()) == [('one', 1)]


def test_move_to_end_through_the_inverse_takes_a_value() -> None:
    ob = make()
    ob.inverse.move_to_end('one')
    assert list(ob.items()) == [(2, 'two'), (3, 'three'), (1, 'one')]
    ob.inverse.move_to_end('three', last=False)
    assert list(ob.items()) == [(3, 'three'), (2, 'two'), (1, 'one')]
    assert list(ob.inverse) == ['three', 'two', 'one']


def test_move_to_end_of_a_missing_key_raises_and_changes_nothing() -> None:
    ob = make()
    with pytest.raises(KeyError):
        ob.move_to_end(4)
    with pytest.raises(KeyError):
        ob.move_to_end('one')  # a value, not a key
    with pytest.raises(KeyError):
        ob.inverse.move_to_end(1, last=False)  # a key, not a value
    assert list(ob.items()) == [(1, 'one'), (2, 'two'), (3, 'three')]
    assert list(ob.inverse.items()) == [('one', 1), ('two', 2), ('three', 3)]


def test_move_to_end_by_an_equal_key_keeps_the_contained_key() -> None:
    ob = make()
    ob.move_to_end(1.0)
    assert list(ob.items()) == [(2, 'two'), (3, 'three'), (1, 'one')]
    assert repr(list(ob)) == '[2, 3, 1]'


def test_move_to_end_decides_what_popitem_removes_next() -> None:
    ob = make()
    ob.move_to_end(1)
    assert ob.popitem() == (1, 'one')
    ob.move_to_end(3, last=False)
    assert ob.popitem(last=False) == (3, 'three')
    assert list(ob.items()) == [(2, 'two')]
    with pytest.raises(KeyError):
        ob.move_to_end(1)  # removed by popitem()


def test_move_to_end_makes_order_sensitive_equality_differ() -> None:
    ob = make()
    other = make()
    ob.move_to_end(1)
    assert ob == other
    assert not ob.equals_order_sensitive(other)
    other.move_to_end(1)
    assert ob.equals_order_sensitive(other)


def test_move_to_end_during_iteration_raises_runtimeerror() -> None:
    ob = make()
    it = iter(ob)
    assert next(it) == 1
    ob.move_to_end(1)
    with pytest.raises(RuntimeError):
        next(it)
    assert list(ob) == [2, 3, 1]


def test_clear_removes_all_items_in_both_directions() -> None:
    ob = make()
    inv = ob.inverse
    assert ob.clear() is None
    assert len(ob) == 0
    assert len(inv) == 0
    assert list(ob.items()) == []
    assert list(inv.items()) == []
    assert list(reversed(ob)) == []
    assert 1 not in ob
    assert 'one' not in inv
    assert ob == {}
    assert not ob


def test_clear_through_the_inverse_empties_the_bidict() -> None:
    ob = make()
    ob.inverse.clear()
    assert list(ob.items()) == []
    assert list(ob.inverse.items()) == []


def test_clear_twice_and_fill_again() -> None:
    ob = make()
    ob.clear()
    ob.clear()
    assert list(ob.items()) == []
    with pytest.raises(KeyError):
        ob.popitem()
    with pytest.raises(KeyError):
        ob.move_to_end(1)
    # The order starts anew: nothing is left of the order before the clear().
    ob[3] = 'three'
    ob[1] = 'one'
    assert list(ob.items()) == [(3, 'three'), (1, 'one')]
    assert list(ob.inverse.items()) == [('three', 3), ('one', 1)]
    assert ob.popitem(last=False) == (3, 'three')


def test_clear_during_iteration_raises_runtimeerror() -> None:
    ob = make()
    it = iter(ob.items())
    assert next(it) == (1, 'one')
    ob.clear()
    with pytest.raises(RuntimeError):
        next(it)
    assert len(ob) == 0


def test_popitem_during_iteration_raises_runtimeerror() -> None:
    ob = make()
    it = iter(ob)
    assert next(it) == 1
    assert ob.popitem() == (3, 'three')
    with pytest.raises(RuntimeError):
        next(it)
    assert list(ob) == [1, 2]
