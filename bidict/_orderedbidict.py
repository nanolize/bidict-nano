# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t

from ._bidict import MutableBidict
from ._orderedbase import OrderedBidictBase
from ._typing import KT
from ._typing import VT
from ._typing import override


class OrderedBidict(OrderedBidictBase[KT, VT], MutableBidict[KT, VT]):
    if t.TYPE_CHECKING:

        @property
        @override
        def inverse(self) -> OrderedBidict[VT, KT]: ...

        @property
        @override
        def inv(self) -> OrderedBidict[VT, KT]: ...

    @override
    def clear(self) -> None:
        super().clear()
        self._node_by_korv.clear()
        self._sntl.reset()

    @override
    def _pop(self, key: KT) -> VT:
        # Look the node up by the contained key or value, which a backing mapping may match *key* to
        # where _node_by_korv would not.
        val = self._fwdm[key]
        korv = self._invm[val] if self._bykey else val
        node = self._node_by_korv[korv]
        # Dissociate while the item is still contained, since that hashes and may fail.
        self._dissoc_node(node)
        try:
            return super()._pop(key)
        except BaseException:
            self._node_by_korv.forceput(korv, node)
            self._relink_node(node)
            raise

    @override
    def popitem(self, last: bool = True) -> tuple[KT, VT]:
        if not self:
            raise KeyError('OrderedBidict is empty')
        korv = self._node_by_korv.inverse[self._sntl.prv if last else self._sntl.nxt]
        if self._bykey:
            return korv, self._pop(korv)
        return self.inverse._pop(korv), korv

    def move_to_end(self, key: KT, last: bool = True) -> None:
        val = self._fwdm[key]
        node = self._node_by_korv[self._invm[val] if self._bykey else val]  # as in _pop()
        sntl = self._sntl
        end = sntl.prv if last else sntl.nxt
        if node is end:  # no change, so iterators stay valid
            return
        prv, nxt = node.prv, node.nxt
        prv.nxt = nxt
        nxt.prv = prv
        sntl.mutated()
        if last:
            node.prv, node.nxt = end, sntl
            end.nxt = sntl.prv = node
        else:
            node.prv, node.nxt = sntl, end
            sntl.nxt = end.prv = node
