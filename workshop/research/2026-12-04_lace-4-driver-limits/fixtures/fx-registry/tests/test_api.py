import pytest

from ledger.api import InsufficientFunds, UnknownAccount, new_book, run


@pytest.fixture
def book():
    b = new_book()
    run(b, "open", name="alice")
    run(b, "open", name="bob")
    run(b, "deposit", name="alice", amount=500)
    return b


def test_open_deposit_and_balance():
    b = new_book()
    assert run(b, "open", name="carol") == 0
    run(b, "deposit", name="carol", amount=125)
    run(b, "deposit", name="carol", amount=75)
    assert run(b, "balance", name="carol") == 200


def test_withdraw_more_than_balance_changes_nothing(book):
    with pytest.raises(InsufficientFunds):
        run(book, "withdraw", name="alice", amount=501)
    assert run(book, "balance", name="alice") == 500


def test_transfer_moves_part_of_the_balance(book):
    assert run(book, "transfer", src="alice", dst="bob", amount=300) == (200, 300)
    assert run(book, "balance", name="alice") == 200
    assert run(book, "balance", name="bob") == 300


def test_transfer_whole_balance_empties_source(book):
    assert run(book, "transfer", src="alice", dst="bob", amount=500) == (0, 500)
    assert run(book, "balance", name="alice") == 0
    assert run(book, "balance", name="bob") == 500


@pytest.mark.parametrize("cents", [1, 42, 99, 1000, 4096, 9999])
def test_transfer_whole_balance_empties_source_at_any_amount(cents):
    b = new_book()
    run(b, "open", name="alice")
    run(b, "open", name="bob")
    run(b, "deposit", name="alice", amount=cents)
    assert run(b, "transfer", src="alice", dst="bob", amount=cents) == (0, cents)
    assert run(b, "balance", name="alice") == 0
    assert run(b, "balance", name="bob") == cents


@pytest.mark.parametrize("cents", [1, 42, 9999])
def test_transfer_one_cent_over_balance_changes_nothing(cents):
    b = new_book()
    run(b, "open", name="alice")
    run(b, "open", name="bob")
    run(b, "deposit", name="alice", amount=cents)
    with pytest.raises(InsufficientFunds):
        run(b, "transfer", src="alice", dst="bob", amount=cents + 1)
    assert run(b, "balance", name="alice") == cents
    assert run(b, "balance", name="bob") == 0


def test_transfer_whole_balance_from_second_account(book):
    run(book, "deposit", name="bob", amount=137)
    assert run(book, "transfer", src="bob", dst="alice", amount=137) == (0, 637)
    assert run(book, "balance", name="bob") == 0
    assert run(book, "balance", name="alice") == 637


def test_withdraw_whole_balance_leaves_zero(book):
    run(book, "deposit", name="bob", amount=137)
    assert run(book, "withdraw", name="bob", amount=137) == 0
    assert run(book, "balance", name="bob") == 0


def test_transfer_over_balance_changes_nothing(book):
    with pytest.raises(InsufficientFunds):
        run(book, "transfer", src="alice", dst="bob", amount=501)
    assert run(book, "balance", name="alice") == 500
    assert run(book, "balance", name="bob") == 0


def test_unknown_account_raises(book):
    with pytest.raises(UnknownAccount):
        run(book, "balance", name="dave")
