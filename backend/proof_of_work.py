"""
proof_of_work.py
Proof-of-Work (PoW) mining algorithm using SHA-256.

The miner must find a nonce value such that the block's hash starts with
a specific number of leading zeros (determined by `difficulty`).
This is computationally expensive to find but trivial to verify.
"""

import time
from backend.blockchain import Block


def mine_block(block: Block, difficulty: int) -> dict:
    """
    Perform Proof-of-Work mining on the given block.

    Increments block.nonce until block.hash starts with `difficulty` leading zeros.
    Updates block.hash in-place on each nonce attempt.

    Args:
        block      (Block) : The block to mine (nonce and hash will be updated).
        difficulty (int)   : Number of leading zero characters required in the hash.

    Returns:
        dict: Mining result containing:
            - nonce         (int)   : The winning nonce value.
            - hash          (str)   : The final valid hash.
            - attempts      (int)   : Total nonces tried.
            - elapsed_sec   (float) : Time taken in seconds.
            - hash_rate     (float) : Approximate hashes per second.
    """
    target = "0" * difficulty
    block.nonce = 0
    start_time = time.time()

    while not block.hash.startswith(target):
        block.nonce += 1
        block.hash = block.calculate_hash()

    elapsed = round(time.time() - start_time, 4)
    hash_rate = round(block.nonce / elapsed, 2) if elapsed > 0 else 0

    return {
        "nonce": block.nonce,
        "hash": block.hash,
        "attempts": block.nonce,
        "elapsed_sec": elapsed,
        "hash_rate": hash_rate,
    }
