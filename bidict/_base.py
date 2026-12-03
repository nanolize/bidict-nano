# Copyright 2009-2026 Joshua Bronson. All rights reserved.
#
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import typing as t
import weakref
from collections import OrderedDict
from collections.abc import ItemsView
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import KeysView
from collections.abc import Mapping
from collections.abc import MutableMapping
from collections.abc import Reversible
from collections.abc import Set
from collections.abc import ValuesView
from operator import eq
from reprlib import recursive_repr
from types import MappingProxyType

from ._abc import BidirectionalMapping
from ._dup import DROP_NEW
from ._dup import DROP_OLD
from ._dup import ON_DUP_DEFAULT
from ._dup import RAISE
from ._dup import OnDup
from ._exc import KeyAndValueDuplicationError
from ._exc import KeyDuplicationError
from ._exc import ValueDuplicationError
from ._iter import inverted
from ._iter import iteritems
from ._typing import KT
from ._typing import MISSING
from ._typing import VT
from ._typing import MapOrItems
from ._typing import override


#: Undo operations, each a callable followed by its arguments, applied last first.
Unwrites: t.TypeAlias = list[tuple[t.Any, ...]]

# A backing mapping with these keys() and items() has real dict views. (A dict subclass may return views of its own.)
_DICT_VIEW_METHODS = ((dict.keys, dict.items), (OrderedDict.keys, OrderedDict.items))


class BidictKeysView(KeysView[KT], ValuesView[KT]):
    __slots__ = ()


class ProxiedSetView:
    """Mixin for views whose Set methods use the *_viewname* dict view of *_mapping._fwdm*, which has the same elements."""

    _mapping: BidictBase[t.Any, t.Any]
    _viewname: t.ClassVar[str] = 'keys'
    __slots__ = ()

    def __len__(self) -> int:
        return len(self._mapping._fwdm)

    def __contains__(self, key: object) -> bool:
        return key in self._mapping._fwdm

    @classmethod
    def _proxy_set_methods(cls) -> None:
        def proxy(name: str) -> t.Any:
            def method(self: ProxiedSetView, *args: t.Any) -> t.Any:
                bi = self._mapping
                if not bi._fwdm_has_dict_views:
                    return getattr(Set, name)(self, *args)
                # A dict view only interoperates with other dict views, so pass it the other view's backing one.
                if len(args) == 1 and isinstance(args[0], ProxiedSetView):
                    other = args[0]._mapping
                    if other._fwdm_has_dict_views:
                        args = (getattr(other._fwdm, args[0]._viewname)(),)
                return getattr(getattr(bi._fwdm, self._viewname)(), name)(*args)

            method.__name__ = name
            method.__qualname__ = f'{cls.__qualname__}.{name}'
            return method

        for name in (
            '__lt__', '__le__', '__gt__', '__ge__', '__eq__', '__ne__', '__sub__', '__rsub__',
            '__or__', '__ror__', '__xor__', '__rxor__', '__and__', '__rand__', 'isdisjoint',
        ):  # fmt: skip
            setattr(cls, name, proxy(name))


class BidictValuesView(ProxiedSetView, BidictKeysView[VT]):
    """*_mapping* is the inverse of the bidict whose values these are, so its keys provide the set operations.

    Iteration follows the bidict's own order instead, which differs from its inverse's after an overwrite.
    """

    __slots__ = ()

    @override
    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._mapping.inverse!r})'

    @override
    def __iter__(self) -> Iterator[VT]:
        return iter(self._mapping._invm.values())

    def __reversed__(self) -> Iterator[VT]:
        invm = self._mapping._invm
        values = invm.values()
        if isinstance(invm, dict) or isinstance(values, Reversible):
            return reversed(values)
        return (invm[key] for key in reversed(self._mapping.inverse))


# The keys and items views below iterate their bidict, creating its iterator eagerly so that a mutation
# before the first next() call is detected too.
class _KeysView(ProxiedSetView, BidictKeysView[KT]):
    __slots__ = ()

    @override
    def __iter__(self) -> Iterator[KT]:
        return iter(self._mapping)

    def __reversed__(self) -> Iterator[KT]:
        return reversed(self._mapping)


