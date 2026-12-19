const API_BASE = '/api';

export function getStoredToken(): string | null {
  return localStorage.getItem('kv_token');
}

export function setStoredToken(token: string | null) {
  if (token) {
    localStorage.setItem('kv_token', token);
  } else {
    localStorage.removeItem('kv_token');
  }
}

export async function apiRequest<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errJson = await res.json();
      if (typeof errJson.detail === 'string') {
        message = errJson.detail;
      } else if (Array.isArray(errJson.detail)) {
        message = errJson.detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ');
      }
    } catch {
      // ignore
    }
    throw new Error(message);
  }

  return res.json();
}

export async function downloadBlob(path: string, filename: string) {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
