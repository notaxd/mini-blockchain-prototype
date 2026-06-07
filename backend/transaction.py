"""
transaction.py
Transaction model and Mempool (pending transaction queue).
"""

import hashlib
import uuid
from datetime import datetime, timezone


class Transaction:
    """
    Represents a single transfer of value between two wallet addresses.

    Attributes:
        tx_id    (str)   : Unique transaction ID (UUID-based SHA-256 hash).
        sender   (str)   : Wallet address of the sender ("SYSTEM" for rewards).
        receiver (str)   : Wallet address of the recipient.
        amount   (float) : Amount of coins transferred.
        timestamp(str)   : ISO-format creation time.
    """

    SYSTEM_ADDRESS = "SYSTEM"  # Used for mining rewards / coinbase transactions

    def __init__(self, sender: str, receiver: str, amount: float):
        self.tx_id = self._generate_id(sender, receiver, amount)
        self.sender = sender
        self.receiver = receiver
        self.amount = round(float(amount), 4)
        self.timestamp = datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _generate_id(sender: str, receiver: str, amount: float) -> str:
        """Generate a unique transaction ID by hashing sender+receiver+amount+uuid."""
        raw = f"{sender}{receiver}{amount}{uuid.uuid4()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_dict(self) -> dict:
        """Serialize transaction to a JSON-compatible dictionary."""
        return {
            "tx_id": self.tx_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "amount": self.amount,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        """Deserialize a transaction from a dictionary."""
        tx = cls(
            sender=data["sender"],
            receiver=data["receiver"],
            amount=data["amount"],
        )
        tx.tx_id = data["tx_id"]
        tx.timestamp = data["timestamp"]
        return tx

    def __repr__(self):
        return f"<TX {self.tx_id}: {self.sender[:8]}... → {self.receiver[:8]}... | {self.amount} coins>"


class Mempool:
    """
    A queue of pending (unconfirmed) transactions waiting to be mined into a block.
    """

    def __init__(self):
        self._pending: list[dict] = []

    def add(self, tx: Transaction):
        """Add a transaction to the pending pool."""
        self._pending.append(tx.to_dict())

    def get_pending(self) -> list[dict]:
        """Return a copy of all pending transactions."""
        return list(self._pending)

    def clear(self):
        """Remove all transactions after they have been mined into a block."""
        self._pending.clear()

    def size(self) -> int:
        """Return the number of pending transactions."""
        return len(self._pending)

    def is_empty(self) -> bool:
        return len(self._pending) == 0
