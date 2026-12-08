/** No external network traffic: relative, same-origin calls only. */
export async function api(path, {method = 'GET', body, signal} = {}) {
  const response = await fetch(`/api/v1${path}`, {
    method, signal,
    headers: body ? {'Content-Type': 'application/json'} : undefined,
    body: body ? JSON.stringify(body) : undefined,
    cache: 'no-store'
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.message ?? `Request failed (${response.status})`);
  }
  if (response.status === 204) return null;
  return response.json();
}

export function finiteNumber(raw, { min = 0, strictlyPositive = false } = {}) {
  if ((typeof raw !== 'string' && typeof raw !== 'number') || (typeof raw === 'string' && raw.trim() === '')) throw new Error('A numeric value is required');
  const number = Number(raw);
  if (!Number.isFinite(number) || number < min || (strictlyPositive && number <= 0)) {
    throw new Error(`Invalid numeric value: ${raw}`);
  }
  return number;
}
