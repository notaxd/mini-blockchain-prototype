"""
api.py
Flask REST API — the main server entry point for the Mini Blockchain Prototype.

Run with:
    python backend/api.py

Endpoints:
    GET  /chain                  Return full blockchain
    GET  /stats                  Return chain statistics
    POST /transaction            Add a transaction to the mempool
    GET  /pending                List pending transactions in mempool
    POST /mine                   Mine pending transactions into a new block
    GET  /validate               Validate the full chain integrity
    POST /wallet/new             Create a new wallet
    GET  /wallet/<address>       Get wallet info and balance
    GET  /wallets                List all wallets
    POST /tamper/<int:index>     Tamper with a block's data (demo only)
    POST /reset                  Reset the chain back to genesis block
"""

import sys
import os

# Allow running from project root: python backend/api.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, request
from flask_cors import CORS

from backend.blockchain import Block, Blockchain
from backend.transaction import Transaction, Mempool
from backend.wallet import WalletManager
from backend.proof_of_work import mine_block
from backend import storage

# ─────────────────────────────────────────────
# App Initialization
# ─────────────────────────────────────────────

app = Flask(__name__)
CORS(app)  # Allow all origins (required for the HTML frontend)

DIFFICULTY = 5          # PoW difficulty: hash must start with 5 zeros
MINING_REWARD = 10.0    # Coins awarded to the miner per block

# ─────────────────────────────────────────────
# State — Load from storage or create fresh
# ─────────────────────────────────────────────

def _init_blockchain() -> Blockchain:
    data = storage.load_chain()
    if data:
        print("[API] Loaded existing blockchain from chain_data.json")
        return Blockchain.from_dict(data)
    print("[API] No saved chain found - starting fresh with genesis block.")
    return Blockchain(difficulty=DIFFICULTY)


def _init_wallets() -> WalletManager:
    wm = WalletManager()
    data = storage.load_wallets()
    if data:
        print("[API] Loaded existing wallets from wallets_data.json")
        wm.load_from_dict(data)
    else:
        # Create three demo wallets on first run
        for name in ["Alice", "Bob", "Charlie"]:
            wm.create_wallet(label=name)
        storage.save_wallets(wm.to_dict())
        print("[API] Created default wallets: Alice, Bob, Charlie")
    return wm


blockchain: Blockchain = _init_blockchain()
mempool: Mempool = Mempool()
wallet_manager: WalletManager = _init_wallets()


# ─────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────

def _save_state():
    """Persist both blockchain and wallets to disk."""
    storage.save_chain(blockchain.to_dict())
    storage.save_wallets(wallet_manager.to_dict())


def _chain_as_list() -> list[dict]:
    return [b.to_dict() for b in blockchain.chain]


# ─────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────

@app.route("/chain", methods=["GET"])
def get_chain():
    """Return the full blockchain."""
    return jsonify({
        "success": True,
        "length": len(blockchain.chain),
        "difficulty": blockchain.difficulty,
        "chain": _chain_as_list(),
    })


@app.route("/stats", methods=["GET"])
def get_stats():
    """Return high-level blockchain statistics."""
    valid, message = blockchain.validate_chain()
    total_tx = sum(len(b.transactions) for b in blockchain.chain)
    return jsonify({
        "success": True,
        "blocks": len(blockchain.chain),
        "total_transactions": total_tx,
        "pending_transactions": mempool.size(),
        "difficulty": blockchain.difficulty,
        "is_valid": valid,
        "validation_message": message,
        "wallets": len(wallet_manager.all_wallets()),
    })


@app.route("/transaction", methods=["POST"])
def new_transaction():
    """
    Add a new transaction to the mempool.
    Expected JSON body: { "sender": <address>, "receiver": <address>, "amount": <float> }
    """
    data = request.get_json(force=True)
    required = ["sender", "receiver", "amount"]
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({"success": False, "error": f"Missing fields: {missing}"}), 400

    sender = data["sender"]
    receiver = data["receiver"]
    amount = float(data["amount"])

    if amount <= 0:
        return jsonify({"success": False, "error": "Amount must be positive."}), 400

    if sender != Transaction.SYSTEM_ADDRESS:
        balance = wallet_manager.compute_balance(sender, _chain_as_list())
        if balance < amount:
            return jsonify({
                "success": False,
                "error": f"Insufficient balance. Available: {balance} coins."
            }), 400

    tx = Transaction(sender=sender, receiver=receiver, amount=amount)
    mempool.add(tx)

    return jsonify({
        "success": True,
        "message": "Transaction added to mempool.",
        "transaction": tx.to_dict(),
        "pending_count": mempool.size(),
    }), 201


@app.route("/pending", methods=["GET"])
def get_pending():
    """Return all pending (unconfirmed) transactions in the mempool."""
    return jsonify({
        "success": True,
        "count": mempool.size(),
        "transactions": mempool.get_pending(),
    })


