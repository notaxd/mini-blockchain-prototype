"""
wallet.py
Wallet address generation and balance management.
Each wallet has a unique address derived from a SHA-256 hash of a random seed.
"""

import hashlib
import os
import json


class Wallet:
    """
    Represents a blockchain wallet with a unique address and coin balance.

    In a real blockchain, wallets use asymmetric cryptography (public/private key pairs).
    For this prototype, we simulate addresses using SHA-256 hashes of random seeds,
    which still demonstrates the address generation concept clearly.

    Attributes:
        address      (str)   : Unique 40-character hex wallet address.
        label        (str)   : Human-readable name (e.g., "Alice").
        private_key  (str)   : Simulated private key (random seed hex, kept secret).
    """

    STARTING_BALANCE = 100.0  # Every new wallet starts with 100 coins

    def __init__(self, label: str = "Wallet"):
        self.label = label
        self.private_key = os.urandom(32).hex()          # 64-char random hex seed
        self.address = self._generate_address(self.private_key)

    @staticmethod
    def _generate_address(private_key: str) -> str:
        """Derive a wallet address by double-hashing the private key (like Bitcoin)."""
        first_hash = hashlib.sha256(private_key.encode()).hexdigest()
        second_hash = hashlib.sha256(first_hash.encode()).hexdigest()
        return second_hash[:40]  # Use first 40 chars as the address

    def to_dict(self) -> dict:
        """Serialize wallet to dictionary (private key is included for local demo only)."""
        return {
            "address": self.address,
            "label": self.label,
            "private_key": self.private_key,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Wallet":
        """Restore a Wallet from a serialized dictionary."""
        w = cls.__new__(cls)
        w.address = data["address"]
        w.label = data["label"]
        w.private_key = data["private_key"]
        return w

    def __repr__(self):
        return f"<Wallet '{self.label}' @ {self.address[:12]}...>"


class WalletManager:
    """
    Manages all wallets and calculates balances by scanning the blockchain.

    Balances are NOT stored directly — they are always computed from the
    full transaction history (like Bitcoin's UTXO model simplified).
    """

    def __init__(self):
        self._wallets: dict[str, Wallet] = {}  # address → Wallet

    def create_wallet(self, label: str = "Wallet") -> Wallet:
        """Create a new wallet, register it, and return it."""
        wallet = Wallet(label=label)
        self._wallets[wallet.address] = wallet
        return wallet

    def get_wallet(self, address: str) -> Wallet | None:
        """Return a wallet by its address, or None if not found."""
        return self._wallets.get(address)

    def all_wallets(self) -> list[dict]:
        """Return all wallets as a list of dicts."""
        return [w.to_dict() for w in self._wallets.values()]

    def compute_balance(self, address: str, chain: list) -> float:
        """
        Compute the current balance of a wallet address by scanning every
        transaction in every block on the chain.

        Starting balance = STARTING_BALANCE (100 coins).
        Each incoming transaction adds to balance.
        Each outgoing transaction subtracts from balance.
        """
        balance = Wallet.STARTING_BALANCE

        for block in chain:
            for tx in block.get("transactions", []):
                if tx["receiver"] == address:
                    balance += tx["amount"]
                if tx["sender"] == address:
                    balance -= tx["amount"]

        return round(balance, 4)

    def to_dict(self) -> dict:
        """Serialize all wallets for persistence."""
        return {addr: w.to_dict() for addr, w in self._wallets.items()}

    def load_from_dict(self, data: dict):
        """Restore wallet manager state from a serialized dictionary."""
        self._wallets = {addr: Wallet.from_dict(w) for addr, w in data.items()}
