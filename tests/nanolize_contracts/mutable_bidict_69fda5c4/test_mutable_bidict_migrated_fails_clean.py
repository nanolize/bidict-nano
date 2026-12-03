"""Original test that a bulk update with a bad last item fails clean, against the public interface.

The parameters of the original that need a subclass with private backing-mapping
attributes are left out; bidict and OrderedBidict are kept, with update() and every OnDup.
"""

from __future__ import annotations

import typing as t
from functools import partial
from itertools import product
from itertools import starmap

import pytest
from typing_extensions import override

from bidict import OnDup
from bidict import OnDupAction
from bidict import OrderedBidict
from bidict import bidict


mutable_bidict_types: tuple[t.Any, ...] = (bidict, OrderedBidict)
on_dups = tuple(starmap(OnDup, product(OnDupAction, repeat=2)))


class HashFailed(Exception):
    """The exception that HashFails raises by default."""


class HashFails:
    """Hashes by identity, except for the calls that fail_after() selects, which raise *exc*."""

    def __init__(self, exc: type[BaseException] = HashFailed) -> None:
        self.exc = exc
        self.stop()

    def fail_after(self, n: int = 0) -> HashFails:
        """From now on, every __hash__ call after the next *n* raises."""
        self.calls, self.fails = 0, lambda call: call > n
        return self

    def stop(self) -> None:
        """Hash normally again."""
        self.calls, self.fails = 0, lambda _: False

    @override
    def __hash__(self) -> int:
        self.calls += 1
        if self.fails(self.calls):
            raise self.exc
        return object.__hash__(self)


bomb = HashFails().fail_after()

BAD_ITEMS: tuple[tuple[type[BaseException], t.Any], ...] = (
    (HashFailed, (bomb, 0)),  # hashing the key raises
    (HashFailed, (0, bomb)),  # hashing the value raises
    (KeyboardInterrupt, (HashFails(KeyboardInterrupt).fail_after(), 0)),  # not an Exception
    (TypeError, (['unhashable'], 0)),
    (ValueError, (1, 2, 'bad len')),
)


def assert_update_fails_clean(
    bi: t.Any,
    updates: t.Any,
    exc_t: type[BaseException] | tuple[type[BaseException], ...],
    on_dup: OnDup | None = None,
) -> None:
    """Check that a bulk update that raises *exc_t* leaves *bi* exactly as it was.

    Exercises update() (i.e. bi's own on_dup) when *on_dup* is None, else putall().
    """
    before = bi.copy()
    do_update = partial(bi.update, updates) if on_dup is None else partial(bi.putall, updates, on_dup)
    with pytest.raises(exc_t):
        do_update()
    assert bi.equals_order_sensitive(before)
    assert bi.inv.equals_order_sensitive(before.inv)


@pytest.mark.parametrize(('bi_t', 'on_dup'), list(product(mutable_bidict_types, (None, *on_dups))))
def test_update_with_bad_last_item_fails_clean(bi_t: t.Any, on_dup: OnDup | None) -> None:
    bi = bi_t({
        0: 0,
        1: 1,
        2: 2,
    })
    for b in (bi, bi.inv):
        for exc, bad in BAD_ITEMS:
            # The items before the bad one are all new, so the update fails for the
            # bad item's reason regardless of the on_dup.
            updates = [(3, 3), (4, 4), bad]
            assert_update_fails_clean(b, updates, exc, on_dup)
