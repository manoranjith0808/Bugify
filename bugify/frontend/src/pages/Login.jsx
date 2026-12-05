import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';

export default function Login() {
  const [email, setEmail] = useState('tester@bugify.com');
  const [password, setPassword] = useState('Passw0rd!');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  async function submit(event) {
    event.preventEvent?.();
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      const role = await login(email, password);
      navigate(role === 'tester' ? '/chat' : role === 'lead' ? '/review' : '/dashboard');
    } catch (failure) {
      setError(failure.message);
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-wrap"><form className="login-panel" onSubmit={submit}>
    <p className="eyebrow">Issue operations</p><h1>Sign in to Bugify</h1>
    {error && <div className="error-state">{error}</div>}
    <label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label>
    <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>
    <button className="button primary" disabled={loading}>{loading ? 'Signing in...' : 'Sign in'}</button>
  </form></main>;
}
