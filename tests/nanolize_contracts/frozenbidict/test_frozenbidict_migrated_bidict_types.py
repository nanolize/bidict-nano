# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

"""Tests of tests/test_bidict.py, entered through the public names of :mod:`bidict` alone.

Where an original draws its inputs with Hypothesis, which caches into the working directory,
the test here runs over every input the original's strategies can draw instead.
"""

from __future__ import annotations

import gc
import operator
import sys
import typing as t
import weakref
from collections.abc import Iterable
from collections.abc import KeysView
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import chain
from itertools import combinations
from itertools import product
from random import Random

import pytest
from typing_extensions import override

from bidict import ON_DUP_DROP_OLD
from bidict import BidictBase
from bidict import OrderedBidict
from bidict import OrderedBidictBase
from bidict import bidict
from bidict import frozenbidict


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')
BT = type[BidictBase[KT, VT]]
MBT = type[bidict[KT, VT]] | type[OrderedBidict[KT, VT]]
Items121 = dict[t.Any, t.Any]


class UserOrderedBiBase(OrderedBidictBase[KT, VT]):
    """An immutable ordered bidict, i.e. an OrderedBidictBase that is not an OrderedBidict."""

    on_dup = ON_DUP_DROP_OLD


bidict_types: tuple[BT[t.Any, t.Any], ...] = (bidict, frozenbidict, OrderedBidict, UserOrderedBiBase)
mutable_bidict_types: tuple[MBT[t.Any, t.Any], ...] = (bidict, OrderedBidict)



class SupportsKeysAndGetItem(t.Generic[KT, VT]):
    def __init__(self, *args: t.Any, **kw: t.Any) -> None:
        self.mapping = t.cast('Mapping[KT, VT]', dict(*args, **kw))

    def keys(self) -> KeysView[KT]:
        return self.mapping.keys()

    def __getitem__(self, key: KT) -> VT:
        return self.mapping[key]


class EqualsAnything:
    """Compares equal to everything, like unittest.mock.ANY."""

    @override
    def __eq__(self, other: object) -> bool:
        return True

    @override
    def __hash__(self) -> int:
        return 0


ANY = EqualsAnything()


class Handle:
    """Hashable by identity, with a repr that includes its *owner*'s, as a handle's might show the registry that owns it.

    Its repr has no recursion guard of its own (unlike e.g. a dataclass's), so when its owner contains it,
    only the owner's repr can stop the cycle.
    """

    owner: object = None

    @override
    def __repr__(self) -> str:
        return f'Handle({self.owner!r})'


@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_pop_missing_key(bi_t: MBT[t.Any, t.Any]) -> None:
    bi = bi_t()
    with pytest.raises(KeyError):
        bi.pop('foo')
    assert bi.pop('foo', 'bar') == 'bar'


@pytest.mark.parametrize('bi_t', bidict_types)
def test_eq_defers_to_other_eq(bi_t: BT[KT, VT]) -> None:
    """bidict.__eq__(other) should defer to other.__eq__ when other is not a mapping."""
    # ANY.__eq__ always returns true, so this test will fail if bi_t.__eq__ fails to defer.
    assert bi_t() == ANY


@pytest.mark.parametrize(
    ('bi_t', 'non_mapping'),
    list(product(bidict_types, (None, 1, [], SupportsKeysAndGetItem[t.Any, t.Any]({})))),
    ids=[f'{bi_t.__name__}-{label}' for (bi_t, label) in product(bidict_types, ('None', '1', 'list', 'keys_and_getitem'))],
)
def test_eq_and_or_with_non_mapping(bi_t: BT[KT, VT], non_mapping: t.Any) -> None:
    bi = bi_t()
    assert bi != non_mapping
    assert not bi.equals_order_sensitive(non_mapping)
    with pytest.raises(TypeError):
        bi | non_mapping
    with pytest.raises(TypeError):
        non_mapping | bi


@pytest.mark.parametrize('bi_t', bidict_types)
def test_repr_with_indirect_self_reference(bi_t: BT[t.Any, t.Any]) -> None:
    """Where an item's repr includes the bidict (or its inverse), the bidict's repr must print a
    placeholder rather than recurse without end, as a dict's or an OrderedDict's does.

    A bidict can't contain itself, but it can contain such an item.
    """
    val = Handle()
    bi = bi_t({1: val})
    val.owner = bi
    assert repr(bi) == str(bi) == f'{bi_t.__name__}({{1: Handle(...)}})'
    for view in (bi.keys(), bi.values(), bi.items()):
        repr(view)  # (some views' reprs go through the bidict's)
    key = Handle()
    bi = bi_t({key: 1})
    key.owner = bi.inverse
    inv_name = type(bi.inverse).__name__
    assert repr(bi) == f'{bi_t.__name__}({{Handle({inv_name}({{1: Handle(...)}})): 1}})'


@pytest.mark.parametrize('bi_t', bidict_types)
def test_values_view_repr_shows_its_bidict(bi_t: BT[t.Any, t.Any]) -> None:
    """A values view's repr shows the bidict whose values it views, as ValuesView's does,
    and so lists them in the order the view yields them.

    Overwriting key 1's value moves it to the end of the backing inverse mapping but not of
    the forward one, so the inverse lists the values in a different order.
    """
    bi = bi_t([(1, 'a'), (2, 'b'), (1, 'c')])
    for b in (bi, bi.inverse):
        view = b.values()
        assert repr(view) == f'{type(view).__name__}({b!r})'


@pytest.mark.parametrize('bi_t', bidict_types)
def test_inv_aliases_inverse(bi_t: BT[KT, VT]) -> None:
    """bi.inv should alias bi.inverse."""
    bi = bi_t()
    assert bi.inverse is bi.inv
    assert bi.inv.inverse is bi.inverse.inv


@pytest.mark.parametrize('bi_t', bidict_types)
def test_get_type_hints(bi_t: t.Any) -> None:
    """typing.get_type_hints() resolves the annotations of every class in a bidict subclass's MRO.

    It looks each class's annotations up in the module that the class's __module__ names, which for
    the classes that bidict exports is not the module that defined them (see bidict/__init__.py).
    """

    class Sub(bi_t):
        note: str

    assert t.get_type_hints(Sub)['note'] is str


@pytest.mark.parametrize('bi_t', bidict_types)
def test_class_keywords_reach_later_base(bi_t: t.Any) -> None:
    """Class keyword arguments pass through a bidict base to a later base that accepts them, as through dict."""

    class Labeled:
        label: t.ClassVar[str]

        def __init_subclass__(cls, label: str = '', **kw: t.Any) -> None:
            super().__init_subclass__(**kw)
            cls.label = label

    class Sub(bi_t, Labeled, label='sub'):
        pass

    assert Sub.label == 'sub'
    bi = Sub({1: -1})
    assert bi.inverse[-1] == 1
    assert type(bi.inverse.inverse) is Sub
    assert type(bi.inverse).label == ('sub' if type(bi.inverse) is Sub else '')


@dataclass(frozen=True)
class Tagged:
    """Equal whenever *n* is equal, but each instance is distinguishable by its *tag*.

    Stands in for the realistic case of value-equal objects that carry distinct state,
    e.g. a dataclass whose __eq__ covers only some of its fields.
    """

    n: int
    tag: str = ''

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Tagged) and self.n == other.n

    @override
    def __hash__(self) -> int:
        return hash(self.n)


class AsymStored:
    """Pathological type equal to AsymLookup instances, but only when on the left-hand side."""

    @override
    def __hash__(self) -> int:
        return 1

    @override
    def __eq__(self, other: object) -> bool:
        return isinstance(other, AsymLookup)


class AsymLookup:
    """Pathological type that is never equal to anything, even when an AsymStored equals it."""

    @override
    def __hash__(self) -> int:
        return 1

    @override
    def __eq__(self, other: object) -> bool:
        return False


def key_duplication(b: t.Any) -> None:
    b[Tagged(1, 'new')] = 'other'


def inverse_key_duplication(b: t.Any) -> None:
    b.inverse[Tagged(2, 'new')] = 'other'


def failed_inverse_collapse(b: t.Any) -> None:
    """Collapse two items through the inverse in an update that then fails, and so is rolled back."""
    with pytest.raises(TypeError):
        b.inverse.forceupdate([(Tagged(2, 'new'), Tagged(3, 'new')), ('x', [])])  # [] is unhashable
    assert all(x.tag == 'orig' for item in b.items() for x in item), 'rollback did not restore the contained objects'


#: (label, mutation) pairs, each writing an item that duplicates a contained key, a contained
#: value, or both, using an object that is equal to the contained one but not identical to it.
#: Some write through the inverse, since an ordered bidict's inverse finds nodes by value.
DUPLICATING_WRITES: t.Any = {
    'key_duplication': key_duplication,
    'value_duplication': lambda b: b.forceput(Tagged(9, 'new'), Tagged(2, 'new')),
    'collapse': lambda b: b.forceput(Tagged(1, 'new'), Tagged(4, 'new')),
    'inverse_key_duplication': inverse_key_duplication,
    'inverse_value_duplication': lambda b: b.inverse.forceput(Tagged(9, 'new'), Tagged(1, 'new')),
    'inverse_collapse': lambda b: b.inverse.forceput(Tagged(2, 'new'), Tagged(3, 'new')),
    'inverse_collapse_forceupdate': lambda b: b.inverse.forceupdate([(Tagged(2, 'new'), Tagged(3, 'new'))]),
    'inverse_collapse_rolled_back': failed_inverse_collapse,
}


@pytest.mark.parametrize('mutate', DUPLICATING_WRITES.values(), ids=list(DUPLICATING_WRITES))
@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_one_object_per_item_in_both_directions(bi_t: MBT[t.Any, t.Any], mutate: t.Any) -> None:
    """A bidict and its inverse must hold the same object for each item, not equal copies.

    dict keeps the key object it already has when a key is overwritten, but takes the new
    value object. In a bidict a value is also a key of the inverse, so those two conventions
    conflict; a write given an object equal to but distinct from a contained key or value keeps
    the contained object in both backing mappings, so that b.inverse[b[key]] is key still holds.
    The bidict starts with two items so that a write can also collapse them into one.
    """
    bi = bi_t({Tagged(1, 'orig'): Tagged(2, 'orig'), Tagged(3, 'orig'): Tagged(4, 'orig')})
    mutate(bi)
    for key in bi:
        val = bi[key]
        assert bi.inverse[val] is key, 'key differs between a bidict and its inverse'
        inv_key = next(k for k in bi.inverse if k == val)
        assert inv_key is val, 'value differs between a bidict and its inverse'


@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_duplicating_write_keeps_the_contained_object(bi_t: MBT[t.Any, t.Any]) -> None:
    """Of two equal objects, the one already contained is the one kept.

    That is what a dict does for keys, and it is the only self-consistent choice here:
    adopting the incoming key object instead would mean deleting and reinserting it, which
    would move the item to the end and so silently reorder the bidict.
    """
    bi = bi_t({Tagged(1, 'orig'): Tagged(2, 'orig')})
    bi[Tagged(1, 'new')] = Tagged(3, 'new')  # key duplicates the contained Tagged(1)
    (key,) = bi
    assert key.tag == 'orig'
    assert bi.inverse[bi[key]].tag == 'orig'


@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_duplicating_write_does_not_reorder(bi_t: MBT[t.Any, t.Any]) -> None:
    """Keeping the contained key object also keeps the item in place."""
    bi = bi_t({Tagged(1): 'one', Tagged(2): 'two'})
    bi[Tagged(1, 'new')] = 'uno'
    assert [k.n for k in bi] == [1, 2]


def skip_unless_dict_compares_stored_eq_lookup() -> None:
    probe: dict[t.Any, str] = {AsymStored(): 'hit'}
    if probe.get(AsymLookup()) != 'hit':
        pytest.skip('dict lookup on this runtime does not compare stored == lookup')


@pytest.mark.parametrize('bi_t', mutable_bidict_types)
def test_setitem_existing_is_noop_with_asymmetric_eq(bi_t: MBT[t.Any, t.Any]) -> None:
    """Setting an existing (key, val) pair should be a no-op even when __eq__ is asymmetric.

    dict lookup compares stored == lookup, so a lookup key that a stored key compares equal to
    hits the stored key's item even when lookup == stored is False.
    """
    skip_unless_dict_compares_stored_eq_lookup()
    stored, lookup = AsymStored(), AsymLookup()
    # Asymmetric key: dict considers *lookup* the same key as *stored* -> no-op
    b1 = bi_t()
    b1[stored] = 'v'
    b1[lookup] = 'v'
    assert len(b1) == 1
    assert next(iter(b1)) is stored
    # Asymmetric value -> no-op
    b2 = bi_t()
    b2['x'] = stored
    b2['x'] = lookup
    assert len(b2) == 1
    assert b2['x'] is stored


def powerset(iterable: Iterable[t.Any]) -> Iterable[tuple[t.Any, ...]]:
    iterable = tuple(iterable)
    return chain.from_iterable(combinations(iterable, r) for r in range(len(iterable) + 1))


def zip_equal(i1: Iterable[t.Any], i2: Iterable[t.Any]) -> bool:
    return all(map(operator.eq, i1, i2))


def invdict(d: dict[t.Any, t.Any]) -> dict[t.Any, t.Any]:
    return {v: k for (k, v) in d.items()}


def dedup(x: t.Any) -> dict[t.Any, t.Any]:
    return invdict(invdict(dict(x)))


ks = tuple(range(1, 5))
vs = tuple(range(-1, -5, -1))


def all_items121() -> list[Items121]:
    """Every value of the original's items121 strategy, once each, in the order it is first drawn from."""
    distinct = {tuple(dedup(items).items()): None for items in powerset(product(ks, vs))}
    return [dict(items) for items in distinct]


@pytest.mark.parametrize('bidict_t', bidict_types)
def test_equals_order_sensitive(bidict_t: BT[KT, VT]) -> None:
    rand = Random(0)
    checked = 0
    for items121 in all_items121():
        # Ensure there are at least 3 items in items121.
        items121.update({5: -5, 6: -6, 7: -7})
        bi = bidict_t(items121)
        items_shuf = list(items121.items())
        rand.shuffle(items_shuf)
        if zip_equal(items_shuf, items121.items()):
            continue
        map_shuf = dict(items_shuf)
        assert bi == map_shuf
        assert not bi.equals_order_sensitive(map_shuf)
        checked += 1
    assert checked > 100


def test_frozenbidicts_hashable() -> None:
    """Frozen bidicts can be hashed (and therefore inserted into sets and mappings)."""
    all121 = all_items121()
    assert len(all121) > 100
    for items121 in all121:
        bi = frozenbidict(items121)
        h1 = hash(bi)
        h2 = hash(bi)
        assert h1 == h2
        assert {bi}
        assert {bi: bi}
        bi2 = frozenbidict(items121)
        assert bi2 == bi
        assert hash(bi2) == h1


skip_if_pypy = pytest.mark.skipif(
    sys.implementation.name == 'pypy',
    reason='Requires CPython refcounting behavior',
)


@skip_if_pypy
@pytest.mark.parametrize('bidict_t', bidict_types)
def test_bidicts_freed_on_zero_refcount(bidict_t: BT[KT, VT]) -> None:
    """On CPython, the moment you have no more (strong) references to a bidict,
    there are no remaining (internal) strong references to it
    (i.e. no reference cycle was created between it and its inverse),
    allowing the memory to be reclaimed immediately, even with GC disabled.
    """
    gc.disable()
    try:
        bi = bidict_t()
        inv = bi.inverse  # The inverse is created lazily, so access it to give a cycle a chance to form.
        assert inv.inverse is bi
        weak, weakinv = weakref.ref(bi), weakref.ref(inv)
        assert weak() is not None
        assert weakinv() is not None
        del bi, inv
        assert weak() is None
        assert weakinv() is None
    finally:
        gc.enable()
