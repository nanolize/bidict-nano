# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from collections.abc import Mapping
from operator import itemgetter

from ._typing import KT
from ._typing import VT
from ._typing import ItemsIter
from ._typing import MapOrItems


def iteritems(arg: MapOrItems[KT, VT] = (), /, **kw: VT) -> ItemsIter[KT, VT]:
    if isinstance(arg, Mapping):
        yield from arg.items()
    elif hasattr(arg, 'keys'):  # not isinstance(arg, Maplike): keys() may come from __getattr__
        for key in arg.keys():
            yield key, arg[key]
    else:
        yield from arg
    yield from kw.items()


swap = itemgetter(1, 0)


def inverted(arg: MapOrItems[KT, VT]) -> ItemsIter[VT, KT]:
    inv = getattr(arg, '__inverted__', None)
    return inv() if callable(inv) else map(swap, iteritems(arg))