class _ItemsView(ProxiedSetView, ItemsView[KT, VT]):
    _viewname = 'items'
    __slots__ = ()

    def _iter(self, keys: Iterator[KT]) -> Iterator[tuple[KT, VT]]:
        fwdm = self._mapping._fwdm
        return ((key, fwdm[key]) for key in keys)

    @override
    def __iter__(self) -> Iterator[tuple[KT, VT]]:
        return self._iter(iter(self._mapping))

    def __reversed__(self) -> Iterator[tuple[KT, VT]]:
        return self._iter(reversed(self._mapping))

    @override
    def __contains__(self, item: tuple[t.Any, t.Any]) -> bool:
        bi = self._mapping
        fwdm = bi._fwdm
        if bi._fwdm_has_dict_views:
            return item in fwdm.items()
        # As dict_items does: anything but a 2-tuple is not contained.
        if not isinstance(item, tuple) or len(item) != 2:
            return False
        try:
            val = fwdm[item[0]]
        except KeyError:
            return False
        return val is item[1] or val == item[1]


for _cls in (BidictValuesView, _KeysView, _ItemsView):
    _cls._proxy_set_methods()


# Views of a bidict that is not reversible: a None __reversed__ keeps issubclass(cls, Reversible) false.
class _NonReversibleBidictValuesView(BidictValuesView[VT]):
    __reversed__ = None
    __slots__ = ()


class _NonReversibleKeysView(_KeysView[KT]):
    __reversed__ = None
    __slots__ = ()


class _NonReversibleItemsView(_ItemsView[KT, VT]):
    __reversed__ = None
    __slots__ = ()


class GeneratedBidictInverse:
    pass


