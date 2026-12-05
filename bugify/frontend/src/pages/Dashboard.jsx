import { useEffect, useState } from 'react';
import { api } from '../api';
import BugCard from '../components/BugCard';

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try { setData(await api('/dashboard')); } catch (failure) { setError(failure.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  async function changeStatus(id, status) {
    await api(`/bugs/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) });
    load();
  }

  return <main className="page"><header className="page-header"><div><p className="eyebrow">Engineering</p><h1>Issue dashboard</h1></div></header>
    {loading && <div className="loading-state">Loading dashboard...</div>}{error && <div className="error-state">{error}</div>}
    {data && <>
      <section className="counts"><div><strong>{Object.values(data.counts_by_status).reduce((sum, value) => sum + value, 0)}</strong><span>Total</span></div>{Object.entries(data.counts_by_status).map(([status, count]) => <div key={status}><strong>{count}</strong><span>{status}</span></div>)}</section>
      <section className="card-list">{data.bugs.map((bug) => <BugCard key={bug.id} bug={bug} actions={<>
        {bug.status === 'OPEN' && <button className="button primary" onClick={() => changeStatus(bug.id, 'IN_PROGRESS')}>Start</button>}
        {bug.status === 'IN_PROGRESS' && <button className="button success" onClick={() => changeStatus(bug.id, 'FIXED')}>Mark Fixed</button>}
      </>} />)}
      {data.bugs.length === 0 && <div className="empty-state">No open priority bugs.</div>}</section>
    </>}
  </main>;
}
