/**
 * app.js
 * Mini Blockchain Prototype — Frontend Logic
 * Connects to the Flask backend at http://127.0.0.1:5000
 */

"use strict";

const API = "http://127.0.0.1:5000";

// ─────────────────────────────────────────────
// MATRIX RAIN ANIMATION
// ─────────────────────────────────────────────

(function initMatrix() {
  const canvas = document.getElementById("matrix-canvas");
  const ctx = canvas.getContext("2d");
  const chars = "01アイウエオカキクケコサシスセソタチツテト0110BLOCKCHAIN";

  let cols, drops;

  function resize() {
    canvas.width  = window.innerWidth;
    canvas.height = window.innerHeight;
    cols  = Math.floor(canvas.width / 16);
    drops = Array(cols).fill(1);
  }

  function draw() {
    ctx.fillStyle = "rgba(0,0,0,0.05)";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#00ff41";
    ctx.font = "14px 'Share Tech Mono'";
    drops.forEach((y, i) => {
      const char = chars[Math.floor(Math.random() * chars.length)];
      ctx.fillText(char, i * 16, y * 16);
      if (y * 16 > canvas.height && Math.random() > 0.975) drops[i] = 0;
      drops[i]++;
    });
  }

  resize();
  window.addEventListener("resize", resize);
  setInterval(draw, 55);
})();


// ─────────────────────────────────────────────
// FOOTER CLOCK
// ─────────────────────────────────────────────

function updateClock() {
  document.getElementById("footer-time").textContent =
    new Date().toUTCString().replace("GMT", "UTC");
}
updateClock();
setInterval(updateClock, 1000);


// ─────────────────────────────────────────────
// TOAST NOTIFICATIONS
// ─────────────────────────────────────────────

function showToast(message, type = "info", duration = 4000) {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  const icons = { success: "✅", error: "❌", info: "ℹ️" };
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<span>${icons[type] || "●"}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("toast-out");
    setTimeout(() => toast.remove(), 300);
  }, duration);
}


// ─────────────────────────────────────────────
// API HELPERS
// ─────────────────────────────────────────────

async function apiFetch(endpoint, method = "GET", body = null) {
  try {
    const opts = {
      method,
      headers: { "Content-Type": "application/json" },
    };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(API + endpoint, opts);
    const data = await res.json();
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    return { ok: false, status: 0, data: { error: "Cannot connect to server. Is the Flask backend running?" } };
  }
}

function truncate(str, len = 12) {
  if (!str) return "—";
  return str.length > len ? str.slice(0, len) + "…" : str;
}


// ─────────────────────────────────────────────
// STATE
// ─────────────────────────────────────────────

let state = {
  chain: [],
  wallets: [],
  pending: [],
  stats: {},
};


// ─────────────────────────────────────────────
// FETCH & UPDATE ALL DATA
// ─────────────────────────────────────────────

async function refreshAll() {
  await Promise.all([
    refreshStats(),
    refreshWallets(),
    refreshChain(),
    refreshPending(),
  ]);
}

async function refreshStats() {
  const { ok, data } = await apiFetch("/stats");
  if (!ok) return;
  state.stats = data;

  document.getElementById("stat-blocks-val").textContent  = data.blocks;
  document.getElementById("stat-tx-val").textContent      = data.total_transactions;
  document.getElementById("stat-pending-val").textContent = data.pending_transactions;
  document.getElementById("stat-diff-val").textContent    = data.difficulty;

  const badge = document.getElementById("validity-badge");
  const icon  = document.getElementById("validity-icon");
  const text  = document.getElementById("validity-text");

  badge.className = "validity-badge " + (data.is_valid ? "valid" : "invalid");
  icon.textContent = data.is_valid ? "●" : "✕";
  text.textContent = data.is_valid ? "CHAIN VALID" : "CHAIN INVALID";
}

async function refreshChain() {
  const { ok, data } = await apiFetch("/chain");
  if (!ok) return;
  state.chain = data.chain;
  renderChain(data.chain);
}

async function refreshWallets() {
  const { ok, data } = await apiFetch("/wallets");
  if (!ok) return;
  state.wallets = data.wallets;
  renderWallets(data.wallets);
  populateWalletSelects(data.wallets);
}

async function refreshPending() {
  const { ok, data } = await apiFetch("/pending");
  if (!ok) return;
  state.pending = data.transactions;
  renderMempool(data.transactions);
  document.getElementById("mempool-count-badge").textContent = data.count;
}


// ─────────────────────────────────────────────
// RENDER: WALLETS
// ─────────────────────────────────────────────

