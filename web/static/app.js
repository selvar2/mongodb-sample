// NeuraChat front-end — talks to the FastAPI backend (/chat, /history, /health)
const $ = (s) => document.querySelector(s);
const messages = $("#messages");
const input = $("#input");
const composer = $("#composer");
const sendBtn = $("#send");
const sessionId = "web-" + Math.random().toString(36).slice(2) + Date.now();

// ---- helpers ----
function clearWelcome() {
  const w = messages.querySelector(".welcome");
  if (w) w.remove();
}

function addMessage(role, text, meta) {
  clearWelcome();
  const msg = document.createElement("div");
  msg.className = `msg ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "🧑" : "🤖";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  if (meta) {
    const m = document.createElement("span");
    m.className = "meta";
    m.textContent = meta;
    bubble.appendChild(m);
  }
  msg.appendChild(avatar);
  msg.appendChild(bubble);
  messages.appendChild(msg);
  messages.scrollTop = messages.scrollHeight;
  return bubble;
}

function showTyping() {
  clearWelcome();
  const wrap = document.createElement("div");
  wrap.className = "msg ai";
  wrap.id = "typingMsg";
  wrap.innerHTML = `<div class="avatar">🤖</div><div class="typing"><span></span><span></span><span></span></div>`;
  messages.appendChild(wrap);
  messages.scrollTop = messages.scrollHeight;
}
function hideTyping() {
  const t = $("#typingMsg");
  if (t) t.remove();
}

// ---- send ----
async function send(text) {
  addMessage("user", text);
  input.value = "";
  autoGrow();
  sendBtn.disabled = true;
  showTyping();
  try {
    const r = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, session_id: sessionId }),
    });
    const data = await r.json();
    hideTyping();
    if (data.error) {
      addMessage("ai", "⚠️ " + data.error);
    } else {
      const meta = data.saved_id
        ? `saved to MongoDB · #${data.history_count} total`
        : "";
      addMessage("ai", data.reply || "(no reply)", meta);
      loadHistory();
    }
  } catch (e) {
    hideTyping();
    addMessage("ai", "⚠️ Network error: " + e.message);
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

// ---- history ----
async function loadHistory() {
  try {
    const r = await fetch("/history?limit=12");
    const data = await r.json();
    const list = $("#historyList");
    if (!data.items || !data.items.length) {
      list.innerHTML = `<div class="history-empty">No conversations yet.</div>`;
      return;
    }
    list.innerHTML = "";
    data.items.forEach((it, i) => {
      const el = document.createElement("div");
      el.className = "history-item";
      el.style.animationDelay = `${i * 0.04}s`;
      el.innerHTML = `<div class="q">${escapeHtml(it.user_message || "")}</div>
                      <div class="a">${escapeHtml(it.ai_reply || "")}</div>`;
      list.appendChild(el);
    });
  } catch (e) {
    /* ignore */
  }
}

function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

// ---- health dots ----
async function checkHealth() {
  try {
    const r = await fetch("/health");
    const h = await r.json();
    $("#dotRuntime").className = "dot " + (h.runtime_configured ? "on" : "off");
    $("#dotDb").className = "dot " + (h.mongodb_ok ? "on" : "off");
  } catch (e) {
    $("#dotRuntime").className = "dot off";
    $("#dotDb").className = "dot off";
  }
}

// ---- composer behaviour ----
function autoGrow() {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 140) + "px";
}
input.addEventListener("input", autoGrow);
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    const t = input.value.trim();
    if (t) send(t);
  }
});
composer.addEventListener("submit", (e) => {
  e.preventDefault();
  const t = input.value.trim();
  if (t) send(t);
});
document.addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (chip) send(chip.dataset.fill);
});
$("#refreshHistory").addEventListener("click", loadHistory);

// ---- init ----
checkHealth();
loadHistory();
setInterval(checkHealth, 20000);
input.focus();
