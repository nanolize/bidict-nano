"""Original tests rewritten against the public interface.

Of test_putall_own_inverse the parameters that need a subclass with private backing-mapping
attributes are left out; bidict and OrderedBidict are kept, with every OnDup. Of
test_user_provided_reversed_is_honored_and_inherited the subclass with such attributes is left out.
"""

from __future__ import annotations

import typing as t
from collections.abc import Callable
from collections.abc import Reversible
from functools import partial
from itertools import product
from itertools import starmap

import pytest
from typing_extensions import override

from bidict import DuplicationError
from bidict import OnDup
from bidict import OnDupAction
from bidict import OrderedBidict
from bidict import bidict


mutable_bidict_types: tuple[t.Any, ...] = (bidict, OrderedBidict)
on_dups = tuple(starmap(OnDup, product(OnDupAction, repeat=2)))


def assert_calls_match(call1: Callable[..., t.Any], call2: Callable[..., t.Any]) -> None:
    results: dict[t.Any, t.Any] = {call1: None, call2: None}
    for call in results:
        try:
            results[call] = call()
        except Exception as exc:  # ruff: ignore[blind-except]
            results[call] = exc.__class__
    assert results[call1] == results[call2]


@pytest.mark.parametrize(('bi_t', 'on_dup'), list(product(mutable_bidict_types, on_dups)))
def test_putall_own_inverse(bi_t: t.Any, on_dup: OnDup) -> None:
    """Updating from our own inverse must behave like updating from a snapshot of it, as b | b.inv does."""
    for init, inv in product(({0: 1, 2: 3}, {0: 1, 1: 2}), (False, True)):
        bi = bi_t(init)
        b = bi.inv if inv else bi
        expect = b.copy()
        assert_calls_match(
            partial(expect.putall, list(b.inv.items()), on_dup),
            partial(b.putall, b.inv, on_dup),
        )
        assert b.equals_order_sensitive(expect)
        assert b.inv.equals_order_sensitive(expect.inv)
        # b |= b.inv must agree with b = b | b.inv, as x |= y and x = x | y always do for a dict.
        bi = bi_t(init)
        b = bi.inv if inv else bi
        try:
            expect = b | b.inv
        except DuplicationError:
            expect = b.copy()
        assert_calls_match(partial(b.__or__, b.inv), partial(b.__ior__, b.inv))
        assert b.equals_order_sensitive(expect)
        assert b.inv.equals_order_sensitive(expect.inv)


def test_user_provided_reversed_is_honored_and_inherited() -> None:
    """A __reversed__ that a user provided is never clobbered, and subclasses inherit it."""

    class CustomReversed(bidict[t.Any, t.Any]):
        @override
        def __reversed__(self) -> t.Any:
            return iter(['custom'])

    class Assigned(bidict[t.Any, t.Any]):
        pass

    provided: t.Any = CustomReversed.__reversed__
    Assigned.__reversed__ = provided  # after the class was created

    class SubAssigned(Assigned):
        pass

    for bi_t in (CustomReversed, Assigned, SubAssigned):
        assert issubclass(bi_t, Reversible)
        assert list(reversed(bi_t())) == ['custom'], bi_t
