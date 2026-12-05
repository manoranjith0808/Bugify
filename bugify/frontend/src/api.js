const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function api(path, options = {}) {
  const token = localStorage.getItem('bugify_token');
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (response.status === 401) {
    localStorage.removeItem('bugify_token');
    localStorage.removeItem('bugify_role');
    localStorage.removeItem('bugify_name');
    window.location.assign('/login');
  }

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const message = data?.detail?.message || data?.message || 'Request failed';
    throw new Error(message);
  }
  return data;
}
