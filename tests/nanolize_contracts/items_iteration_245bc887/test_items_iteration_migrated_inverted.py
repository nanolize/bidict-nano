"""The original ``test_inverted`` of tests/test_bidict.py, through the public interface alone.

The original draws its items from the subsets of ``product(ks, vs)`` and its bidict type from a
list of types. This file checks every one of those subsets, with each bidict type of that list
that the public interface gives: the built-in ones and the immutable ordered user type, which sets
only the public class attribute ``on_dup``.
"""

from __future__ import annotations

import typing as t
from collections.abc import Iterable
from collections.abc import Mapping
from itertools import chain
from itertools import combinations
from itertools import product

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import BidictBase
from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict
from bidict import inverted


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')

Items = tuple[tuple[int, int], ...]
BT = type[BidictBase[int, int]]


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict.

    Uses a permissive on_dup so that even a bulk __init__ can overwrite an existing item.
    """

    on_dup = ON_DUP_DROP_OLD


ks = tuple(range(1, 5))
vs = tuple(range(-1, -5, -1))
bidict_types: tuple[type[BidictBase[t.Any, t.Any]], ...] = (bidict, frozenbidict, OrderedBidict, UserOrderedBiBase)


def powerset(iterable: Iterable[t.Any]) -> Iterable[tuple[t.Any, ...]]:
    iterable = tuple(iterable)
    return chain.from_iterable(combinations(iterable, r) for r in range(len(iterable) + 1))


def invdict(d: dict[KT, VT]) -> dict[VT, KT]:
    return {v: k for (k, v) in d.items()}


def dedup(x: Iterable[tuple[KT, VT]]) -> dict[KT, VT]:
    return invdict(invdict(dict(x)))


def assert_mappings_are_inverse(m1: Mapping[KT, VT], m2: Mapping[VT, KT]) -> None:
    assert len(m1) == len(m2)
    assert all(k == m2[v] for (k, v) in m1.items())
    assert m1.keys() == frozenset(m2.values())
    assert frozenset(m1.values()) == m2.keys()


def assert_bidicts_equal(b1: BidictBase[KT, VT], b2: BidictBase[KT, VT]) -> None:
    assert b1 == b2
    assert b1.inv == b2.inv
    assert_mappings_are_inverse(b1, b2.inv)
    assert_mappings_are_inverse(b1.inv, b2)


@pytest.mark.parametrize('bidict_t', bidict_types)
def test_inverted(bidict_t: BT) -> None:
    all_items: list[Items] = list(powerset(product(ks, vs)))
    assert len(all_items) == 2 ** (len(ks) * len(vs))
    # Many subsets give the same items once their duplicates are dropped, in the same order. The
    # bidicts of such items are checked once: a second check of the same input shows nothing new.
    seen_nodup: set[Items] = set()
    for items in all_items:
        check = tuple(inverted(inverted(items)))
        expect = items
        assert check == expect
        items_nodup = dedup(items)
        key_nodup = tuple(items_nodup.items())
        if key_nodup in seen_nodup:
            continue
        seen_nodup.add(key_nodup)
        check_bi = bidict_t(inverted(bidict_t(items_nodup)))
        expect_bi = bidict_t({v: k for (k, v) in items_nodup.items()})
        assert_bidicts_equal(check_bi, expect_bi)