function renderWallets(wallets) {
  const list = document.getElementById("wallets-list");
  if (wallets.length === 0) {
    list.innerHTML = '<div class="empty-msg">No wallets yet.</div>';
    return;
  }

  list.innerHTML = wallets.map(w => `
    <div class="wallet-card" onclick="showWalletModal('${w.address}')" title="Click for details">
      <div class="wallet-info">
        <div class="wallet-label">${escHtml(w.label)}</div>
        <div class="wallet-address">${w.address.slice(0, 16)}…</div>
      </div>
      <div>
        <div class="wallet-balance">${w.balance.toFixed(2)}</div>
        <div class="wallet-balance-label">COINS</div>
      </div>
    </div>
  `).join("");
}

function populateWalletSelects(wallets) {
  const selects = ["tx-sender", "tx-receiver", "miner-select"];
  selects.forEach(id => {
    const el = document.getElementById(id);
    const currentVal = el.value;
    const baseOption = id === "miner-select"
      ? '<option value="SYSTEM">— No Reward —</option>'
      : '<option value="">— Select —</option>';
    el.innerHTML = baseOption + wallets.map(w =>
      `<option value="${w.address}">${escHtml(w.label)} (${w.balance.toFixed(1)} coins)</option>`
    ).join("");
    if (currentVal) el.value = currentVal;
  });
}


// ─────────────────────────────────────────────
// RENDER: MEMPOOL
// ─────────────────────────────────────────────

function renderMempool(txs) {
  const list = document.getElementById("mempool-list");
  if (txs.length === 0) {
    list.innerHTML = '<div class="empty-msg">No pending transactions.</div>';
    return;
  }

  list.innerHTML = txs.map(tx => {
    const sender   = tx.sender === "SYSTEM" ? "SYSTEM" : truncate(tx.sender, 10);
    const receiver = truncate(tx.receiver, 10);
    return `
      <div class="mempool-item">
        <div class="tx-row">
          <span class="tx-parties">${escHtml(sender)} → ${escHtml(receiver)}</span>
          <span class="tx-amount">+${tx.amount}</span>
        </div>
        <div class="tx-id">TX#${tx.tx_id}</div>
      </div>
    `;
  }).join("");
}


// ─────────────────────────────────────────────
// RENDER: CHAIN VISUALIZER
// ─────────────────────────────────────────────

function renderChain(chain) {
  const viz = document.getElementById("chain-visualizer");
  if (chain.length === 0) {
    viz.innerHTML = '<div class="loading-msg">No blocks yet.</div>';
    return;
  }

  viz.innerHTML = chain.map((block, i) => {
    const isGenesis = block.index === 0;
    const label     = isGenesis ? "GENESIS" : `BLOCK #${block.index}`;
    const txCount   = block.transactions.length;
    const shortHash = block.hash.slice(0, 14) + "…";
    const shortPrev = block.previous_hash.slice(0, 14) + "…";
    const arrow     = i < chain.length - 1 ? '<div class="block-arrow">⟶</div>' : "";

    return `
      <div class="block-wrapper">
        <div class="block-card ${isGenesis ? "genesis" : ""}"
             onclick="showBlockModal(${block.index})"
             title="Click to inspect block ${block.index}">
          <div class="block-index-badge">${label}</div>

          <div class="block-field">
            <div class="block-field-label">HASH</div>
            <div class="block-field-value hash-val">${shortHash}</div>
          </div>

          <div class="block-field">
            <div class="block-field-label">PREV HASH</div>
            <div class="block-field-value" style="color:var(--text-muted);font-size:0.6rem">${shortPrev}</div>
          </div>

          <div class="block-field">
            <div class="block-field-label">TRANSACTIONS</div>
            <div class="block-field-value tx-count">${txCount}</div>
          </div>

          <div class="block-field">
            <div class="block-field-label">NONCE</div>
            <div class="block-field-value">${block.nonce.toLocaleString()}</div>
          </div>
        </div>
        ${arrow}
      </div>
    `;
  }).join("");

  // Auto-scroll to latest block
  viz.scrollLeft = viz.scrollWidth;
}


// ─────────────────────────────────────────────
// MODALS
// ─────────────────────────────────────────────