class BidictBase(BidirectionalMapping[KT, VT]):
    on_dup = ON_DUP_DEFAULT

    _fwdm: MutableMapping[KT, VT]
    _invm: MutableMapping[VT, KT]
    _fwdm_cls: t.ClassVar[type[MutableMapping[t.Any, t.Any]]] = dict
    _invm_cls: t.ClassVar[type[MutableMapping[t.Any, t.Any]]] = dict
    _fwdm_has_dict_views: t.ClassVar[bool] = True
    #: The class of the inverse: this class, unless its backing mapping classes differ.
    _inv_cls: t.ClassVar[type[BidictBase[t.Any, t.Any]]]
    _reversible: t.ClassVar[bool]

    def __init_subclass__(cls, **kw: t.Any) -> None:
        super().__init_subclass__(**kw)
        cls._init_class()

    @classmethod
    def _init_class(cls) -> None:
        fwdm_cls = cls._fwdm_cls
        cls._fwdm_has_dict_views = (fwdm_cls.keys, fwdm_cls.items) in _DICT_VIEW_METHODS
        cls._ensure_inv_cls()
        cls._set_reversed()

    if t.TYPE_CHECKING:
        # Set by _set_reversed(), to None when not reversible.
        def __reversed__(self) -> Iterator[KT]: ...

    @classmethod
    def _set_reversed(cls) -> None:
        """Set __reversed__ by whether the backing mappings are reversible, unless a class in the MRO declares it.

        A class declares it by setting it, to None to opt out. Values this method computed do not count,
        wherever they are in the MRO: they neither shadow a declared one nor stop a subclass computing its own.
        """
        declared: t.Any = MISSING
        mro = cls.__mro__
        for c in mro[: mro.index(BidictBase)]:
            ns = vars(c)
            impl = ns.get('__reversed__', MISSING)
            # One assigned after this method ran counts as declared, unless it is a value this method assigns.
            computed = ns.get('_reversed_is_computed') and (impl is _fwdm_reversed or impl is None)
            if impl is not MISSING and not computed:
                declared = impl
                break
        if declared is MISSING:
            reversible = all(issubclass(c, Reversible) for c in (cls._fwdm_cls, cls._invm_cls))
            cls.__reversed__ = t.cast('t.Any', _fwdm_reversed if reversible else None)
        elif cls.__reversed__ is not declared:  # shadowed by a value computed for an earlier base
            cls.__reversed__ = declared
        cls._reversed_is_computed = declared is MISSING
        cls._reversible = cls.__reversed__ is not None

    @classmethod
    def _ensure_inv_cls(cls) -> None:
        # A generated inverse class is created with _inv_cls set, which ends the recursion through __init_subclass__.
        if not vars(cls).get('_inv_cls'):
            cls._inv_cls = cls._make_inv_cls()

    @classmethod
    def _make_inv_cls(cls) -> type[t.Self]:
        if cls._fwdm_cls == cls._invm_cls:
            return cls
        ns = {
            '_fwdm_cls': cls._invm_cls,
            '_invm_cls': cls._fwdm_cls,
            '_inv_cls': cls,
            '__module__': cls.__module__,
            # Where pickle can find the class by reference. __name__ is what repr() shows.
            '__qualname__': f'{cls.__qualname__}._inv_cls',
        }
        return t.cast('type[t.Self]', type(f'{cls.__name__}Inv', (cls, GeneratedBidictInverse), ns))

    def __init__(self, arg: MapOrItems[KT, VT] = (), /, **kw: VT) -> None:
        self._fwdm = self._fwdm_cls()
        self._invm = self._invm_cls()
        self._update(arg, kw, rollback=False)

    @property
    @override
    def inverse(self) -> BidictBase[VT, KT]:
        # The side whose inverse is accessed first holds it strongly (_inv), and is held weakly
        # by it (_invweak), so that the pair is no reference cycle.
        inv: BidictBase[VT, KT] | None = getattr(self, '_inv', None)
        if inv is not None:
            return inv
        invweak = getattr(self, '_invweak', None)
        if invweak is not None:
            inv = invweak()
        if inv is None:
            inv = self._inv = self._make_inverse()
            self._invweak = None
            inv._inv = None
            inv._invweak = weakref.ref(self)
        return inv

    def _make_inverse(self) -> BidictBase[VT, KT]:
        inv: BidictBase[VT, KT] = self._inv_cls()
        inv._fwdm = self._invm
        inv._invm = self._fwdm
        return inv

    @property
    def inv(self) -> BidictBase[VT, KT]:
        return self.inverse

    # recursive_repr: a key's or value's repr may include this bidict, and the dict built here is new on each call.
    @override
    @recursive_repr()
    def __repr__(self) -> str:
        return f'{type(self).__name__}({dict(self.items()) if self else ""})'

    @override
    def values(self) -> BidictKeysView[VT]:
        return (BidictValuesView if self._reversible else _NonReversibleBidictValuesView)(self.inverse)

    @override
    def keys(self) -> KeysView[KT]:
        if self._fwdm_has_dict_views:
            return self._fwdm.keys()
        return (_KeysView if self._reversible else _NonReversibleKeysView)(self)

    @override
    def items(self) -> ItemsView[KT, VT]:
        if self._fwdm_has_dict_views:
            return self._fwdm.items()
        return (_ItemsView if self._reversible else _NonReversibleItemsView)(self)

    @override
    def __contains__(self, key: t.Any) -> bool:
        return key in self._fwdm

    @override
    def __eq__(self, other: object) -> bool:
        if isinstance(other, Mapping):
            return self._fwdm.items() == other.items()
        return NotImplemented

    def equals_order_sensitive(self, other: object) -> bool:
        if not isinstance(other, Mapping) or len(self) != len(other):
            return False
        return all(map(eq, self.items(), other.items()))

    def _dedup(self, key: KT, val: VT, on_dup: OnDup) -> tuple[t.Any, t.Any] | None:
        """Return the (oldkey, oldval) that writing (key, val) replaces, each MISSING if there is none.

        Return None if nothing is to be written: the item is already contained, or *on_dup* drops it.
        """
        fwdm = self._fwdm
        oldval = fwdm.get(key, MISSING)
        oldkey = self._invm.get(val, MISSING)
        if oldkey is MISSING:
            if oldval is MISSING:
                return oldkey, oldval
            action, error, args = on_dup.key, KeyDuplicationError, (key,)
        elif oldval is MISSING:
            action, error, args = on_dup.val, ValueDuplicationError, (val,)
        elif fwdm[oldkey] is oldval:
            return None
        else:
            action, error, args = on_dup.val, KeyAndValueDuplicationError, (key, val)
        if action is RAISE:
            raise error(*args)
        if action is DROP_NEW:
            return None
        assert action is DROP_OLD
        return oldkey, oldval

    def _write(self, newkey: KT, newval: VT, oldkey: t.Any, oldval: t.Any, unwrites: Unwrites | None) -> None:
        """Insert (newkey, newval), given what :meth:`_dedup` returned, recording how to undo it in *unwrites*.

        Each undo is recorded as soon as its write succeeds, since a backing mapping may reject a write.
        """
        fwdm, invm = self._fwdm, self._invm
        dupkey, dupval = oldval is not MISSING, oldkey is not MISSING
        # Adopt the contained objects, as a dict keeps the key it has, so that both backing mappings hold the same ones.
        if dupkey:
            newkey = invm[oldval]
        if dupval:
            newval = fwdm[oldkey]
        # Delete before writing, so that undoing deletes the new entries before restoring old ones equal to them.
        if dupval:
            del fwdm[oldkey]
            if unwrites is not None:
                unwrites.append((fwdm.__setitem__, oldkey, newval))
        if dupkey:
            del invm[oldval]
            if unwrites is not None:
                unwrites.append((invm.__setitem__, oldval, newkey))
        fwdm[newkey] = newval
        if unwrites is not None:
            unwrites.append((fwdm.__setitem__, newkey, oldval) if dupkey else (fwdm.__delitem__, newkey))
        invm[newval] = newkey
        if unwrites is not None:
            unwrites.append((invm.__setitem__, newval, oldkey) if dupval else (invm.__delitem__, newval))

    def _update(
        self,
        arg: MapOrItems[KT, VT],
        kw: Mapping[str, VT] = MappingProxyType({}),
        *,
        rollback: bool = True,
        on_dup: OnDup | None = None,
    ) -> None:
        """Update from *arg* and *kw* in a single pass. Pass rollback=False only for an instance discarded on failure."""
        # Like dict, accept iterables with only the legacy __getitem__ protocol. For anything else, iter() raises.
        if not isinstance(arg, Iterable) and not hasattr(arg, 'keys'):
            iter(arg)
        if not arg and not kw:
            return
        if not self and not kw and isinstance(arg, BidictBase):
            try:
                self._init_from(arg)
            except BaseException:
                if rollback:
                    self._init_from(())
                raise
            # Our backing mappings may judge some of arg's items equal. If so, start over, checking each item.
            if len(self._fwdm) == len(self._invm) == len(arg):
                return
            self._init_from(())
        # Our own inverse shares the backing mappings written below, so snapshot its items.
        if type(arg) is self._inv_cls and t.cast('BidictBase[KT, VT]', arg)._fwdm is self._invm:
            arg = list(iteritems(arg))
        if on_dup is None:
            on_dup = self.on_dup
        dedup, write = self._dedup, self._write
        unwrites: Unwrites | None = [] if rollback else None
        try:
            for key, val in iteritems(arg, **kw):
                old = dedup(key, val, on_dup)
                if old is not None:
                    write(key, val, *old, unwrites=unwrites)
        except BaseException:
            _undo(unwrites)
            raise

    def __copy__(self) -> t.Self:
        return self.copy()

    def copy(self) -> t.Self:
        return self._from_other(self)

    @classmethod
    def _from_other(cls, other: MapOrItems[KT, VT]) -> t.Self:
        inst = cls()
        inst._init_from(other)
        return inst

    def _init_from(self, other: MapOrItems[KT, VT]) -> None:
        """Replace all items with those of *other*, which must be free of duplication."""
        self._fwdm.clear()
        self._invm.clear()
        self._fwdm.update(other)
        self._invm.update(other.inverse if isinstance(other, BidictBase) else inverted(self._fwdm))

    def __or__(self, other: Mapping[KT, VT]) -> t.Self:
        if not isinstance(other, Mapping):
            return NotImplemented
        new = self.copy()
        new._update(other, rollback=False)
        return new

    def __ror__(self, other: Mapping[KT, VT]) -> t.Self:
        if not isinstance(other, Mapping):
            return NotImplemented
        new = self.__class__(other)
        new._update(self, rollback=False)
        return new

    @override
    def __len__(self) -> int:
        return len(self._fwdm)

    @override
    def __iter__(self) -> Iterator[KT]:
        return iter(self._fwdm)

    @override
    def __getitem__(self, key: KT) -> VT:
        return self._fwdm[key]

    @override
    def __reduce__(self) -> tuple[t.Any, ...]:
        return self.__class__._from_other, (dict(self),)


def _undo(unwrites: Unwrites | None) -> None:
    for fn, *args in reversed(unwrites or ()):
        fn(*args)


def _fwdm_reversed(self: BidictBase[KT, t.Any]) -> Iterator[KT]:
    return reversed(t.cast('Reversible[KT]', self._fwdm))


BidictBase._init_class()
