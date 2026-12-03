# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t
from collections.abc import Mapping
from contextlib import suppress

from ._abc import MutableBidirectionalMapping
from ._base import BidictBase
from ._base import Unwrites
from ._base import _undo
from ._dup import ON_DUP_DROP_OLD
from ._dup import ON_DUP_RAISE
from ._dup import OnDup
from ._typing import DT
from ._typing import KT
from ._typing import MISSING
from ._typing import ODT
from ._typing import VT
from ._typing import MapOrItems
from ._typing import override


class MutableBidict(BidictBase[KT, VT], MutableBidirectionalMapping[KT, VT]):
    if t.TYPE_CHECKING:

        @property
        @override
        def inverse(self) -> MutableBidict[VT, KT]: ...

        @property
        @override
        def inv(self) -> MutableBidict[VT, KT]: ...

    def _pop(self, key: KT) -> VT:
        val = self._fwdm.pop(key)
        try:
            del self._invm[val]
        except BaseException:
            # Put back the contained key, which may be an equal but distinct object, if it can still be looked up.
            with suppress(BaseException):
                key = self._invm[val]
            self._fwdm[key] = val
            raise
        return val

    @override
    def __delitem__(self, key: KT) -> None:
        self._pop(key)

    @override
    def __setitem__(self, key: KT, val: VT) -> None:
        self.put(key, val, on_dup=self.on_dup)

    def put(self, key: KT, val: VT, on_dup: OnDup = ON_DUP_RAISE) -> None:
        # Not via _update(), whose argument handling costs several times what writing one item does.
        old = self._dedup(key, val, on_dup)
        if old is None:
            return
        unwrites: Unwrites = []
        try:
            self._write(key, val, *old, unwrites=unwrites)
        except BaseException:
            _undo(unwrites)
            raise

    def forceput(self, key: KT, val: VT) -> None:
        self.put(key, val, on_dup=ON_DUP_DROP_OLD)

    @override
    def clear(self) -> None:
        self._fwdm.clear()
        self._invm.clear()

    @t.overload
    def pop(self, key: KT, /) -> VT: ...
    @t.overload
    def pop(self, key: KT, default: DT = ..., /) -> VT | DT: ...
    @override
    def pop(self, key: KT, default: ODT[DT] = MISSING, /) -> VT | DT:
        try:
            return self._pop(key)
        except KeyError:
            if default is MISSING:
                raise
            return default

    @override
    def popitem(self) -> tuple[KT, VT]:
        key, val = self._fwdm.popitem()
        try:
            del self._invm[val]
        except BaseException:
            self._fwdm[key] = val
            raise
        return key, val

    @override
    def update(self, arg: MapOrItems[KT, VT] = (), /, **kw: VT) -> None:
        self._update(arg, kw=kw)

    def forceupdate(self, arg: MapOrItems[KT, VT] = (), /, **kw: VT) -> None:
        self._update(arg, kw=kw, on_dup=ON_DUP_DROP_OLD)

    def putall(self, items: MapOrItems[KT, VT], on_dup: OnDup = ON_DUP_RAISE) -> None:
        self._update(items, on_dup=on_dup)

    def __ior__(self, other: Mapping[KT, VT]) -> t.Self:
        self.update(other)
        return self


class bidict(MutableBidict[KT, VT]):
    if t.TYPE_CHECKING:

        @property
        @override
        def inverse(self) -> bidict[VT, KT]: ...

        @property
        @override
        def inv(self) -> bidict[VT, KT]: ...