function showBlockModal(index) {
  const block = state.chain.find(b => b.index === index);
  if (!block) return;

  const txRows = block.transactions.length === 0
    ? '<p style="color:var(--text-muted);font-size:0.75rem">No transactions in this block.</p>'
    : `<table class="tx-table">
        <thead>
          <tr>
            <th>TX ID</th><th>SENDER</th><th>RECEIVER</th><th>AMOUNT</th>
          </tr>
        </thead>
        <tbody>
          ${block.transactions.map(tx => `
            <tr>
              <td>${tx.tx_id}</td>
              <td>${tx.sender === "SYSTEM" ? "<em>SYSTEM</em>" : truncate(tx.sender, 14)}</td>
              <td>${truncate(tx.receiver, 14)}</td>
              <td class="amount-col">${tx.amount} coins</td>
            </tr>
          `).join("")}
        </tbody>
      </table>`;

  document.getElementById("modal-title").textContent = `BLOCK #${block.index} DETAILS`;
  document.getElementById("modal-body").innerHTML = `
    <div class="modal-field">
      <div class="modal-field-label">INDEX</div>
      <div class="modal-field-value">${block.index}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">TIMESTAMP (UTC)</div>
      <div class="modal-field-value">${block.timestamp}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">NONCE (Proof-of-Work)</div>
      <div class="modal-field-value green">${block.nonce.toLocaleString()}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">HASH (SHA-256)</div>
      <div class="modal-field-value green">${block.hash}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">PREVIOUS HASH</div>
      <div class="modal-field-value">${block.previous_hash}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">TRANSACTIONS (${block.transactions.length})</div>
      ${txRows}
    </div>
  `;
  document.getElementById("modal-overlay").classList.remove("hidden");
}

function showWalletModal(address) {
  const wallet = state.wallets.find(w => w.address === address);
  if (!wallet) return;

  document.getElementById("modal-title").textContent = `WALLET — ${wallet.label}`;
  document.getElementById("modal-body").innerHTML = `
    <div class="modal-field">
      <div class="modal-field-label">LABEL</div>
      <div class="modal-field-value">${escHtml(wallet.label)}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">ADDRESS (Public)</div>
      <div class="modal-field-value green">${wallet.address}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">PRIVATE KEY (Simulated — never share in real systems)</div>
      <div class="modal-field-value" style="color:var(--red);font-size:0.65rem">${wallet.private_key}</div>
    </div>
    <div class="modal-field">
      <div class="modal-field-label">BALANCE</div>
      <div class="modal-field-value green" style="font-size:1.4rem">${wallet.balance.toFixed(4)} coins</div>
    </div>
  `;
  document.getElementById("modal-overlay").classList.remove("hidden");
}

document.getElementById("modal-close").addEventListener("click", () => {
  document.getElementById("modal-overlay").classList.add("hidden");
});
document.getElementById("modal-overlay").addEventListener("click", (e) => {
  if (e.target === document.getElementById("modal-overlay")) {
    document.getElementById("modal-overlay").classList.add("hidden");
  }
});


// ─────────────────────────────────────────────
// ACTION: CREATE WALLET
// ─────────────────────────────────────────────

document.getElementById("btn-create-wallet").addEventListener("click", async () => {
  const label = document.getElementById("new-wallet-label").value.trim() || "Wallet";
  const { ok, data } = await apiFetch("/wallet/new", "POST", { label });
  if (ok) {
    showToast(`Wallet "${label}" created with 100 coins!`, "success");
    document.getElementById("new-wallet-label").value = "";
    await refreshAll();
  } else {
    showToast(data.error || "Failed to create wallet.", "error");
  }
});


// ─────────────────────────────────────────────
// ACTION: SEND TRANSACTION
// ─────────────────────────────────────────────

document.getElementById("btn-send-tx").addEventListener("click", async () => {
  const sender   = document.getElementById("tx-sender").value;
  const receiver = document.getElementById("tx-receiver").value;
  const amount   = parseFloat(document.getElementById("tx-amount").value);
  const feedback = document.getElementById("tx-feedback");

  feedback.className = "feedback-msg hidden";

  if (!sender || !receiver) {
    feedback.className = "feedback-msg error";
    feedback.textContent = "Please select both sender and receiver.";
    return;
  }
  if (sender === receiver) {
    feedback.className = "feedback-msg error";
    feedback.textContent = "Sender and receiver cannot be the same wallet.";
    return;
  }
  if (!amount || amount <= 0) {
    feedback.className = "feedback-msg error";
    feedback.textContent = "Please enter a valid positive amount.";
    return;
  }

  const { ok, data } = await apiFetch("/transaction", "POST", { sender, receiver, amount });
  if (ok) {
    feedback.className = "feedback-msg success";
    feedback.textContent = `✅ TX broadcast! ID: ${data.transaction.tx_id}`;
    document.getElementById("tx-amount").value = "";
    showToast("Transaction added to mempool.", "success");
    await refreshAll();
  } else {
    feedback.className = "feedback-msg error";
    feedback.textContent = data.error || "Transaction failed.";
    showToast(data.error || "Transaction failed.", "error");
  }
});


// ─────────────────────────────────────────────
// ACTION: MINE BLOCK
// ─────────────────────────────────────────────

