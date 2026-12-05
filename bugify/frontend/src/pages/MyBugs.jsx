import { useEffect, useState } from 'react';
import { api } from '../api';
import BugCard from '../components/BugCard';

export default function MyBugs() {
  const [bugs, setBugs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/bugs').then(setBugs).catch((failure) => setError(failure.message)).finally(() => setLoading(false));
  }, []);

  return <main className="page"><header className="page-header"><div><p className="eyebrow">Tester</p><h1>My bugs</h1></div></header>
    {loading && <div className="loading-state">Loading bugs...</div>}{error && <div className="error-state">{error}</div>}
    {!loading && !error && bugs.length === 0 && <div className="empty-state">No bug reports yet.</div>}
    <section className="card-list">{bugs.map((bug) => <BugCard key={bug.id} bug={bug} />)}</section>
  </main>;
}
