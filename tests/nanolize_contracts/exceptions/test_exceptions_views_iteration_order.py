"""Stands for tests/test_bidict.py::test_views_agree_with_iteration_order.

The assertions and the pinned example are those of the original. The original draws its
items with hypothesis from the subsets of 16 (key, value) pairs; hypothesis writes a directory
of its own where the tests run, so the same space is walked here without it: every subset of
up to 4 pairs, and a fixed sample of the larger ones, for every bidict type. The bidict types
are the ones of the original that the public interface alone can make: the built-in ones,
and the immutable ordered bidict whose on_dup lets a bulk __init__ overwrite an item.
"""

from __future__ import annotations

import typing as t
from collections.abc import Iterable
from collections.abc import Reversible
from collections.abc import Sequence
from itertools import chain
from itertools import combinations
from itertools import product
from random import Random

import pytest

from bidict import ON_DUP_DROP_OLD
from bidict import BidictBase
from bidict import DuplicationError
from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')

BT = type[BidictBase[KT, VT]]
Items = Sequence[tuple[int, int]]


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict.

    Uses a permissive on_dup so that even a bulk __init__ can overwrite an existing item.
    """

    on_dup = ON_DUP_DROP_OLD


builtin_bidict_types: tuple[BT[t.Any, t.Any], ...] = (bidict, frozenbidict, OrderedBidict)
bidict_types: tuple[BT[t.Any, t.Any], ...] = (*builtin_bidict_types, UserOrderedBiBase)


def should_be_reversible(bi_t: BT[KT, VT]) -> bool:
    # Every ordered bidict is reversible regardless of its backing mappings, and so is every
    # built-in bidict type. Those are all the types this file draws from.
    return bi_t in builtin_bidict_types or issubclass(bi_t, OrderedBidictBase)


def powerset(iterable: Iterable[tuple[int, int]]) -> list[tuple[tuple[int, int], ...]]:
    pairs = tuple(iterable)
    return list(chain.from_iterable(combinations(pairs, r) for r in range(len(pairs) + 1)))


def invdict(d: dict[KT, VT]) -> dict[VT, KT]:
    return {v: k for (k, v) in d.items()}


def dedup(x: Iterable[tuple[KT, VT]]) -> dict[KT, VT]:
    return invdict(invdict(dict(x)))


ks = tuple(range(1, 5))
vs = tuple(range(-1, -5, -1))
all_items = powerset(product(ks, vs))
small_items = [i for i in all_items if len(i) <= 4]
large_items = [i for i in all_items if len(i) > 4]
# Pin the case that actually exercises the divergence, rather than relying on it being
# sampled: (3, -1) overwrites (1, -1) in place, so an ordered bidict keeps the item's
# original position while its backing mappings append the new key and drop the old one.
pinned_items: Items = ((1, -1), (2, -2), (3, -1))


def check_views_agree_with_iteration_order(items: Items, bidict_t: BT[int, int]) -> None:
    try:
        bi = bidict_t(items)
    except DuplicationError:  # this type's on_dup rejects these items; settle for a 1:1 init
        bi = bidict_t(dedup(items))
    expect = [(k, bi[k]) for k in bi]  # the items in iteration order, without using items()
    assert list(bi.keys()) == list(bi)
    assert list(bi.items()) == expect
    assert list(dict(bi)) == list(bi)  # dict(mapping) goes through keys()
    assert bi.equals_order_sensitive(bidict_t(expect))
    assert list(bi.values()) == [v for (_, v) in expect]
    assert list(bi.items()) == list(zip(bi.keys(), bi.values(), strict=True))
    if should_be_reversible(bidict_t):
        keysview, itemsview = bi.keys(), bi.items()
        assert isinstance(keysview, Reversible)
        assert isinstance(itemsview, Reversible)
        assert list(reversed(keysview)) == list(bi)[::-1]
        assert list(reversed(itemsview)) == expect[::-1]


@pytest.mark.parametrize('bidict_t', bidict_types)
def test_views_agree_with_iteration_order(bidict_t: BT[int, int]) -> None:
    """Every order-sensitive API must agree with the bidict's own iteration order."""
    assert pinned_items in small_items
    sampled = Random(20261202).sample(large_items, 3000)
    for items in (*small_items, *sampled):
        check_views_agree_with_iteration_order(items, bidict_t)


def test_views_agree_with_iteration_order_pinned_example() -> None:
    """The pinned example of the original: a bulk __init__ that overwrites an item in place."""
    bi = UserOrderedBiBase(pinned_items)
    assert list(bi) == [3, 2]  # (3, -1) took the place of (1, -1)
    check_views_agree_with_iteration_order(pinned_items, UserOrderedBiBase)
