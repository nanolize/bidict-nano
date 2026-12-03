"""Inputs to the mutating operations of MutableBidict; each function gives one."""

from __future__ import annotations

import typing as t

from bidict import DROP_NEW
from bidict import ON_DUP_DROP_OLD
from bidict import OnDup
from bidict import OrderedBidict
from bidict import bidict


def show(bi: t.Any) -> list[t.Any]:
    return [repr(bi), sorted(repr(item) for item in bi.inverse.items())]


def kind(call: t.Any, *args: t.Any) -> str:
    """The name of the class of the error that the call ends with."""
    try:
        call(*args)
    except (TypeError, ValueError, KeyError) as exc:
        return exc.__class__.__name__
    return 'no error'


def scenario_setitem_duplicate_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi[3] = 'a'
    return show(bi)


def scenario_setitem_key_and_value_duplicate_different_items() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi[1] = 'b'
    return show(bi)


def scenario_setitem_existing_key_new_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi[1] = 'c'
    return show(bi)


def scenario_setitem_equal_key_of_other_type() -> t.Any:
    bi: t.Any = bidict({1: 1.5})
    bi[1.0] = 1.5
    bi[True] = 2.5
    return show(bi)


def scenario_put_duplicate_key() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'c')
    return show(bi)


def scenario_put_duplicate_value() -> t.Any:
    bi: t.Any = OrderedBidict({1: 'a', 2: 'b'})
    bi.put(3, 'a')
    return show(bi)


def scenario_put_duplicate_key_and_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi.put(1, 'b')
    return show(bi)


def scenario_put_drop_new_on_duplicate_key_then_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    first = bi.put(1, 'z', OnDup(DROP_NEW, DROP_NEW))
    second = bi.put(3, 'b', OnDup(DROP_NEW, DROP_NEW))
    return [first, second, *show(bi)]


def scenario_put_drop_old_on_duplicate_key_and_value() -> t.Any:
    bi: t.Any = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    bi.put(3, 'a', ON_DUP_DROP_OLD)
    return show(bi)


def scenario_put_unhashable_key() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.put, [], 'b'), *show(bi)]


def scenario_forceput_key_and_value_of_different_items() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b', 3: 'c'})
    result = bi.forceput(3, 'a')
    return [result, *show(bi)]


def scenario_forceput_into_empty() -> t.Any:
    bi: t.Any = bidict()
    bi.forceput('k', 'v')
    bi.forceput('k', 'v')
    return show(bi)


def scenario_putall_second_item_duplicates_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi.putall([(3, 'c'), (4, 'a')])
    return show(bi)


def scenario_putall_items_duplicate_each_other() -> t.Any:
    bi: t.Any = bidict()
    bi.putall([(1, 'a'), (2, 'a')])
    return show(bi)


def scenario_putall_drop_old_items_duplicate_each_other() -> t.Any:
    bi: t.Any = OrderedBidict({0: 'z'})
    result = bi.putall([(1, 'a'), (2, 'a'), (2, 'b'), (0, 'b')], ON_DUP_DROP_OLD)
    return [result, *show(bi)]


def scenario_putall_empty_mapping() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    result = bi.putall({})
    return [result, *show(bi)]


def scenario_putall_not_iterable() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.putall, 5), *show(bi)]


def scenario_putall_item_of_three() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.putall, [(2, 'b'), (3, 'c', 'd')]), *show(bi)]


def scenario_update_mapping_and_keywords() -> t.Any:
    bi: t.Any = OrderedBidict({'x': 1})
    result = bi.update({'y': 2}, z=3, x=9)
    return [result, *show(bi)]


def scenario_update_keyword_duplicates_value() -> t.Any:
    bi: t.Any = bidict({'x': 1})
    bi.update({'y': 2}, z=1)
    return show(bi)


def scenario_update_two_positional_arguments() -> t.Any:
    bi: t.Any = bidict()
    return [kind(bi.update, {1: 'a'}, {2: 'b'}), *show(bi)]


def scenario_update_key_and_value_duplicate_different_items() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi.update([(1, 'b')])
    return show(bi)


def scenario_forceupdate_last_item_takes_value_of_first() -> t.Any:
    bi: t.Any = OrderedBidict()
    result = bi.forceupdate([(1, 'a'), (2, 'b'), (3, 'a')])
    return [result, *show(bi)]


def scenario_forceupdate_keyword_takes_existing_value() -> t.Any:
    bi: t.Any = bidict(x=1, y=2)
    bi.forceupdate(z=1)
    return show(bi)


def scenario_pop_absent_key() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return bi.pop('missing')


def scenario_pop_absent_key_with_default() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [bi.pop('missing', 'fallback'), bi.pop('missing', None), *show(bi)]


def scenario_pop_same_key_twice() -> t.Any:
    bi: t.Any = OrderedBidict({1: 'a', 2: 'b'})
    first = bi.pop(1)
    try:
        bi.pop(1)
    except KeyError as exc:
        return [first, repr(exc), *show(bi)]
    return [first, *show(bi)]


def scenario_pop_without_key() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.pop), *show(bi)]


def scenario_pop_unhashable_key() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.pop, []), *show(bi)]


def scenario_popitem_from_empty_bidict() -> t.Any:
    bi: t.Any = bidict()
    return [kind(bi.popitem), *show(bi)]


def scenario_popitem_three_times() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b', 3: 'c'})
    popped = sorted([bi.popitem(), bi.popitem(), bi.popitem()])
    return [popped, *show(bi)]


def scenario_delitem_missing_key() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    del bi[2]
    return show(bi)


def scenario_delitem_through_inverse() -> t.Any:
    bi: t.Any = OrderedBidict({1: 'a', 2: 'b', 3: 'c'})
    del bi.inverse['b']
    return show(bi)


def scenario_clear_then_reuse_values() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    first = bi.clear()
    second = bi.clear()
    bi[3] = 'a'
    return [first, second, *show(bi)]


def scenario_ior_with_mapping() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    alias = bi
    bi |= {3: 'c', 1: 'z'}
    return [*show(bi), *show(alias)]


def scenario_ior_duplicate_value() -> t.Any:
    bi: t.Any = bidict({1: 'a', 2: 'b'})
    bi |= {3: 'a'}
    return show(bi)


def scenario_ior_with_number() -> t.Any:
    bi: t.Any = bidict({1: 'a'})
    return [kind(bi.__ior__, 5), *show(bi)]


def scenario_ior_own_inverse() -> t.Any:
    bi: t.Any = OrderedBidict({1: 2, 3: 4})
    bi |= bi.inverse
    return show(bi)
