/* ── CONFIG ── */
const API = 'https://ryugen22-wealthtracker-backend.hf.space';

/* ── STATE ── */
let token = localStorage.getItem('wt_token') || null;
let currentUser = JSON.parse(localStorage.getItem('wt_user') || 'null');
let transactions = [];
let currentType = 'income';

/* ── INIT ── */
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('todayDate').textContent = new Date().toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
  document.getElementById('txDate').value = new Date().toISOString().split('T')[0];

  if (token && currentUser) {
    showApp();
  }
});

/* ── AUTH HELPERS ── */
function showLogin() {
  document.getElementById('loginForm').classList.add('active');
  document.getElementById('registerForm').classList.remove('active');
}

function showRegister() {
  document.getElementById('registerForm').classList.add('active');
  document.getElementById('loginForm').classList.remove('active');
}

async function login() {
  const email = document.getElementById('loginEmail').value.trim();
  const password = document.getElementById('loginPassword').value;
  const errEl = document.getElementById('loginError');
  errEl.textContent = '';

  if (!email || !password) { errEl.textContent = 'Please fill in all fields.'; return; }

  try {
    const res = await fetch(`${API}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (!res.ok) { errEl.textContent = data.message || 'Login failed.'; return; }

    saveSession(data);
    showApp();
  } catch (e) {
    errEl.textContent = 'Cannot connect to server. Is it running?';
  }
}

async function register() {
  const name = document.getElementById('regName').value.trim();
  const email = document.getElementById('regEmail').value.trim();
  const password = document.getElementById('regPassword').value;
  const errEl = document.getElementById('registerError');
  errEl.textContent = '';

  if (!name || !email || !password) { errEl.textContent = 'Please fill in all fields.'; return; }

  try {
    const res = await fetch(`${API}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password })
    });
    const data = await res.json();
    if (!res.ok) { errEl.textContent = data.message || 'Registration failed.'; return; }

    saveSession(data);
    showApp();
  } catch (e) {
    errEl.textContent = 'Cannot connect to server. Is it running?';
  }
}

function saveSession(data) {
  token = data.token;
  currentUser = { name: data.name, email: data.email };
  localStorage.setItem('wt_token', token);
  localStorage.setItem('wt_user', JSON.stringify(currentUser));
}

function logout() {
  token = null;
  currentUser = null;
  transactions = [];
  localStorage.removeItem('wt_token');
  localStorage.removeItem('wt_user');
  document.getElementById('app').classList.add('hidden');
  document.getElementById('authOverlay').style.display = 'flex';
  showLogin();
}

/* ── APP ── */
function showApp() {
  document.getElementById('authOverlay').style.display = 'none';
  document.getElementById('app').classList.remove('hidden');

  if (currentUser) {
    document.getElementById('userName').textContent = currentUser.name || '—';
    document.getElementById('userEmail').textContent = currentUser.email || '—';
    document.getElementById('userAvatar').textContent = (currentUser.name || '?')[0].toUpperCase();
  }

  loadTransactions();
  showPage('dashboard');
}

/* ── NAVIGATION ── */
function showPage(page) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));

  const pageEl = document.getElementById(`page-${page}`);
  if (pageEl) pageEl.classList.add('active');

  const navEl = document.querySelector(`[data-page="${page}"]`);
  if (navEl) navEl.classList.add('active');

  if (page === 'transactions') renderTransactions();
}

/* ── TRANSACTIONS ── */
async function loadTransactions() {
  try {
    const res = await fetch(`${API}/api/transactions`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });
    if (!res.ok) { if (res.status === 401) { logout(); return; } }
    const data = await res.json();
    transactions = Array.isArray(data) ? data : (data.transactions || []);
    renderDashboard();
    renderTransactions();
  } catch (e) {
    console.error('Failed to load transactions:', e);
  }
}

function renderDashboard() {
  let income = 0, expense = 0;
  transactions.forEach(t => {
    if (t.type === 'income') income += Number(t.amount);
    else expense += Number(t.amount);
  });

  document.getElementById('statIncome').textContent = fmt(income);
  document.getElementById('statExpense').textContent = fmt(expense);
  document.getElementById('statBalance').textContent = fmt(income - expense);

  const recent = [...transactions].slice(0, 6);
  const el = document.getElementById('recentList');
  el.innerHTML = recent.length ? recent.map(txHTML).join('') : '<div class="empty-state">No transactions yet. Add one!</div>';
}

function renderTransactions() {
  const type = document.getElementById('filterType')?.value || '';
  const search = (document.getElementById('filterSearch')?.value || '').toLowerCase();

  let filtered = transactions.filter(t => {
    const matchType = !type || t.type === type;
    const matchSearch = !search || (t.title || t.description || '').toLowerCase().includes(search) || (t.category || '').toLowerCase().includes(search);
    return matchType && matchSearch;
  });

  const el = document.getElementById('txList');
  if (!el) return;
  el.innerHTML = filtered.length ? filtered.map(txHTML).join('') : '<div class="empty-state">No transactions found.</div>';
}

function txHTML(t) {
  const title = t.title || t.description || 'Transaction';
  const date = t.date ? new Date(t.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '';
  const category = t.category || '';
  return `
    <div class="tx-item">
      <div class="tx-dot ${t.type}"></div>
      <div class="tx-info">
        <div class="tx-title">${escHtml(title)}</div>
        <div class="tx-meta">${escHtml(category)}${category && date ? ' · ' : ''}${date}</div>
      </div>
      <div class="tx-amount ${t.type}">${t.type === 'income' ? '+' : '-'}${fmt(t.amount)}</div>
      <button class="tx-delete" onclick="deleteTransaction('${t._id}')" title="Delete">✕</button>
    </div>`;
}

async function addTransaction() {
  const title = document.getElementById('txTitle').value.trim();
  const amount = parseFloat(document.getElementById('txAmount').value);
  const category = document.getElementById('txCategory').value;
  const date = document.getElementById('txDate').value;
  const note = document.getElementById('txNote').value.trim();
  const errEl = document.getElementById('addError');
  errEl.textContent = '';

  if (!title) { errEl.textContent = 'Please enter a title.'; return; }
  if (!amount || amount <= 0) { errEl.textContent = 'Please enter a valid amount.'; return; }

  const body = { title, amount, type: currentType, category, date, note };

  try {
    const res = await fetch(`${API}/api/transactions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
      body: JSON.stringify(body)
    });
    const data = await res.json();
    if (!res.ok) { errEl.textContent = data.message || 'Failed to add.'; return; }

    document.getElementById('txTitle').value = '';
    document.getElementById('txAmount').value = '';
    document.getElementById('txNote').value = '';
    document.getElementById('txDate').value = new Date().toISOString().split('T')[0];

    await loadTransactions();
    showPage('transactions');
  } catch (e) {
    errEl.textContent = 'Cannot connect to server.';
  }
}

async function deleteTransaction(id) {
  if (!confirm('Delete this transaction?')) return;
  try {
    const res = await fetch(`${API}/api/transactions/${id}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` }
    });
    if (res.ok) await loadTransactions();
  } catch (e) {
    console.error('Delete failed:', e);
  }
}

function setType(type) {
  currentType = type;
  document.getElementById('typeIncome').classList.toggle('active', type === 'income');
  document.getElementById('typeExpense').classList.toggle('active', type === 'expense');
}

/* ── UTILS ── */
function fmt(n) {
  return '₹' + Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

function escHtml(str) {
  return String(str || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
