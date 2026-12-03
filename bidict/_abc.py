# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import MutableMapping

from ._typing import KT
from ._typing import VT


class BidirectionalMapping(Mapping[KT, VT]):
    __slots__ = ()

    @property
    @abstractmethod
    def inverse(self) -> BidirectionalMapping[VT, KT]:
        # Reached when an override merely returns super().inverse.
        raise NotImplementedError

    def __inverted__(self) -> Iterator[tuple[VT, KT]]:
        return iter(self.inverse.items())


class MutableBidirectionalMapping(BidirectionalMapping[KT, VT], MutableMapping[KT, VT]):
    __slots__ = ()
