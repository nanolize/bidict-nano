"""Inputs to OrderedBidict's popitem(), move_to_end() and clear(); what each shows is recorded on the original."""

from __future__ import annotations

import typing as t

from bidict import OrderedBidict


def make() -> OrderedBidict[t.Any, t.Any]:
    return OrderedBidict([('a', 1), ('b', 2), ('c', 3), ('d', 4)])


def scenario_popitem_empty() -> t.Any:
    return OrderedBidict().popitem()


def scenario_popitem_empty_last_false() -> t.Any:
    return OrderedBidict().popitem(last=False)


def scenario_popitem_empty_inverse() -> t.Any:
    return OrderedBidict().inverse.popitem()


def scenario_popitem_until_empty_alternating_ends() -> t.Any:
    ob = make()
    popped = [ob.popitem(last=bool(i % 2)) for i in range(4)]
    return popped, repr(ob), repr(ob.inverse)


def scenario_popitem_inverse_both_ends() -> t.Any:
    ob = make()
    return ob.inverse.popitem(), ob.inverse.popitem(last=False), repr(ob), repr(ob.inverse)


def scenario_popitem_after_key_replaced_in_place() -> t.Any:
    ob = make()
    ob.forceput('z', 1)  # replaces the key of the first item, which keeps its place
    return ob.popitem(last=False), ob.popitem(), repr(ob)


def scenario_popitem_then_repr_and_copy() -> t.Any:
    ob = make()
    item = ob.popitem()
    return item, repr(ob), repr(ob.copy()), list(reversed(ob.items()))


def scenario_move_absent_str_key_to_the_end() -> t.Any:
    make().move_to_end('missing')


def scenario_move_absent_int_key_to_the_beginning() -> t.Any:
    make().move_to_end(5, last=False)


def scenario_move_to_end_on_empty() -> t.Any:
    OrderedBidict().move_to_end('a')


def scenario_move_to_end_value_given_as_key() -> t.Any:
    make().move_to_end(1)


def scenario_move_to_end_each_key_in_turn() -> t.Any:
    ob = make()
    shown = []
    for key in 'abcd':
        ob.move_to_end(key)
        shown.append(list(ob))
    return shown, repr(ob)


def scenario_move_to_end_each_key_to_the_beginning() -> t.Any:
    ob = make()
    shown = []
    for key in 'abcd':
        ob.move_to_end(key, last=False)
        shown.append(list(ob.items()))
    return shown, repr(ob.inverse)


def scenario_move_to_end_returns_none() -> t.Any:
    ob = make()
    return ob.move_to_end('b'), ob.move_to_end('b', last=False), repr(ob)


def scenario_move_to_end_inverse_by_value() -> t.Any:
    ob = make()
    ob.inverse.move_to_end(2)
    ob.inverse.move_to_end(4, last=False)
    return repr(ob), repr(ob.inverse), list(reversed(ob.inverse))


def scenario_move_to_end_then_delete_and_insert() -> t.Any:
    ob = make()
    ob.move_to_end('a')
    del ob['b']
    ob['e'] = 5
    ob.move_to_end('e', last=False)
    return list(ob.items()), list(ob.inverse.items())


def scenario_move_to_end_while_iterating() -> t.Any:
    ob = make()
    seen = []
    for key in ob:
        seen.append(key)
        ob.move_to_end(key)
    return seen


def scenario_move_last_item_to_end_while_iterating() -> t.Any:
    ob = make()
    seen = []
    for key in ob:
        seen.append(key)
        ob.move_to_end('d')
    return seen, list(ob)


def scenario_clear_returns_none_and_empties() -> t.Any:
    ob = make()
    return ob.clear(), repr(ob), repr(ob.inverse), len(ob), list(ob.keys()), list(ob.values())


def scenario_clear_twice_then_insert() -> t.Any:
    ob = make()
    ob.clear()
    ob.clear()
    ob['d'] = 4
    ob['a'] = 1
    return repr(ob), repr(ob.inverse)


def scenario_clear_inverse() -> t.Any:
    ob = make()
    ob.inverse.clear()
    return repr(ob), repr(ob.inverse), bool(ob)


def scenario_clear_while_iterating() -> t.Any:
    ob = make()
    for _ in ob:
        ob.clear()
    return repr(ob)


def scenario_clear_leaves_a_copy_untouched() -> t.Any:
    ob = make()
    copied = ob.copy()
    ob.clear()
    return repr(ob), repr(copied), ob == copied


def scenario_popitem_while_iterating_reversed() -> t.Any:
    ob = make()
    for _ in reversed(ob):
        ob.popitem(last=False)
    return repr(ob)
