"""The exception classes themselves: how they derive from each other, and what an instance holds."""

from __future__ import annotations

import pickle

import pytest

from bidict import BidictException
from bidict import DuplicationError
from bidict import KeyAndValueDuplicationError
from bidict import KeyDuplicationError
from bidict import ValueDuplicationError


ALL_CLASSES = (
    BidictException,
    DuplicationError,
    KeyDuplicationError,
    ValueDuplicationError,
    KeyAndValueDuplicationError,
)


def handled_by(exc: BidictException, handler: type[Exception]) -> bool:
    """Whether an ``except handler:`` clause catches *exc* when it is raised."""
    try:
        raise exc
    except handler:
        return True
    except BidictException:
        return False


def test_bases_of_each_class() -> None:
    assert BidictException.__bases__ == (Exception,)
    assert DuplicationError.__bases__ == (BidictException,)
    assert KeyDuplicationError.__bases__ == (DuplicationError,)
    assert ValueDuplicationError.__bases__ == (DuplicationError,)
    assert KeyAndValueDuplicationError.__bases__ == (KeyDuplicationError, ValueDuplicationError)


def test_method_resolution_order_of_the_combined_error() -> None:
    assert KeyAndValueDuplicationError.__mro__ == (
        KeyAndValueDuplicationError,
        KeyDuplicationError,
        ValueDuplicationError,
        DuplicationError,
        BidictException,
        Exception,
        BaseException,
        object,
    )


def test_key_and_value_errors_are_siblings_not_subclasses_of_each_other() -> None:
    assert not issubclass(KeyDuplicationError, ValueDuplicationError)
    assert not issubclass(ValueDuplicationError, KeyDuplicationError)
    assert not issubclass(KeyDuplicationError, KeyAndValueDuplicationError)
    assert not issubclass(ValueDuplicationError, KeyAndValueDuplicationError)
    assert not issubclass(DuplicationError, KeyDuplicationError)
    assert not issubclass(BidictException, DuplicationError)


@pytest.mark.parametrize('exc_t', ALL_CLASSES)
def test_no_class_is_a_builtin_lookup_or_value_error(exc_t: type[BidictException]) -> None:
    # A duplication error is no KeyError or ValueError: `except KeyError` around a write
    # must not swallow it.
    for builtin in (LookupError, KeyError, ValueError, TypeError, RuntimeError, AssertionError):
        assert not issubclass(exc_t, builtin)
    assert issubclass(exc_t, Exception)


def test_names_and_module_of_each_class() -> None:
    names = [exc_t.__name__ for exc_t in ALL_CLASSES]
    assert names == [
        'BidictException',
        'DuplicationError',
        'KeyDuplicationError',
        'ValueDuplicationError',
        'KeyAndValueDuplicationError',
    ]
    assert [exc_t.__qualname__ for exc_t in ALL_CLASSES] == names
    # The classes present themselves as members of the top-level package.
    assert [exc_t.__module__ for exc_t in ALL_CLASSES] == ['bidict'] * 5
    assert repr(KeyDuplicationError) == "<class 'bidict.KeyDuplicationError'>"


@pytest.mark.parametrize('exc_t', ALL_CLASSES)
def test_instance_without_arguments(exc_t: type[BidictException]) -> None:
    exc = exc_t()
    assert exc.args == ()
    assert str(exc) == ''
    assert repr(exc) == f'{exc_t.__name__}()'


@pytest.mark.parametrize('exc_t', ALL_CLASSES)
def test_instance_with_one_argument(exc_t: type[BidictException]) -> None:
    exc = exc_t('one')
    assert exc.args == ('one',)
    assert str(exc) == 'one'
    assert repr(exc) == f"{exc_t.__name__}('one')"


@pytest.mark.parametrize('exc_t', ALL_CLASSES)
def test_instance_with_two_arguments(exc_t: type[BidictException]) -> None:
    exc = exc_t(1, 'b')
    assert exc.args == (1, 'b')
    assert str(exc) == "(1, 'b')"
    assert repr(exc) == f"{exc_t.__name__}(1, 'b')"


def test_instance_checks_follow_the_hierarchy() -> None:
    key_exc = KeyDuplicationError(1)
    val_exc = ValueDuplicationError('a')
    both_exc = KeyAndValueDuplicationError(1, 'a')
    assert isinstance(key_exc, DuplicationError)
    assert isinstance(key_exc, BidictException)
    assert not isinstance(key_exc, ValueDuplicationError)
    assert isinstance(val_exc, DuplicationError)
    assert isinstance(val_exc, BidictException)
    assert not isinstance(val_exc, KeyDuplicationError)
    assert isinstance(both_exc, KeyDuplicationError)
    assert isinstance(both_exc, ValueDuplicationError)
    assert isinstance(both_exc, DuplicationError)
    assert isinstance(both_exc, BidictException)
    assert not isinstance(DuplicationError(), KeyDuplicationError)
    assert not isinstance(BidictException(), DuplicationError)


@pytest.mark.parametrize(
    ('raised', 'caught_by', 'not_caught_by'),
    [
        (BidictException, (BidictException, Exception), (DuplicationError,)),
        (DuplicationError, (DuplicationError, BidictException), (KeyDuplicationError, ValueDuplicationError)),
        (KeyDuplicationError, (KeyDuplicationError, DuplicationError), (ValueDuplicationError,)),
        (ValueDuplicationError, (ValueDuplicationError, DuplicationError), (KeyDuplicationError,)),
        (
            KeyAndValueDuplicationError,
            (KeyAndValueDuplicationError, KeyDuplicationError, ValueDuplicationError, DuplicationError),
            (KeyError, ValueError),
        ),
    ],
)
def test_except_clauses_catch_by_hierarchy(
    raised: type[BidictException],
    caught_by: tuple[type[Exception], ...],
    not_caught_by: tuple[type[Exception], ...],
) -> None:
    for handler in caught_by:
        assert handled_by(raised('x'), handler)
    for handler in not_caught_by:
        assert not handled_by(raised('x'), handler)


@pytest.mark.parametrize('exc_t', ALL_CLASSES)
def test_pickle_round_trip_keeps_class_and_arguments(exc_t: type[BidictException]) -> None:
    exc = exc_t(1, 'b')
    for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
        loaded = pickle.loads(pickle.dumps(exc, protocol))
        assert isinstance(loaded, exc_t)
        assert type(loaded).__name__ == exc_t.__name__
        assert loaded.args == (1, 'b')
