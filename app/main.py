from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from .database import init_db
from .routes import router

app = FastAPI(title="QR Code Generator")


@app.on_event("startup")
def on_startup():
    init_db()


app.include_router(router)


INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>QR Code Generator</title>
  <style>
    :root { --fg:#111; --muted:#666; --bg:#fafafa; --card:#fff; --accent:#2563eb; --danger:#dc2626; --ok:#16a34a; --border:#e5e7eb; }
    * { box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif; margin: 0; padding: 2rem; background: var(--bg); color: var(--fg); }
    h1 { margin: 0 0 1.5rem; font-size: 1.5rem; }
    h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
    .container { max-width: 760px; margin: 0 auto; display: grid; gap: 1rem; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 1.25rem; }
    .row { display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap; }
    input[type=text], input[type=url] { flex: 1 1 320px; padding: 0.5rem 0.75rem; border: 1px solid var(--border); border-radius: 6px; font: inherit; }
    button { padding: 0.5rem 1rem; border: 0; border-radius: 6px; font: inherit; cursor: pointer; background: var(--accent); color: #fff; }
    button.secondary { background: #e5e7eb; color: var(--fg); }
    button.danger { background: var(--danger); }
    .badge { display: inline-block; padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.8rem; margin-left: 0.5rem; }
    .badge.deleted { background: #fee2e2; color: #991b1b; }
    button:disabled { opacity: 0.5; cursor: not-allowed; }
    dl { display: grid; grid-template-columns: max-content 1fr; gap: 0.4rem 1rem; margin: 0; }
    dt { color: var(--muted); }
    dd { margin: 0; word-break: break-all; }
    img.qr { width: 220px; height: 220px; background: #fff; border: 1px solid var(--border); border-radius: 6px; }
    .status { padding: 0.5rem 0.75rem; border-radius: 6px; font-size: 0.9rem; display: none; }
    .status.ok { background: #dcfce7; color: #166534; display: block; }
    .status.err { background: #fee2e2; color: #991b1b; display: block; }
    .hidden { display: none; }
    table { border-collapse: collapse; width: 100%; }
    th, td { text-align: left; padding: 0.35rem 0.5rem; border-bottom: 1px solid var(--border); font-size: 0.95rem; }
    th { color: var(--muted); font-weight: 500; }
  </style>
</head>
<body>
<div class="container">
  <h1>QR Code Generator</h1>

  <section class="card" data-testid="create-section">
    <h2>Create</h2>
    <div class="row">
      <input type="url" id="create-url" data-testid="create-url-input" placeholder="https://example.com" />
      <button id="create-btn" data-testid="create-btn" onclick="createQR()">Create QR Code</button>
    </div>
    <p id="status" class="status" data-testid="status"></p>
  </section>

  <section id="detail" class="card hidden" data-testid="detail-section">
    <h2>Detail <span id="deleted-badge" class="badge deleted hidden" data-testid="deleted-badge">deleted</span></h2>
    <div class="row" style="align-items:flex-start; gap:1.5rem;">
      <img id="qr-img" class="qr" data-testid="qr-image" alt="QR code" />
      <dl style="flex:1 1 320px;">
        <dt>Token</dt><dd data-testid="token-value" id="token-value"></dd>
        <dt>Short URL</dt><dd><a id="short-link" data-testid="short-link" target="_blank" rel="noopener"></a></dd>
        <dt>Original URL</dt><dd data-testid="original-url" id="original-url"></dd>
        <dt>Created</dt><dd data-testid="created-at" id="created-at"></dd>
        <dt>Updated</dt><dd data-testid="updated-at" id="updated-at"></dd>
      </dl>
    </div>

    <h2 style="margin-top:1.25rem;">Update target URL</h2>
    <div class="row">
      <input type="url" id="new-url" data-testid="new-url-input" placeholder="https://new-target.com" />
      <button id="update-btn" data-testid="update-btn" onclick="updateQR()">Update</button>
      <button id="refresh-btn" data-testid="refresh-btn" class="secondary" onclick="refreshAnalytics()">Refresh analytics</button>
      <button id="delete-btn" data-testid="delete-btn" class="danger" onclick="deleteQR()">Delete</button>
    </div>
  </section>

  <section id="analytics" class="card hidden" data-testid="analytics-section">
    <h2>Analytics</h2>
    <p>Total scans: <strong data-testid="total-scans" id="total-scans">0</strong></p>
    <table>
      <thead><tr><th>Date</th><th>Scans</th></tr></thead>
      <tbody id="scans-by-day" data-testid="scans-by-day"></tbody>
    </table>
  </section>
</div>

<script>
let currentToken = null;

function setStatus(msg, kind) {
  const el = document.getElementById('status');
  el.textContent = msg;
  el.className = 'status ' + (kind || 'ok');
}

async function api(method, path, body) {
  const opts = { method, headers: {'Content-Type': 'application/json'} };
  if (body !== undefined) opts.body = JSON.stringify(body);
  const r = await fetch(path, opts);
  if (!r.ok) {
    let detail = r.status;
    try { detail = (await r.json()).detail || r.status; } catch (_) {}
    throw new Error('HTTP ' + r.status + ': ' + detail);
  }
  return r.status === 204 ? null : r.json();
}

async function createQR() {
  const url = document.getElementById('create-url').value.trim();
  if (!url) { setStatus('Enter a URL', 'err'); return; }
  try {
    const data = await api('POST', '/api/qr/create', { url });
    setStatus('Created token ' + data.token, 'ok');
    showDetail(data);
    await refreshAnalytics();
  } catch (e) { setStatus(e.message, 'err'); }
}

async function updateQR() {
  const url = document.getElementById('new-url').value.trim();
  if (!url) { setStatus('Enter a new URL', 'err'); return; }
  try {
    const data = await api('PATCH', '/api/qr/' + currentToken, { url });
    setStatus('Updated', 'ok');
    showDetail(data);
  } catch (e) { setStatus(e.message, 'err'); }
}

async function deleteQR() {
  try {
    await api('DELETE', '/api/qr/' + currentToken);
    setStatus('Deleted token ' + currentToken + ' — scan the QR to verify 410', 'ok');
    // Keep the image visible so you can scan it and confirm the 410 response.
    document.getElementById('deleted-badge').classList.remove('hidden');
    document.getElementById('update-btn').disabled = true;
    document.getElementById('delete-btn').disabled = true;
  } catch (e) { setStatus(e.message, 'err'); }
}

async function refreshAnalytics() {
  if (!currentToken) return;
  try {
    const data = await api('GET', '/api/qr/' + currentToken + '/analytics');
    document.getElementById('analytics').classList.remove('hidden');
    document.getElementById('total-scans').textContent = data.total_scans;
    const tbody = document.getElementById('scans-by-day');
    tbody.innerHTML = '';
    for (const bucket of data.scans_by_day) {
      const tr = document.createElement('tr');
      tr.setAttribute('data-testid', 'scan-row');
      tr.innerHTML = '<td data-testid="scan-date">' + bucket.date + '</td><td data-testid="scan-count">' + bucket.count + '</td>';
      tbody.appendChild(tr);
    }
  } catch (e) { setStatus(e.message, 'err'); }
}

function showDetail(d) {
  currentToken = d.token;
  document.getElementById('detail').classList.remove('hidden');
  document.getElementById('deleted-badge').classList.add('hidden');
  document.getElementById('update-btn').disabled = false;
  document.getElementById('delete-btn').disabled = false;
  document.getElementById('token-value').textContent = d.token;
  const s = document.getElementById('short-link');
  s.textContent = d.short_url; s.href = d.short_url;
  document.getElementById('original-url').textContent = d.original_url;
  document.getElementById('created-at').textContent = d.created_at;
  document.getElementById('updated-at').textContent = d.updated_at;
  document.getElementById('qr-img').src = d.qr_code_url + '?t=' + Date.now();
}
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML
