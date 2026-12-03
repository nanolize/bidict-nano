# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t
from collections.abc import Iterator
from weakref import ref as weakref

from ._base import BidictBase
from ._base import BidictValuesView
from ._base import Unwrites
from ._base import _ItemsView
from ._base import _KeysView
from ._base import _NonReversibleItemsView
from ._base import _NonReversibleKeysView
from ._bidict import bidict
from ._iter import iteritems
from ._typing import KT
from ._typing import MISSING
from ._typing import VT
from ._typing import MapOrItems
from ._typing import override


_MUTATED_DURING_ITERATION = 'ordered bidict mutated during iteration'


class WeakAttr:
    """Descriptor that keeps its value as a weakref in *slot*."""

    def __init__(self, *, slot: str) -> None:
        self.slot = slot

    def __set__(self, instance: t.Any, value: t.Any) -> None:
        setattr(instance, self.slot, weakref(value))

    def __get__(self, instance: t.Any, owner: type) -> t.Any:
        return self if instance is None else getattr(instance, self.slot)()


class Node:
    """A node of the circular doubly-linked list that orders an ordered bidict's items.

    Only *nxt* is a strong reference, and the sentinel's is weak too, so the list is no reference cycle.
    """

    prv = WeakAttr(slot='_prv_weak')
    nxt: Node
    __slots__ = ('__weakref__', '_prv_weak', 'nxt')

    def __init__(self, prv: Node, nxt: Node) -> None:
        self.prv = prv
        self.nxt = nxt

    def unlink(self) -> None:
        # Keeps its own prv and nxt, for relink().
        self.prv.nxt = self.nxt
        self.nxt.prv = self.prv

    def relink(self) -> None:
        self.prv.nxt = self.nxt.prv = self


class Version:
    """A counter that an iterator holds on to and compares for equality, to detect a change to what it iterates."""

    __slots__ = ('value',)

    def __init__(self) -> None:
        self.value = 0


class SentinelNode(Node):
    """Links the last node to the first. Linked to itself when the list is empty.

    A bidict and its inverse share it. *version* counts the changes to the keys of the one whose _bykey
    is true, *inv_version* those to the other's: replacing a key in one only replaces a value in the other,
    which does not invalidate iterators there.
    """

    nxt = WeakAttr(slot='_nxt_weak')
    __slots__ = ('_nxt_weak', 'inv_version', 'version')

    def __init__(self) -> None:
        self.version = Version()
        self.inv_version = Version()
        super().__init__(self, self)

    def mutated(self) -> None:
        self.version.value += 1
        self.inv_version.value += 1

    def rekeyed(self, *, bykey: bool) -> None:
        """Record that the bidict with this _bykey had a key replaced, its node staying in place."""
        (self.version if bykey else self.inv_version).value += 1

    def reset(self) -> None:
        if self._nxt_weak() is not self:  # emptying an empty list is no change
            self.nxt = self.prv = self
            self.mutated()

    def iternodes(self, *, reverse: bool = False) -> Iterator[Node]:
        # Not a generator: the version is captured now, not on the first next() call.
        return self._iternodes(self.version, self.version.value, reverse=reverse)

    def _iternodes(self, version: Version, initial_version: int, *, reverse: bool) -> Iterator[Node]:
        node = self.prv if reverse else self.nxt
        while True:
            # Also checked on reaching the end, which a mutation may have moved the iterator to.
            if version.value != initial_version:
                raise RuntimeError(_MUTATED_DURING_ITERATION)
            if node is self:
                return
            yield node
            # Literal attribute names: a dynamic getattr() costs more than the rest of this loop.
            node = node.prv if reverse else node.nxt

    def new_last_node(self) -> Node:
        last = self.prv
        node = Node(last, self)
        last.nxt = self.prv = node
        self.mutated()
        return node


class OrderedBidictBase(BidictBase[KT, VT]):
    #: Each node by the key of its item if _bykey, else by its value. Shared with the inverse, whose _bykey is opposite.
    _node_by_korv: bidict[t.Any, Node]
    _bykey: bool

    def __init__(self, arg: MapOrItems[KT, VT] = (), /, **kw: VT) -> None:
        self._sntl = SentinelNode()
        self._node_by_korv = bidict()
        self._bykey = True
        super().__init__(arg, **kw)

    if t.TYPE_CHECKING:

        @property
        @override
        def inverse(self) -> OrderedBidictBase[VT, KT]: ...

        @property
        @override
        def inv(self) -> OrderedBidictBase[VT, KT]: ...

    @override
    def _make_inverse(self) -> OrderedBidictBase[VT, KT]:
        inv = t.cast('OrderedBidictBase[VT, KT]', super()._make_inverse())
        inv._sntl = self._sntl
        inv._node_by_korv = self._node_by_korv
        inv._bykey = not self._bykey
        return inv

    def _assoc_node(self, node: Node, key: KT, val: VT) -> None:
        self._node_by_korv.forceput(key if self._bykey else val, node)

    def _dissoc_node(self, node: Node) -> None:
        del self._node_by_korv.inverse[node]
        node.unlink()
        self._sntl.mutated()

    def _reassoc_node(self, node: Node, key: KT, val: VT) -> None:
        # Dissociate first: forceput() does nothing if it finds the node's current key or value equal to the old one.
        del self._node_by_korv.inverse[node]
        self._assoc_node(node, key, val)

    def _relink_node(self, node: Node) -> None:
        node.relink()
        self._sntl.mutated()

    @override
    def _init_from(self, other: MapOrItems[KT, VT]) -> None:
        super()._init_from(other)
        korv_by_node = self._node_by_korv.inverse
        korv_by_node.clear()
        self._sntl.reset()
        new_node, assoc, korv = self._sntl.new_last_node, korv_by_node.__setitem__, 0 if self._bykey else 1
        for item in iteritems(other):
            assoc(new_node(), item[korv])

    @override
    def _write(self, newkey: KT, newval: VT, oldkey: t.Any, oldval: t.Any, unwrites: Unwrites | None) -> None:
        dupkey, dupval = oldval is not MISSING, oldkey is not MISSING
        # Look nodes up by the contained objects: a backing mapping may match a given object to a contained
        # one that _node_by_korv would not.
        if dupkey:
            newkey = self._invm[oldval]
        if dupval:
            newval = self._fwdm[oldkey]
        super()._write(newkey, newval, oldkey, oldval, unwrites)
        assoc, nodes, bykey = self._assoc_node, self._node_by_korv, self._bykey
        if not (dupkey or dupval):
            node = self._sntl.new_last_node()
            try:
                assoc(node, newkey, newval)
            except BaseException:
                node.unlink()
                raise
            if unwrites is not None:
                unwrites.append((self._dissoc_node, node))
        elif dupkey and dupval:
            # Two items collapse into one, which keeps the node of the item that had newkey.
            oldnode, node = (nodes[oldkey], nodes[newkey]) if bykey else (nodes[newval], nodes[oldval])
            self._dissoc_node(oldnode)
            if unwrites is not None:
                unwrites.extend(((assoc, oldnode, oldkey, newval), (self._relink_node, oldnode)))
            assoc(node, newkey, newval)
            if unwrites is not None:
                unwrites.append((assoc, node, newkey, oldval))
        else:
            # The item keeps its node. Whichever of this bidict and its inverse had a key replaced is rekeyed,
            # and only if that is what nodes are looked up by does the node's association change.
            rekeyed = bykey is dupval
            if rekeyed:
                node = nodes[oldkey if dupval else oldval]
                assoc(node, newkey, newval)
                if unwrites is not None:
                    old = (oldkey, newval) if dupval else (newkey, oldval)
                    unwrites.append((self._reassoc_node, node, *old))
            self._sntl.rekeyed(bykey=rekeyed)

    @override
    def __iter__(self) -> Iterator[KT]:
        return self._iter(reverse=False)

    @override
    def __reversed__(self) -> Iterator[KT]:
        return self._iter(reverse=True)

    def _iter(self, *, reverse: bool = False, values: bool = False) -> Iterator[t.Any]:
        """Iterate the keys, or the values, in linked-list order. Either way a change to the keys invalidates it."""
        # Not a generator: the version is captured now, not on the first next() call.
        sntl, bykey = self._sntl, self._bykey
        version = sntl.version if bykey else sntl.inv_version
        nodes = sntl._iternodes(version, version.value, reverse=reverse)
        korv_by_node = self._node_by_korv.inverse
        if bykey is not values:
            return (korv_by_node[node] for node in nodes)
        other_by_korv = self._fwdm if bykey else self._invm
        return (other_by_korv[korv_by_node[node]] for node in nodes)

    # The order is that of the linked list, which _fwdm's differs from once an existing item is changed,
    # so none of the views can be those of _fwdm.
    @override
    def keys(self) -> _KeysView[KT]:
        return (_KeysView if self._reversible else _NonReversibleKeysView)(self)

    @override
    def items(self) -> _ItemsView[KT, VT]:
        return (_ItemsView if self._reversible else _NonReversibleItemsView)(self)

    @override
    def values(self) -> _OrderedBidictValuesView[VT]:
        return (_OrderedBidictValuesView if self._reversible else _NonReversibleOrderedBidictValuesView)(self.inverse)


class _OrderedBidictValuesView(BidictValuesView[VT]):
    __slots__ = ()

    @override
    def __iter__(self) -> Iterator[VT]:
        return self._mapping.inverse._iter(values=True)

    @override
    def __reversed__(self) -> Iterator[VT]:
        ob = self._mapping.inverse
        # The class may have opted out of reversed() after this view's class was chosen.
        if type(ob).__reversed__ is None:
            raise TypeError(f'{type(ob).__name__!r} object is not reversible')
        return ob._iter(reverse=True, values=True)


class _NonReversibleOrderedBidictValuesView(_OrderedBidictValuesView[VT]):
    __reversed__ = None
    __slots__ = ()
