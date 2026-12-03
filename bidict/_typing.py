# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import sys
import typing as t
from collections.abc import Iterable
from collections.abc import Iterator
from enum import Enum


if sys.version_info >= (3, 12):
    from typing import override as override
else:
    from typing_extensions import override as override


KT = t.TypeVar('KT')
VT = t.TypeVar('VT')
VT_co = t.TypeVar('VT_co', covariant=True)
DT = t.TypeVar('DT')
MissingT = Enum('MissingT', {'MISSING': 'MISSING'})
MISSING: t.Final[t.Literal[MissingT.MISSING]] = MissingT.MISSING
ODT: t.TypeAlias = DT | MissingT

Items: t.TypeAlias = Iterable[tuple[KT, VT]]
ItemsIter: t.TypeAlias = Iterator[tuple[KT, VT]]


class Maplike(t.Protocol[KT, VT_co]):
    # Static typing only: at runtime, iteritems() checks hasattr(arg, 'keys'), as dict() does.
    def keys(self) -> Iterable[KT]: ...
    def __getitem__(self, key: KT, /) -> VT_co: ...


MapOrItems: t.TypeAlias = Maplike[KT, VT] | Items[KT, VT]
