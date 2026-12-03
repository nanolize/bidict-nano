# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t
from collections.abc import ItemsView

from ._base import BidictBase
from ._typing import KT
from ._typing import VT
from ._typing import override


class frozenbidict(BidictBase[KT, VT]):
    if t.TYPE_CHECKING:

        @property
        @override
        def inverse(self) -> frozenbidict[VT, KT]: ...

        @property
        @override
        def inv(self) -> frozenbidict[VT, KT]: ...

    @override
    def __hash__(self) -> int:
        if getattr(self, '_hash', None) is None:
            # Same as hash(frozenset(self.items())), without building the frozenset.
            self._hash: int = ItemsView(self)._hash()
        return self._hash
