"""Inputs that end in a duplication error, and the state a bidict is in after one."""

from __future__ import annotations

import operator
import typing as t

from bidict import DROP_NEW
from bidict import DROP_OLD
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


def describe(exc: BaseException) -> list[t.Any]:
    """What a user sees of a caught error: its class, the classes it derives from, and its text."""
    names = [c.__name__ for c in type(exc).__mro__]
    return [names, type(exc).__module__, list(exc.args), str(exc), repr(exc)]


def scenario_setitem_new_key_existing_value() -> None:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi[2] = 'a'


def scenario_setitem_key_of_one_item_value_of_another() -> None:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi[1] = 'b'


def scenario_put_existing_key_new_value() -> None:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi.put(1, 'b')


def scenario_put_new_key_existing_value() -> None:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi.put(2, 'a')


def scenario_put_key_of_one_item_value_of_another() -> None:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(2, 'a')


def scenario_put_key_and_value_dup_with_val_drop_new_key_raise() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'b', OnDup(key=RAISE, val=DROP_NEW))
    return list(bi.items())


def scenario_put_key_and_value_dup_with_val_drop_old_key_raise() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'b', OnDup(key=RAISE, val=DROP_OLD))
    return list(bi.items())


def scenario_put_key_dup_with_key_raise_val_drop_old() -> None:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'c', OnDup(key=RAISE, val=DROP_OLD))


def scenario_put_value_dup_with_key_raise_val_drop_old() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.put(3, 'a', OnDup(key=RAISE, val=DROP_OLD))
    return sorted(bi.items())


def scenario_put_tuple_value_dup() -> None:
    bi: bidict[int, tuple[str, int]] = bidict({1: ('t', 0)})
    bi.put(2, ('t', 0))


def scenario_put_float_key_equal_to_int_key() -> None:
    bi: bidict[float, str] = bidict({1: 'a'})
    bi.put(1.0, 'b')


def scenario_put_none_key_and_none_value_dup() -> None:
    bi: bidict[t.Any, t.Any] = bidict({None: 1, 2: None})
    bi.put(None, None)


def scenario_put_empty_string_value_dup() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: ''})
    try:
        bi.put(2, '')
    except DuplicationError as exc:
        return describe(exc)
    return list(bi.items())


def scenario_init_bidict_two_keys_one_value() -> None:
    bidict([(1, 'a'), (2, 'a')])


def scenario_init_frozenbidict_two_keys_one_value() -> None:
    frozenbidict({1: 'a', 2: 'b', 3: 'a'})


def scenario_init_ordered_bidict_key_and_value_dup() -> None:
    OrderedBidict([(1, 'a'), (2, 'b'), (1, 'b')])


def scenario_init_keyword_value_dup() -> None:
    bidict({'x': 1}, y=1)


def scenario_init_one_key_two_values() -> list[t.Any]:
    return list(bidict([(1, 'a'), (1, 'b')]).items())


def scenario_update_second_item_dup_then_state() -> list[t.Any]:
    bi: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b'})
    try:
        bi.update([(3, 'c'), (4, 'a')])
    except DuplicationError as exc:
        return [describe(exc), list(bi.items()), list(bi.inverse.items())]
    return list(bi.items())


def scenario_putall_items_dup_among_themselves_then_state() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a'})
    try:
        bi.putall([(2, 'b'), (3, 'b')])
    except DuplicationError as exc:
        return [describe(exc), list(bi.items())]
    return list(bi.items())


def scenario_putall_key_dup_default_on_dup() -> None:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi.putall([(2, 'b'), (1, 'c')])


def scenario_putall_key_dup_on_dup_key_drop_new() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi.putall([(2, 'b'), (1, 'c')], OnDup(key=DROP_NEW, val=RAISE))
    return list(bi.items())


def scenario_ior_value_dup() -> None:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi |= {2: 'a'}


def scenario_or_value_dup_on_frozenbidict() -> None:
    operator.or_(frozenbidict({1: 'a'}), {2: 'a'})


def scenario_ror_value_dup() -> None:
    operator.or_({2: 'a'}, bidict({1: 'a'}))


def scenario_inverse_setitem_new_key_existing_value() -> None:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.inverse['c'] = 1


def scenario_inverse_put_existing_key() -> None:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    bi.inverse.put('a', 3)


def scenario_same_dup_write_twice_then_delete_then_write() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a'})
    seen: list[t.Any] = []
    for _ in range(2):
        try:
            bi[2] = 'a'
        except ValueDuplicationError as exc:
            seen.append(describe(exc))
    del bi[1]
    bi[2] = 'a'
    seen.append(list(bi.items()))
    return seen


def scenario_put_value_of_cleared_item_with_on_dup_raise() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a'})
    bi.clear()
    bi.put(2, 'a', ON_DUP_RAISE)
    return list(bi.items())


def scenario_forceput_key_of_one_item_value_of_another() -> list[t.Any]:
    bi: OrderedBidict[int, str] = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    bi.forceput(1, 'b')
    return list(bi.items())


def scenario_describe_key_and_value_error_from_setitem() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a', 2: 'b'})
    try:
        bi[1] = 'b'
    except BidictException as exc:
        return describe(exc)
    return list(bi.items())


def scenario_describe_key_error_from_put() -> list[t.Any]:
    bi: bidict[int, str] = bidict({1: 'a'})
    try:
        bi.put(1, 'b')
    except BidictException as exc:
        return describe(exc)
    return list(bi.items())


def scenario_construct_each_class_without_arguments() -> list[t.Any]:
    classes = (
        BidictException,
        DuplicationError,
        KeyDuplicationError,
        ValueDuplicationError,
        KeyAndValueDuplicationError,
    )
    return [describe(c()) for c in classes]


def scenario_construct_each_class_with_three_arguments() -> list[t.Any]:
    classes = (
        BidictException,
        DuplicationError,
        KeyDuplicationError,
        ValueDuplicationError,
        KeyAndValueDuplicationError,
    )
    return [describe(c('k', None, 3)) for c in classes]


def scenario_raise_base_duplication_error_with_message() -> None:
    raise DuplicationError('not unique')


def scenario_raise_bidict_exception_without_arguments() -> None:
    raise BidictException
