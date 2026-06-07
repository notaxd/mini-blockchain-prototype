"""
storage.py
Persist and restore the blockchain state and wallet registry to/from JSON files.
"""

import json
import os
from pathlib import Path

# Paths are relative to the project root (one level above backend/)
_BASE_DIR = Path(__file__).resolve().parent.parent
CHAIN_FILE = _BASE_DIR / "chain_data.json"
WALLETS_FILE = _BASE_DIR / "wallets_data.json"


def save_chain(blockchain_dict: dict):
    """
    Write the serialized blockchain to chain_data.json.

    Args:
        blockchain_dict (dict): Output of Blockchain.to_dict()
    """
    with open(CHAIN_FILE, "w", encoding="utf-8") as f:
        json.dump(blockchain_dict, f, indent=2)


def load_chain() -> dict | None:
    """
    Read and return the blockchain from chain_data.json.

    Returns:
        dict if the file exists and is valid JSON, else None.
    """
    if not CHAIN_FILE.exists():
        return None
    try:
        with open(CHAIN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def save_wallets(wallets_dict: dict):
    """
    Write the serialized wallet registry to wallets_data.json.

    Args:
        wallets_dict (dict): Output of WalletManager.to_dict()
    """
    with open(WALLETS_FILE, "w", encoding="utf-8") as f:
        json.dump(wallets_dict, f, indent=2)


def load_wallets() -> dict | None:
    """
    Read and return the wallet registry from wallets_data.json.

    Returns:
        dict if the file exists and is valid JSON, else None.
    """
    if not WALLETS_FILE.exists():
        return None
    try:
        with open(WALLETS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def delete_chain():
    """Delete the persisted chain file (used by reset endpoint)."""
    if CHAIN_FILE.exists():
        os.remove(CHAIN_FILE)


def delete_wallets():
    """Delete the persisted wallets file (used by reset endpoint)."""
    if WALLETS_FILE.exists():
        os.remove(WALLETS_FILE)
