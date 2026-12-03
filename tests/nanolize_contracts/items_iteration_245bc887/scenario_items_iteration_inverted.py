"""Inputs of :func:`bidict.inverted` whose results are recorded on the original."""

from __future__ import annotations

import typing as t
from itertools import count
from itertools import islice

from bidict import OrderedBidict
from bidict import bidict
from bidict import frozenbidict
from bidict import inverted


class KeysAndGetItem:
    """Has keys() and __getitem__ and nothing else of a mapping."""

    def __init__(self, data: dict[t.Any, t.Any], keys: list[t.Any]) -> None:
        self.data = data
        self.names = keys

    def keys(self) -> list[t.Any]:
        return self.names

    def __getitem__(self, key: t.Any) -> t.Any:
        return self.data[key]


class HasInvertedMethod:
    def __init__(self, result: t.Any) -> None:
        self.result = result

    def __inverted__(self) -> t.Any:
        return self.result


class InvertedMethodRaises:
    def __inverted__(self) -> t.Any:
        raise LookupError('no inverse here')


class DictWithInvertedNone(dict[t.Any, t.Any]):
    __inverted__ = None


def scenario_empty_dict() -> t.Any:
    return list(inverted({}))


def scenario_empty_list() -> t.Any:
    return list(inverted([]))


def scenario_empty_ordered_bidict() -> t.Any:
    return list(inverted(OrderedBidict()))


def scenario_dict_of_two_items() -> t.Any:
    return list(inverted({1: 'one', 2: 'two'}))


def scenario_list_of_pairs_with_repeated_key_and_value() -> t.Any:
    return list(inverted([(1, 'a'), (1, 'b'), (2, 'a'), (1, 'a')]))


def scenario_generator_of_pairs() -> t.Any:
    return list(inverted((i * i, i) for i in range(2, 5)))


def scenario_first_three_of_endless_generator() -> t.Any:
    return list(islice(inverted((i, -i) for i in count(1)), 3))


def scenario_items_given_as_lists() -> t.Any:
    arg: t.Any = [[1, 'one'], [2, 'two']]
    return list(inverted(arg))


def scenario_dict_with_unhashable_values() -> t.Any:
    return list(inverted({1: [1, 2], 2: {'k': None}}))


def scenario_int_argument() -> t.Any:
    arg: t.Any = 5
    return list(inverted(arg))


def scenario_none_argument() -> t.Any:
    arg: t.Any = None
    return list(inverted(arg))


def scenario_no_argument() -> t.Any:
    fn: t.Any = inverted
    return fn()


def scenario_two_positional_arguments() -> t.Any:
    fn: t.Any = inverted
    return fn({1: 'one'}, {2: 'two'})


def scenario_argument_by_keyword() -> t.Any:
    return list(inverted(arg={1: 'one'}))


def scenario_inverted_twice() -> t.Any:
    return list(inverted(inverted([(1, 'a'), (1, 'b'), (2, 'a')])))


def scenario_iterator_read_again_after_its_end() -> t.Any:
    it = inverted({1: 'one', 2: 'two'})
    first = next(it)
    rest = list(it)
    again = list(it)
    return [first, rest, again]


def scenario_bidict_of_one_item() -> t.Any:
    return list(inverted(bidict({1: 'one'})))


def scenario_bidict_of_three_items_sorted() -> t.Any:
    return sorted(inverted(bidict({1: 'one', 2: 'two', 3: 'three'})))


def scenario_frozenbidict_inverse_sorted() -> t.Any:
    return sorted(inverted(frozenbidict({1: 'one', 2: 'two'}).inverse))


def scenario_ordered_bidict() -> t.Any:
    return list(inverted(OrderedBidict({2: 4, 3: 9, 1: 1})))


def scenario_ordered_bidict_inverse() -> t.Any:
    return list(inverted(OrderedBidict({2: 4, 3: 9, 1: 1}).inverse))


def scenario_ordered_bidict_after_delete_add_and_move_to_end() -> t.Any:
    ordered = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    before = list(inverted(ordered))
    del ordered[2]
    ordered[4] = 'four'
    ordered.move_to_end(1)
    return [before, list(inverted(ordered))]


def scenario_ordered_bidict_after_forceput_of_existing_value() -> t.Any:
    ordered = OrderedBidict({1: 'one', 2: 'two', 3: 'three'})
    ordered.forceput(5, 'two')
    return list(inverted(ordered))


def scenario_bidict_after_clear() -> t.Any:
    bi = bidict({1: 'one'})
    bi.clear()
    return list(inverted(bi))


def scenario_object_with_keys_and_getitem() -> t.Any:
    arg: t.Any = KeysAndGetItem({'ab': 1, 'cd': 2}, ['cd', 'ab'])
    return list(inverted(arg))


def scenario_object_whose_keys_names_a_missing_key() -> t.Any:
    arg: t.Any = KeysAndGetItem({'ab': 1}, ['ab', 'zz'])
    return list(inverted(arg))


def scenario_object_whose_keys_repeats_a_key() -> t.Any:
    arg: t.Any = KeysAndGetItem({'ab': 1}, ['ab', 'ab'])
    return list(inverted(arg))


def scenario_inverted_method_returning_a_list() -> t.Any:
    arg: t.Any = HasInvertedMethod([('x', 1), ('y', 2)])
    return inverted(arg)


def scenario_inverted_method_returning_a_string() -> t.Any:
    arg: t.Any = HasInvertedMethod('anything at all')
    return inverted(arg)


def scenario_inverted_method_returning_none() -> t.Any:
    arg: t.Any = HasInvertedMethod(None)
    return inverted(arg)


def scenario_inverted_method_that_raises() -> t.Any:
    arg: t.Any = InvertedMethodRaises()
    return inverted(arg)


def scenario_dict_subclass_with_inverted_attribute_none() -> t.Any:
    return list(inverted(DictWithInvertedNone({1: 'one', 2: 'two'})))
