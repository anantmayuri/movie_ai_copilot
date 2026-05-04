const userIdInput = document.getElementById("userId");
const topNInput = document.getElementById("topN");
const statusEl = document.getElementById("status");
const outputEl = document.getElementById("output");

function readTopN() {
  const n = parseInt(topNInput.value, 10);
  if (Number.isNaN(n)) return 10;
  return Math.min(50, Math.max(1, n));
}

function readUserId() {
  const id = parseInt(userIdInput.value, 10);
  if (Number.isNaN(id) || id < 1) return null;
  return id;
}

async function fetchJson(url) {
  const res = await fetch(url);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data.error || res.statusText || "Request failed";
    throw new Error(msg);
  }
  return data;
}

function setBusy(isBusy, label) {
  statusEl.textContent = isBusy ? label || "Loading…" : "";
  outputEl.textContent = "";
}

document.getElementById("btnCf").addEventListener("click", async () => {
  const userId = readUserId();
  if (userId === null) {
    statusEl.textContent = "Enter a valid user ID.";
    return;
  }
  const topN = readTopN();
  setBusy(true, "Fetching collaborative filtering…");
  try {
    const data = await fetchJson(
      `/api/recommend/cf?user_id=${encodeURIComponent(userId)}&top_n=${encodeURIComponent(topN)}`
    );
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    statusEl.textContent = String(e.message);
  } finally {
    if (outputEl.textContent) statusEl.textContent = "";
  }
});

document.getElementById("btnSvd").addEventListener("click", async () => {
  const userId = readUserId();
  if (userId === null) {
    statusEl.textContent = "Enter a valid user ID.";
    return;
  }
  const topN = readTopN();
  setBusy(true, "Training or loading SVD (first run can take ~20s)…");
  try {
    const data = await fetchJson(
      `/api/recommend/svd?user_id=${encodeURIComponent(userId)}&top_n=${encodeURIComponent(topN)}`
    );
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    statusEl.textContent = String(e.message);
  } finally {
    if (outputEl.textContent) statusEl.textContent = "";
  }
});

document.getElementById("btnPopular").addEventListener("click", async () => {
  const topN = readTopN();
  setBusy(true, "Fetching popular movies…");
  try {
    const data = await fetchJson(
      `/api/popular?top_n=${encodeURIComponent(topN)}`
    );
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    statusEl.textContent = String(e.message);
  } finally {
    if (outputEl.textContent) statusEl.textContent = "";
  }
});
