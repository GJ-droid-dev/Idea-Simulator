const API_BASE = '/api/v1';

// Every request carries the session cookie. The cookie is HTTP-only, so nothing
// in this file can read it -- the browser attaches it and the server decides
// what the caller is allowed to see.
const CREDENTIALS = 'include';

/** An error the server answered with, carrying its status so callers can branch. */
export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function readDetail(text, status) {
  // FastAPI sends {"detail": "..."}; fall back to the raw body.
  try {
    const parsed = JSON.parse(text);
    if (typeof parsed?.detail === 'string') return parsed.detail;
    if (Array.isArray(parsed?.detail) && parsed.detail[0]?.msg) return parsed.detail[0].msg;
  } catch {
    /* not JSON */
  }
  return text || `HTTP ${status}`;
}

async function fetchWithRetry(url, options, retries = 1) {
  let lastErr;
  for (let i = 0; i <= retries; i++) {
    try {
      const res = await fetch(url, { credentials: CREDENTIALS, ...options });
      if (!res.ok) {
        const text = await res.text();
        if (res.status >= 500 && i < retries) {
          await new Promise((r) => setTimeout(r, 700));
          continue;
        }
        // A 4xx is the server's considered answer, not a transport blip.
        throw new ApiError(readDetail(text, res.status), res.status);
      }
      if (res.status === 204) return null;
      return res.json();
    } catch (err) {
      lastErr = err;
      if (err instanceof ApiError && err.status < 500) throw err;
      if (i < retries) {
        await new Promise((r) => setTimeout(r, 700));
      }
    }
  }
  throw lastErr;
}

function postJson(path, body, retries = 0) {
  return fetchWithRetry(
    `${API_BASE}${path}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body ?? {}),
    },
    retries
  );
}

// --- Accounts ---------------------------------------------------------------

/** The signed-in user, or null. Answers 200 either way, so it never throws when signed out. */
export async function fetchCurrentUser() {
  const res = await fetchWithRetry(`${API_BASE}/auth/me`, { method: 'GET' }, 1);
  return res?.user ?? null;
}

/** The password rules the server actually enforces, so the form cannot drift from them. */
export async function fetchPasswordPolicy() {
  return fetchWithRetry(`${API_BASE}/auth/policy`, { method: 'GET' }, 0);
}

export async function signup(email, password) {
  return postJson('/auth/signup', { email, password });
}

export async function login(email, password) {
  return postJson('/auth/login', { email, password });
}

export async function verifyEmail(token) {
  return postJson('/auth/verify', { token });
}

export async function resendVerification(email) {
  return postJson('/auth/resend-verification', { email });
}

export async function logout() {
  return postJson('/auth/logout');
}

export async function changePassword(currentPassword, newPassword) {
  return postJson('/auth/password', {
    current_password: currentPassword,
    new_password: newPassword,
  });
}

export async function signOutEverywhere() {
  return postJson('/auth/sessions/revoke-all');
}

export async function postChatIntake(payload) {
  return fetchWithRetry(`${API_BASE}/chat/intake`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function fetchDefaultTwin(mode = 'new_idea', category = 'Apparel', currency = 'INR') {
  return fetchWithRetry(`${API_BASE}/twin/default`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, category, currency }),
  });
}

export async function switchTwinCurrency(twin, targetCurrency, answers = {}) {
  return fetchWithRetry(`${API_BASE}/twin/switch-currency`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ twin, target_currency: targetCurrency, answers }),
  });
}

export async function runSimulation(twin) {
  return fetchWithRetry(`${API_BASE}/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(twin),
  });
}

export async function submitObservation(twin, observation) {
  return fetchWithRetry(`${API_BASE}/observations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ twin, observation }),
  });
}

/** Summaries of the signed-in user's own saved conversations. Nobody else's. */
export async function fetchChatHistory() {
  return fetchWithRetry(`${API_BASE}/history`, { method: 'GET' }, 0);
}

/** One full saved conversation, to reopen and keep building on it. */
export async function fetchChatSession(sessionId) {
  return fetchWithRetry(`${API_BASE}/history/${encodeURIComponent(sessionId)}`, { method: 'GET' }, 0);
}

export async function saveChatHistory(record) {
  return postJson('/history', record);
}

export async function deleteChatSession(sessionId) {
  return fetchWithRetry(
    `${API_BASE}/history/${encodeURIComponent(sessionId)}`,
    { method: 'DELETE' },
    0
  );
}

// --- Admin Question Flow Editor API ---
//
// No key is passed. Admin is a flag on the signed-in account, so these ride
// the ordinary session cookie like every other authenticated call; the server
// answers 401 to a stranger and 403 to a founder.

export async function adminGetQuestions() {
  return fetchWithRetry(`${API_BASE}/admin/questions`, {}, 0);
}

export async function adminCreateQuestion(question) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(question),
    },
    0
  );
}

export async function adminUpdateQuestion(questionId, question) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions/${encodeURIComponent(questionId)}`,
    {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(question),
    },
    0
  );
}

export async function adminDeleteQuestion(questionId) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions/${encodeURIComponent(questionId)}`,
    { method: 'DELETE' },
    0
  );
}

export async function adminResetQuestions() {
  return fetchWithRetry(`${API_BASE}/admin/questions/reset`, { method: 'POST' }, 0);
}

export async function adminListUsers() {
  return fetchWithRetry(`${API_BASE}/admin/users`, {}, 0);
}

export async function adminSetUserAdmin(userId, isAdmin) {
  return fetchWithRetry(
    `${API_BASE}/admin/users/${encodeURIComponent(userId)}/admin`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_admin: isAdmin }),
    },
    0
  );
}

export function fmtMoney(val, currency = 'INR') {
  const isINR = currency === 'INR';
  const sym = isINR ? '₹' : '$';
  // Rupees group the Indian way: last three digits, then pairs (5,00,000).
  const locale = isINR ? 'en-IN' : 'en-US';
  const sign = val < 0 ? '-' : '';
  const abs = Math.abs(Number(val) || 0);
  if (abs >= 100) {
    return `${sign}${sym}${Math.round(abs).toLocaleString(locale)}`;
  }
  return `${sign}${sym}${abs.toFixed(2)}`;
}
