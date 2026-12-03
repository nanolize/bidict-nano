# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations


class BidictException(Exception):
    pass


class DuplicationError(BidictException):
    pass


class KeyDuplicationError(DuplicationError):
    pass


class ValueDuplicationError(DuplicationError):
    pass


class KeyAndValueDuplicationError(KeyDuplicationError, ValueDuplicationError):
    pass
