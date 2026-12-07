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

export function fmtMoney(val, currency = 'USD') {
  const sym = currency === 'INR' ? '₹' : '$';
  const sign = val < 0 ? '-' : '';
  const abs = Math.abs(Number(val) || 0);
  if (abs >= 100) {
    return `${sign}${sym}${Math.round(abs).toLocaleString()}`;
  }
  return `${sign}${sym}${abs.toFixed(2)}`;
}