document.getElementById("btn-mine").addEventListener("click", async () => {
  const minerAddress = document.getElementById("miner-select").value;
  const btn          = document.getElementById("btn-mine");
  const progress     = document.getElementById("mining-progress");
  const log          = document.getElementById("mining-log");
  const result       = document.getElementById("mine-result");

  btn.disabled = true;
  result.classList.add("hidden");
  progress.classList.remove("hidden");

  const messages = [
    "Initializing Proof-of-Work engine…",
    "Scanning mempool for transactions…",
    "Building candidate block…",
    "Computing SHA-256 hashes…",
    "Searching for valid nonce (difficulty=5)…",
    "Nonces attempted: scanning…",
    "Almost there… hash prefix detected…",
  ];

  let msgIdx = 0;
  const logInterval = setInterval(() => {
    log.textContent = messages[msgIdx % messages.length];
    msgIdx++;
  }, 700);

  const { ok, data } = await apiFetch("/mine", "POST", {
    miner_address: minerAddress !== "SYSTEM" ? minerAddress : undefined
  });

  clearInterval(logInterval);
  progress.classList.add("hidden");
  btn.disabled = false;

  if (ok) {
    const stats = data.mining_stats;
    const block = data.block;
    result.classList.remove("hidden");
    result.innerHTML = `
      <div class="result-title">⛏ BLOCK #${block.index} MINED SUCCESSFULLY</div>
      <div>🔑 Hash: <span style="color:var(--green)">${block.hash.slice(0, 24)}…</span></div>
      <div>🎲 Nonce: <strong>${stats.nonce.toLocaleString()}</strong></div>
      <div>⏱ Time: <strong>${stats.elapsed_sec}s</strong></div>
      <div>⚡ Hash Rate: <strong>${stats.hash_rate.toLocaleString()} H/s</strong></div>
      <div>📦 Transactions: <strong>${block.transactions.length}</strong></div>
    `;
    showToast(`Block #${block.index} mined! Nonce: ${stats.nonce.toLocaleString()}`, "success", 5000);
    await refreshAll();
  } else {
    showToast(data.error || "Mining failed.", "error");
    result.classList.remove("hidden");
    result.innerHTML = `<div style="color:var(--red)">❌ ${data.error || "Mining failed."}</div>`;
  }
});


// ─────────────────────────────────────────────
// ACTION: VALIDATE CHAIN
// ─────────────────────────────────────────────

document.getElementById("btn-validate").addEventListener("click", async () => {
  const { ok, data } = await apiFetch("/validate");
  const resultEl = document.getElementById("validate-result");
  resultEl.classList.remove("hidden", "valid", "invalid");

  if (ok) {
    resultEl.classList.add(data.is_valid ? "valid" : "invalid");
    resultEl.textContent = data.is_valid
      ? `✅ ${data.message}`
      : `❌ ${data.message}`;
    showToast(data.message, data.is_valid ? "success" : "error", 5000);
    await refreshStats();
  } else {
    resultEl.classList.add("invalid");
    resultEl.textContent = "Error contacting server.";
  }
});


// ─────────────────────────────────────────────
// ACTION: TAMPER BLOCK
// ─────────────────────────────────────────────

document.getElementById("btn-tamper").addEventListener("click", async () => {
  if (state.chain.length < 2) {
    showToast("Mine at least one block before tampering!", "error");
    return;
  }

  const { ok, data } = await apiFetch("/tamper/1", "POST");
  if (ok) {
    showToast("⚠️ Block 1 has been tampered! Run 'Validate Chain' to detect it.", "info", 5000);
    await refreshAll();
  } else {
    showToast(data.error || "Tampering failed.", "error");
  }
});


// ─────────────────────────────────────────────
// ACTION: RESET CHAIN
// ─────────────────────────────────────────────

document.getElementById("btn-reset").addEventListener("click", async () => {
  const confirmed = window.confirm(
    "⚠️ This will DELETE the entire blockchain and reset to genesis.\n\nContinue?"
  );
  if (!confirmed) return;

  const { ok, data } = await apiFetch("/reset", "POST");
  if (ok) {
    document.getElementById("validate-result").classList.add("hidden");
    document.getElementById("mine-result").classList.add("hidden");
    document.getElementById("tx-feedback").className = "feedback-msg hidden";
    showToast("Blockchain reset to genesis block.", "info");
    await refreshAll();
  } else {
    showToast(data.error || "Reset failed.", "error");
  }
});


// ─────────────────────────────────────────────
// SECURITY HELPER
// ─────────────────────────────────────────────

function escHtml(str) {
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(str || ""));
  return div.innerHTML;
}


// ─────────────────────────────────────────────
// INIT
// ─────────────────────────────────────────────

(async function init() {
  await refreshAll();
  // Auto-refresh every 10 seconds
  setInterval(refreshAll, 10000);
})();
