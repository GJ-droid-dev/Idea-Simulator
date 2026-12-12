const API_BASE = '/api/v1';

async function fetchWithRetry(url, options, retries = 1) {
  let lastErr;
  for (let i = 0; i <= retries; i++) {
    try {
      const res = await fetch(url, options);
      if (!res.ok) {
        const text = await res.text();
        if (res.status >= 500 && i < retries) {
          await new Promise((r) => setTimeout(r, 700));
          continue;
        }
        throw new Error(text || `HTTP ${res.status}`);
      }
      return res.json();
    } catch (err) {
      lastErr = err;
      if (i < retries) {
        await new Promise((r) => setTimeout(r, 700));
      }
    }
  }
  throw lastErr;
}

export async function postChatIntake(payload) {
  return fetchWithRetry(`${API_BASE}/chat/intake`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function fetchDefaultTwin(mode = 'new_idea', category = 'Apparel', currency = 'USD') {
  return fetchWithRetry(`${API_BASE}/twin/default`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, category, currency }),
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

export async function fetchChatHistory() {
  return fetchWithRetry(`${API_BASE}/history`, { method: 'GET' }, 0);
}

export async function saveChatHistory(record) {
  return fetchWithRetry(
    `${API_BASE}/history`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(record),
    },
    0
  );
}

// --- Admin Question Flow Editor API ---

export async function adminLogin(adminKey) {
  return fetchWithRetry(
    `${API_BASE}/admin/login`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ admin_key: adminKey }),
    },
    0
  );
}

export async function adminGetQuestions(adminKey) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions`,
    { headers: { 'X-Admin-Key': adminKey } },
    0
  );
}

export async function adminCreateQuestion(adminKey, question) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey },
      body: JSON.stringify(question),
    },
    0
  );
}

export async function adminUpdateQuestion(adminKey, questionId, question) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions/${encodeURIComponent(questionId)}`,
    {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey },
      body: JSON.stringify(question),
    },
    0
  );
}

export async function adminDeleteQuestion(adminKey, questionId) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions/${encodeURIComponent(questionId)}`,
    {
      method: 'DELETE',
      headers: { 'X-Admin-Key': adminKey },
    },
    0
  );
}

export async function adminResetQuestions(adminKey) {
  return fetchWithRetry(
    `${API_BASE}/admin/questions/reset`,
    {
      method: 'POST',
      headers: { 'X-Admin-Key': adminKey },
    },
    0
  );
}

export function fmtMoney(val, currency = 'USD') {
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
