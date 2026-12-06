const API_BASE = '/api/v1';

export async function postChatIntake(payload) {
  const res = await fetch(`${API_BASE}/chat/intake`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function fetchDefaultTwin(mode = 'new_idea', category = 'Apparel', currency = 'USD') {
  const res = await fetch(`${API_BASE}/twin/default`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, category, currency }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function runSimulation(twin) {
  const res = await fetch(`${API_BASE}/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(twin),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function submitObservation(twin, observation) {
  const res = await fetch(`${API_BASE}/observations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ twin, observation }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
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
