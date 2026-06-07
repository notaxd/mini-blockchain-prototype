"""
blockchain.py
Core blockchain data structures: Block and Blockchain classes.
"""

import hashlib
import json
from datetime import datetime, timezone


class Block:
    """
    Represents a single block in the blockchain.

    Attributes:
        index        (int)  : Position of this block in the chain.
        timestamp    (str)  : ISO-format creation time.
        transactions (list) : List of transaction dicts included in this block.
        nonce        (int)  : The proof-of-work nonce found during mining.
        previous_hash(str)  : SHA-256 hash of the previous block.
        hash         (str)  : SHA-256 hash of this block's contents.
    """

    def __init__(self, index: int, transactions: list, previous_hash: str, nonce: int = 0):
        self.index = index
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.transactions = transactions
        self.nonce = nonce
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        """Compute SHA-256 hash of all block fields combined."""
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "nonce": self.nonce,
            "previous_hash": self.previous_hash,
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()

    def to_dict(self) -> dict:
        """Serialize block to a JSON-compatible dictionary."""
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "nonce": self.nonce,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Block":
        """Deserialize a block from a dictionary (used when loading from storage)."""
        block = cls(
            index=data["index"],
            transactions=data["transactions"],
            previous_hash=data["previous_hash"],
            nonce=data["nonce"],
        )
        block.timestamp = data["timestamp"]
        block.hash = data["hash"]
        return block


class Blockchain:
    """
    Represents the full blockchain: an ordered, linked list of Blocks.

    Attributes:
        chain       (list[Block]) : The list of all blocks.
        difficulty  (int)         : Number of leading zeros required for PoW.
    """

    GENESIS_HASH = "0" * 64  # Standard placeholder for the genesis block

    def __init__(self, difficulty: int = 5):
        self.difficulty = difficulty
        self.chain: list[Block] = []
        self._create_genesis_block()

    def _create_genesis_block(self):
        """Create and append the very first block (index=0) to the chain."""
        genesis = Block(
            index=0,
            transactions=[],
            previous_hash=self.GENESIS_HASH,
            nonce=0,
        )
        genesis.timestamp = "2024-01-01T00:00:00.000000"
        genesis.hash = genesis.calculate_hash()
        self.chain.append(genesis)

    @property
    def last_block(self) -> Block:
        """Return the most recently added block."""
        return self.chain[-1]

    def add_block(self, block: Block):
        """Append a fully-mined block to the chain."""
        self.chain.append(block)

    def validate_chain(self) -> tuple[bool, str]:
        """
        Iterate through every block and verify:
          1. The stored hash matches a fresh recalculation of the block's data.
          2. The block's previous_hash matches the actual hash of the preceding block.

        Returns:
            (True, "Chain is valid") if everything checks out.
            (False, reason)          if any inconsistency is found.
        """
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # Re-compute hash and compare
            recalculated = current.calculate_hash()
            if current.hash != recalculated:
                return False, (
                    f"Block {current.index} has been tampered! "
                    f"Stored hash does not match recalculated hash."
                )

            # Check chain linkage
            if current.previous_hash != previous.hash:
                return False, (
                    f"Block {current.index} is not properly linked to Block {previous.index}. "
                    f"previous_hash mismatch."
                )

        return True, "Chain is valid. All blocks are intact and properly linked."

    def to_dict(self) -> dict:
        """Serialize the full blockchain to a JSON-compatible dictionary."""
        return {
            "difficulty": self.difficulty,
            "length": len(self.chain),
            "chain": [block.to_dict() for block in self.chain],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Blockchain":
        """Restore a Blockchain instance from a serialized dictionary."""
        bc = cls.__new__(cls)
        bc.difficulty = data.get("difficulty", 5)
        bc.chain = [Block.from_dict(b) for b in data["chain"]]
        return bc
