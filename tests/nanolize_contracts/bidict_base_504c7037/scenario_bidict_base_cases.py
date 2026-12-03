"""Inputs to the read-only bidict behaviour whose results are recorded on the original."""

from __future__ import annotations

import pickle
import typing as t

from bidict import DROP_NEW
from bidict import DROP_OLD
from bidict import RAISE
from bidict import BidictBase
from bidict import OnDup
from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict


def scenario_repr_of_empty_and_filled_base() -> t.Any:
    return [repr(BidictBase()), repr(BidictBase({1: 'one'})), repr(BidictBase(a=1).inverse)]


def scenario_keywords_after_positional_items() -> t.Any:
    b: t.Any = frozenbidict([('z', 26)], a=1, b=2)
    return [list(b.items()), list(b.inverse.items())]


def scenario_value_duplicated_in_items() -> t.Any:
    return BidictBase([(1, 'a'), (2, 'b'), (3, 'a')])


def scenario_value_duplicated_by_keyword() -> t.Any:
    return bidict({'a': 1}, b=1)


def scenario_key_and_value_duplicate_different_items() -> t.Any:
    return frozenbidict([(1, 'a'), (2, 'b'), (2, 'a')])


def scenario_key_overwritten_three_times() -> t.Any:
    b: t.Any = bidict([(1, 'a'), (2, 'b'), (1, 'c'), (3, 'd'), (1, 'e')])
    return [list(b.items()), list(b.values()), sorted(b.inverse.items()), len(b), len(b.inverse)]


def scenario_inverse_of_inverse_after_mutation() -> t.Any:
    b: t.Any = bidict({1: 'one'})
    inv = b.inverse
    inv['two'] = 2
    b.forceput(3, 'one')
    return [repr(b), repr(inv.inverse), sorted(inv.items()), repr(b.inv.inv)]


def scenario_values_view_set_operations() -> t.Any:
    values: t.Any = frozenbidict({1: 'a', 2: 'b', 3: 'c'}).values()
    other = {'b', 'c', 'x'}
    return {
        'and': sorted(values & other),
        'or': sorted(values | other),
        'sub': sorted(values - other),
        'rsub': sorted(other - values),
        'xor': sorted(values ^ other),
        'lt': values < other,
        'le': values <= {'a', 'b', 'c'},
        'ge': values >= {'a'},
        'eq': values == {'c', 'b', 'a'},
        'disjoint': values.isdisjoint({'x', 'y'}),
    }


def scenario_items_view_membership_probes() -> t.Any:
    items: t.Any = bidict({1: 'one', 'k': 'v'}).items()
    probes: list[t.Any] = [(1, 'one'), ('one', 1), ('k', 'v'), 'kv', [1, 'one'], 1, None, (), (1,), (1, 'one', 2)]
    return [probe in items for probe in probes]


def scenario_equality_with_other_mappings_and_non_mappings() -> t.Any:
    b: t.Any = BidictBase({1: 'one', 2: 'two'})
    others: list[t.Any] = [
        {2: 'two', 1: 'one'},
        OrderedBidict({2: 'two', 1: 'one'}),
        frozenbidict({1: 'one'}),
        [(1, 'one'), (2, 'two')],
        None,
        b.inverse,
    ]
    return [[b == other, b.equals_order_sensitive(other)] for other in others]


def scenario_or_with_key_overlap_on_both_sides() -> t.Any:
    b: t.Any = frozenbidict({1: 'one', 2: 'two'})
    return [repr(b | {2: 'dos', 3: 'three'}), repr({2: 'dos', 3: 'three'} | b), repr(b)]


def scenario_or_with_value_of_other_item() -> t.Any:
    b: t.Any = bidict({1: 'one', 2: 'two'})
    return b | {3: 'two'}


def scenario_ror_with_value_of_other_item() -> t.Any:
    b: t.Any = bidict({1: 'one', 2: 'two'})
    return {3: 'two'} | b


def scenario_copy_then_change_both() -> t.Any:
    b: t.Any = bidict({1: 'one', 2: 'two'})
    dup = b.copy()
    dup[1] = 'uno'
    b[3] = 'three'
    return [repr(b), repr(dup), repr(b.inverse), repr(dup.inverse)]


def scenario_reduce_arguments_and_pickle_of_inverse() -> t.Any:
    b: t.Any = bidict([(1, 'a'), (2, 'b'), (1, 'c')])
    loaded = pickle.loads(pickle.dumps(b.inverse))
    return [b.__reduce__()[1], b.inverse.__reduce__()[1], repr(loaded), repr(loaded.inverse)]


def scenario_putall_fails_on_last_item_after_overwrites() -> t.Any:
    b: t.Any = bidict({1: 'a', 2: 'b', 3: 'c'})
    try:
        b.putall([(1, 'x'), (4, 'b'), (5, 'c'), (6, 'x')], OnDup(key=DROP_OLD, val=DROP_OLD))
        b.putall([(7, 'g'), (1, 'y'), (8, 'x')], OnDup(key=DROP_OLD, val=RAISE))
    except Exception as exc:  # noqa: BLE001
        return [repr(exc), list(b.items()), sorted(b.inverse.items())]
    return [None, list(b.items()), sorted(b.inverse.items())]


def scenario_putall_dropping_new_duplicates() -> t.Any:
    b: t.Any = OrderedBidict({1: 'a', 2: 'b'})
    b.putall([(1, 'z'), (3, 'b'), (4, 'd'), (2, 'a')], OnDup(key=DROP_NEW, val=DROP_NEW))
    return [list(b.items()), list(b.inverse.items())]


def scenario_subclass_repr_copy_and_merge() -> t.Any:
    class Elements(bidict[t.Any, t.Any]):
        pass

    b: t.Any = Elements(H=1)
    return [repr(b), repr(b.inverse), repr(b.copy()), repr(b | {'He': 2}), repr({'He': 2} | b), repr(b.inverse.inverse)]
