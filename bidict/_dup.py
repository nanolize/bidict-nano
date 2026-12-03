# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t
from enum import Enum

from ._typing import override


class OnDupAction(Enum):
    RAISE = 'RAISE'
    DROP_OLD = 'DROP_OLD'
    DROP_NEW = 'DROP_NEW'

    @override
    def __repr__(self) -> str:
        return f'{type(self).__name__}.{self.name}'


RAISE: t.Final[OnDupAction] = OnDupAction.RAISE
DROP_OLD: t.Final[OnDupAction] = OnDupAction.DROP_OLD
DROP_NEW: t.Final[OnDupAction] = OnDupAction.DROP_NEW


class OnDup(t.NamedTuple):
    # When an item duplicates the key of one item and the value of another, only *val* applies.
    key: OnDupAction = DROP_OLD
    val: OnDupAction = RAISE


ON_DUP_DEFAULT: t.Final[OnDup] = OnDup(key=DROP_OLD, val=RAISE)
ON_DUP_RAISE: t.Final[OnDup] = OnDup(key=RAISE, val=RAISE)
ON_DUP_DROP_OLD: t.Final[OnDup] = OnDup(key=DROP_OLD, val=DROP_OLD)
