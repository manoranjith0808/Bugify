import { createContext, useContext, useState } from 'react';
import { api } from './api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState(() => ({
    token: localStorage.getItem('bugify_token'),
    role: localStorage.getItem('bugify_role'),
    name: localStorage.getItem('bugify_name'),
  }));

  async function login(email, password) {
    const data = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
    localStorage.setItem('bugify_token', data.access_token);
    localStorage.setItem('bugify_role', data.role);
    localStorage.setItem('bugify_name', data.name);
    setAuth({ token: data.access_token, role: data.role, name: data.name });
    return data.role;
  }

  function logout() {
    localStorage.removeItem('bugify_token');
    localStorage.removeItem('bugify_role');
    localStorage.removeItem('bugify_name');
    setAuth({ token: null, role: null, name: null });
  }

  return <AuthContext.Provider value={{ ...auth, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
