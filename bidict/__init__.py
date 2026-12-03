# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

# Private aliases keep these out of the names that the package exports.
from __future__ import annotations as _annotations

import sys as _sys

from ._abc import BidirectionalMapping as BidirectionalMapping
from ._abc import MutableBidirectionalMapping as MutableBidirectionalMapping
from ._base import BidictBase as BidictBase
from ._base import BidictKeysView as BidictKeysView
from ._base import GeneratedBidictInverse as GeneratedBidictInverse
from ._bidict import MutableBidict as MutableBidict
from ._bidict import bidict as bidict
from ._dup import DROP_NEW as DROP_NEW
from ._dup import DROP_OLD as DROP_OLD
from ._dup import ON_DUP_DEFAULT as ON_DUP_DEFAULT
from ._dup import ON_DUP_DROP_OLD as ON_DUP_DROP_OLD
from ._dup import ON_DUP_RAISE as ON_DUP_RAISE
from ._dup import RAISE as RAISE
from ._dup import OnDup as OnDup
from ._dup import OnDupAction as OnDupAction
from ._exc import BidictException as BidictException
from ._exc import DuplicationError as DuplicationError
from ._exc import KeyAndValueDuplicationError as KeyAndValueDuplicationError
from ._exc import KeyDuplicationError as KeyDuplicationError
from ._exc import ValueDuplicationError as ValueDuplicationError
from ._frozen import frozenbidict as frozenbidict
from ._iter import inverted as inverted
from ._orderedbase import OrderedBidictBase as OrderedBidictBase
from ._orderedbidict import OrderedBidict as OrderedBidict


for _obj in tuple(globals().values()):
    _module = getattr(_obj, '__module__', '')
    if not _module.startswith('bidict.'):
        continue
    # typing.get_type_hints() evaluates a class's string annotations in the module that its __module__ names,
    # so evaluate them here, in the module that defines the class, before renaming that.
    if isinstance(_obj, type) and '__annotations__' in vars(_obj):
        _globals = vars(_sys.modules[_module])
        _obj.__annotations__ = {
            _name: eval(_ann, _globals) if isinstance(_ann, str) else _ann
            for _name, _ann in _obj.__annotations__.items()
        }
    try:
        _obj.__module__ = 'bidict'
    except AttributeError:
        pass