@app.route("/mine", methods=["POST"])
def mine():
    """
    Mine all pending mempool transactions into a new block.
    Adds a mining reward transaction to the miner's wallet.
    Expected JSON body (optional): { "miner_address": <address> }
    """
    data = request.get_json(force=True, silent=True) or {}
    miner_address = data.get("miner_address", "SYSTEM")

    # Add mining reward transaction
    reward_tx = Transaction(
        sender=Transaction.SYSTEM_ADDRESS,
        receiver=miner_address,
        amount=MINING_REWARD,
    )
    mempool.add(reward_tx)

    transactions_to_mine = mempool.get_pending()

    new_block = Block(
        index=len(blockchain.chain),
        transactions=transactions_to_mine,
        previous_hash=blockchain.last_block.hash,
    )

    # Perform Proof of Work
    mining_result = mine_block(new_block, blockchain.difficulty)

    blockchain.add_block(new_block)
    mempool.clear()
    _save_state()

    return jsonify({
        "success": True,
        "message": f"Block #{new_block.index} mined successfully!",
        "block": new_block.to_dict(),
        "mining_stats": mining_result,
    }), 201


@app.route("/validate", methods=["GET"])
def validate():
    """Validate the full chain and return result."""
    is_valid, message = blockchain.validate_chain()
    return jsonify({
        "success": True,
        "is_valid": is_valid,
        "message": message,
    })


@app.route("/wallet/new", methods=["POST"])
def create_wallet():
    """
    Create a new wallet.
    Expected JSON body (optional): { "label": "Name" }
    """
    data = request.get_json(force=True, silent=True) or {}
    label = data.get("label", "Wallet")
    wallet = wallet_manager.create_wallet(label=label)
    storage.save_wallets(wallet_manager.to_dict())
    return jsonify({
        "success": True,
        "message": f"Wallet '{label}' created.",
        "wallet": wallet.to_dict(),
        "starting_balance": wallet.STARTING_BALANCE,
    }), 201


@app.route("/wallet/<address>", methods=["GET"])
def get_wallet(address: str):
    """Return wallet info and current balance."""
    wallet = wallet_manager.get_wallet(address)
    if not wallet:
        return jsonify({"success": False, "error": "Wallet not found."}), 404

    balance = wallet_manager.compute_balance(address, _chain_as_list())
    return jsonify({
        "success": True,
        "wallet": wallet.to_dict(),
        "balance": balance,
    })


@app.route("/wallets", methods=["GET"])
def get_wallets():
    """Return all registered wallets with their current balances."""
    chain_list = _chain_as_list()
    result = []
    for w_dict in wallet_manager.all_wallets():
        balance = wallet_manager.compute_balance(w_dict["address"], chain_list)
        result.append({**w_dict, "balance": balance})
    return jsonify({"success": True, "count": len(result), "wallets": result})


@app.route("/tamper/<int:index>", methods=["POST"])
def tamper_block(index: int):
    """
    DEMO ONLY: Manually corrupt a block's transaction data to demonstrate
    tamper detection. Does NOT re-mine the block, so the hash becomes invalid.
    """
    if index <= 0 or index >= len(blockchain.chain):
        return jsonify({
            "success": False,
            "error": f"Invalid block index. Must be between 1 and {len(blockchain.chain) - 1}."
        }), 400

    block = blockchain.chain[index]
    original_data = list(block.transactions)

    # Inject a fake transaction
    block.transactions.append({
        "tx_id": "TAMPERED",
        "sender": "HACKER",
        "receiver": "HACKER",
        "amount": 999999,
        "timestamp": "TAMPERED",
    })
    # NOTE: We do NOT recalculate the hash — this is what makes it detectable

    return jsonify({
        "success": True,
        "message": f"⚠️ Block {index} has been tampered! Run /validate to detect the corruption.",
        "block_index": index,
        "original_tx_count": len(original_data),
        "tampered_tx_count": len(block.transactions),
    })


@app.route("/reset", methods=["POST"])
def reset_chain():
    """Reset the entire blockchain and wallets back to initial state."""
    global blockchain, mempool, wallet_manager

    storage.delete_chain()
    storage.delete_wallets()

    blockchain = Blockchain(difficulty=DIFFICULTY)
    mempool = Mempool()
    wallet_manager = WalletManager()

    for name in ["Alice", "Bob", "Charlie"]:
        wallet_manager.create_wallet(label=name)

    _save_state()

    return jsonify({
        "success": True,
        "message": "Blockchain reset to genesis block. Default wallets recreated.",
    })


# ─────────────────────────────────────────────
# Run
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("  [BLOCKCHAIN] Mini Blockchain Prototype -- API Server")
    print("  Running at: http://127.0.0.1:5000")
    print("  Open frontend/index.html in your browser")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000)
