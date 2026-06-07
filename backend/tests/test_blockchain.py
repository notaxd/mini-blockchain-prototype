"""
test_blockchain.py
Unit tests for Block and Blockchain classes.
Run with: pytest backend/tests/test_blockchain.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from backend.blockchain import Block, Blockchain
from backend.proof_of_work import mine_block


# ─────────────────────────────────────────────
# Block Tests
# ─────────────────────────────────────────────

class TestBlock:

    def test_block_has_all_fields(self):
        block = Block(index=1, transactions=[], previous_hash="abc123")
        assert hasattr(block, "index")
        assert hasattr(block, "timestamp")
        assert hasattr(block, "transactions")
        assert hasattr(block, "nonce")
        assert hasattr(block, "previous_hash")
        assert hasattr(block, "hash")

    def test_hash_is_64_char_hex(self):
        block = Block(index=1, transactions=[], previous_hash="0" * 64)
        assert len(block.hash) == 64
        assert all(c in "0123456789abcdef" for c in block.hash)

    def test_hash_changes_when_data_changes(self):
        block = Block(index=1, transactions=[], previous_hash="abc")
        original_hash = block.hash
        block.transactions = [{"amount": 50}]
        new_hash = block.calculate_hash()
        assert original_hash != new_hash, "Hash must change when block data changes"

    def test_hash_is_deterministic(self):
        block = Block(index=1, transactions=[], previous_hash="abc")
        block.nonce = 42
        h1 = block.calculate_hash()
        h2 = block.calculate_hash()
        assert h1 == h2, "Same inputs must always produce the same hash"

    def test_serialization_roundtrip(self):
        block = Block(index=3, transactions=[{"amount": 10}], previous_hash="xyz")
        restored = Block.from_dict(block.to_dict())
        assert restored.index == block.index
        assert restored.hash == block.hash
        assert restored.previous_hash == block.previous_hash
        assert restored.transactions == block.transactions


# ─────────────────────────────────────────────
# Blockchain Tests
# ─────────────────────────────────────────────

class TestBlockchain:

    def test_genesis_block_exists(self):
        bc = Blockchain(difficulty=1)
        assert len(bc.chain) == 1
        assert bc.chain[0].index == 0

    def test_genesis_previous_hash(self):
        bc = Blockchain(difficulty=1)
        assert bc.chain[0].previous_hash == "0" * 64

    def test_add_block_increases_length(self):
        bc = Blockchain(difficulty=1)
        new_block = Block(index=1, transactions=[], previous_hash=bc.last_block.hash)
        mine_block(new_block, difficulty=1)
        bc.add_block(new_block)
        assert len(bc.chain) == 2

    def test_validate_chain_passes_for_valid_chain(self):
        bc = Blockchain(difficulty=1)
        for i in range(1, 4):
            b = Block(index=i, transactions=[], previous_hash=bc.last_block.hash)
            mine_block(b, difficulty=1)
            bc.add_block(b)
        valid, msg = bc.validate_chain()
        assert valid is True

    def test_validate_chain_fails_after_tamper(self):
        bc = Blockchain(difficulty=1)
        b = Block(index=1, transactions=[], previous_hash=bc.last_block.hash)
        mine_block(b, difficulty=1)
        bc.add_block(b)

        # Tamper the block without recalculating hash
        bc.chain[1].transactions = [{"TAMPERED": True}]

        valid, msg = bc.validate_chain()
        assert valid is False
        assert "tampered" in msg.lower()

    def test_serialization_roundtrip(self):
        bc = Blockchain(difficulty=1)
        b = Block(index=1, transactions=[{"x": 1}], previous_hash=bc.last_block.hash)
        mine_block(b, difficulty=1)
        bc.add_block(b)

        restored = Blockchain.from_dict(bc.to_dict())
        assert len(restored.chain) == len(bc.chain)
        assert restored.chain[-1].hash == bc.chain[-1].hash


# ─────────────────────────────────────────────
# Proof of Work Tests
# ─────────────────────────────────────────────

class TestProofOfWork:

    def test_mined_hash_starts_with_zeros(self):
        block = Block(index=1, transactions=[], previous_hash="abc")
        result = mine_block(block, difficulty=3)
        assert block.hash.startswith("000"), f"Hash should start with 000, got: {block.hash}"

    def test_mine_returns_stats(self):
        block = Block(index=1, transactions=[], previous_hash="abc")
        result = mine_block(block, difficulty=2)
        assert "nonce" in result
        assert "hash" in result
        assert "attempts" in result
        assert "elapsed_sec" in result
        assert result["attempts"] >= 1
