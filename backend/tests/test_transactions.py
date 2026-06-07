"""
test_transactions.py
Unit tests for Transaction, Mempool, and WalletManager.
Run with: pytest backend/tests/test_transactions.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from backend.transaction import Transaction, Mempool
from backend.wallet import Wallet, WalletManager


# ─────────────────────────────────────────────
# Transaction Tests
# ─────────────────────────────────────────────

class TestTransaction:

    def test_transaction_has_all_fields(self):
        tx = Transaction(sender="alice", receiver="bob", amount=10.0)
        assert hasattr(tx, "tx_id")
        assert hasattr(tx, "sender")
        assert hasattr(tx, "receiver")
        assert hasattr(tx, "amount")
        assert hasattr(tx, "timestamp")

    def test_tx_id_is_16_chars(self):
        tx = Transaction(sender="alice", receiver="bob", amount=5.0)
        assert len(tx.tx_id) == 16

    def test_amount_is_rounded(self):
        tx = Transaction(sender="alice", receiver="bob", amount=3.123456789)
        assert tx.amount == round(3.123456789, 4)

    def test_two_transactions_have_different_ids(self):
        tx1 = Transaction(sender="alice", receiver="bob", amount=10)
        tx2 = Transaction(sender="alice", receiver="bob", amount=10)
        assert tx1.tx_id != tx2.tx_id

    def test_serialization_roundtrip(self):
        tx = Transaction(sender="alice", receiver="bob", amount=7.5)
        restored = Transaction.from_dict(tx.to_dict())
        assert restored.tx_id == tx.tx_id
        assert restored.sender == tx.sender
        assert restored.receiver == tx.receiver
        assert restored.amount == tx.amount


# ─────────────────────────────────────────────
# Mempool Tests
# ─────────────────────────────────────────────

class TestMempool:

    def test_empty_on_creation(self):
        mp = Mempool()
        assert mp.is_empty()
        assert mp.size() == 0

    def test_add_transaction(self):
        mp = Mempool()
        tx = Transaction(sender="alice", receiver="bob", amount=5.0)
        mp.add(tx)
        assert mp.size() == 1
        assert not mp.is_empty()

    def test_get_pending_returns_dicts(self):
        mp = Mempool()
        tx = Transaction(sender="alice", receiver="bob", amount=5.0)
        mp.add(tx)
        pending = mp.get_pending()
        assert isinstance(pending, list)
        assert isinstance(pending[0], dict)
        assert pending[0]["tx_id"] == tx.tx_id

    def test_clear_empties_mempool(self):
        mp = Mempool()
        for _ in range(5):
            mp.add(Transaction("a", "b", 1.0))
        mp.clear()
        assert mp.is_empty()

    def test_get_pending_is_copy(self):
        """Mutating the returned list should not affect the mempool."""
        mp = Mempool()
        mp.add(Transaction("a", "b", 1.0))
        pending = mp.get_pending()
        pending.clear()
        assert mp.size() == 1


# ─────────────────────────────────────────────
# Wallet Tests
# ─────────────────────────────────────────────

class TestWallet:

    def test_wallet_has_40_char_address(self):
        w = Wallet(label="Alice")
        assert len(w.address) == 40

    def test_wallet_address_is_hex(self):
        w = Wallet(label="Alice")
        assert all(c in "0123456789abcdef" for c in w.address)

    def test_two_wallets_have_different_addresses(self):
        w1 = Wallet(label="Alice")
        w2 = Wallet(label="Bob")
        assert w1.address != w2.address

    def test_serialization_roundtrip(self):
        w = Wallet(label="TestUser")
        restored = Wallet.from_dict(w.to_dict())
        assert restored.address == w.address
        assert restored.label == w.label
        assert restored.private_key == w.private_key


class TestWalletManager:

    def test_create_wallet(self):
        wm = WalletManager()
        w = wm.create_wallet("Alice")
        assert w is not None
        assert wm.get_wallet(w.address) is not None

    def test_starting_balance(self):
        wm = WalletManager()
        w = wm.create_wallet("Alice")
        balance = wm.compute_balance(w.address, [])
        assert balance == Wallet.STARTING_BALANCE

    def test_balance_increases_on_receive(self):
        wm = WalletManager()
        alice = wm.create_wallet("Alice")
        fake_chain = [{
            "transactions": [
                {"sender": "SYSTEM", "receiver": alice.address, "amount": 50}
            ]
        }]
        balance = wm.compute_balance(alice.address, fake_chain)
        assert balance == Wallet.STARTING_BALANCE + 50

    def test_balance_decreases_on_send(self):
        wm = WalletManager()
        alice = wm.create_wallet("Alice")
        bob = wm.create_wallet("Bob")
        fake_chain = [{
            "transactions": [
                {"sender": alice.address, "receiver": bob.address, "amount": 30}
            ]
        }]
        alice_balance = wm.compute_balance(alice.address, fake_chain)
        assert alice_balance == Wallet.STARTING_BALANCE - 30
