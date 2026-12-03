"""move_to_end() of a missing key, putall() against repeated put(), and pickling of a reordered OrderedBidict.

These stand for tests of tests/test_bidict.py, with the inputs and expected values they have there.
"""

from __future__ import annotations

import pickle
import typing as t
from itertools import product
from itertools import starmap

import pytest

from bidict import DuplicationError
from bidict import MutableBidict
from bidict import OnDup
from bidict import OnDupAction
from bidict import OrderedBidict
from bidict import bidict


on_dups = tuple(starmap(OnDup, product(OnDupAction, repeat=2)))


def test_move_to_end_missing_key() -> None:
    bi: OrderedBidict[t.Any, t.Any] = OrderedBidict()
    with pytest.raises(KeyError):
        bi.move_to_end('foo')


def assert_putall_matches_bulk_put(bi: MutableBidict[int, int], new_items: list[tuple[int, int]], on_dup: OnDup) -> None:
    before = bi.copy()
    tmp = bi.copy()
    checkexc = None
    expectexc = None
    try:
        for key, val in new_items:
            tmp.put(key, val, on_dup)
    except DuplicationError as exc:
        expectexc = type(exc)
        tmp = before  # Since bulk updates fail clean, expect no changes (i.e. revert to before).
    try:
        bi.putall(new_items, on_dup)
    except DuplicationError as exc:
        checkexc = type(exc)
    assert checkexc == expectexc
    assert bi == tmp
    assert bi.inv == tmp.inv
    # == is order-insensitive. (Only ordered bidicts promise to restore their order after a failed update.)
    if isinstance(bi, OrderedBidict):
        assert bi.equals_order_sensitive(tmp)
        assert bi.inv.equals_order_sensitive(tmp.inv)


@pytest.mark.parametrize(('bi_t', 'on_dup'), list(product((bidict, OrderedBidict), on_dups)))
def test_putall_matches_bulk_put(bi_t: type[MutableBidict[int, int]], on_dup: OnDup) -> None:
    for k1, v1, k2, v2 in product(range(4), repeat=4):
        for inv in False, True:
            # Start each case from the same state, so that each case reaches the branch it targets
            # (e.g. overwriting one key with a new value), rather than whatever earlier cases left behind.
            bi = bi_t({0: 0, 1: 1})
            assert_putall_matches_bulk_put(bi.inv if inv else bi, [(k1, v1), (k2, v2)], on_dup)


def test_pickle_orderedbi_whose_order_disagrees_with_fwdm() -> None:
    """An OrderedBidict whose order is not the order its items were last written in should pickle with its order."""
    ob = OrderedBidict({0: 1, 2: 3})
    # Replace the first item's key through the inverse: the item keeps its place.
    ob.inv[1] = 4
    assert list(ob.items()) == [(4, 1), (2, 3)]
    # Now check that its order is preserved after pickling and unpickling:
    roundtripped = pickle.loads(pickle.dumps(ob))
    assert list(roundtripped.items()) == [(4, 1), (2, 3)]
    assert roundtripped.equals_order_sensitive(ob)
