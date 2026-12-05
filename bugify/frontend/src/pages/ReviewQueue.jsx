import { useEffect, useState } from 'react';
import { api } from '../api';
import BugCard from '../components/BugCard';

export default function ReviewQueue() {
  const [bugs, setBugs] = useState([]);
  const [developers, setDevelopers] = useState([]);
  const [editing, setEditing] = useState(null);
  const [draft, setDraft] = useState({});
  const [rejecting, setRejecting] = useState(null);
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true); setError('');
    try {
      const [all, devs] = await Promise.all([api('/bugs?status=PENDING_REVIEW'), api('/users?role=developer')]);
      setBugs(all); setDevelopers(devs);
    } catch (failure) { setError(failure.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  async function approve(id) { await api(`/bugs/${id}/approve`, { method: 'POST' }); load(); }
  async function reject(id) { await api(`/bugs/${id}/reject`, { method: 'POST', body: JSON.stringify({ reason }) }); setRejecting(null); setReason(''); load(); }
  async function saveEdit(id) { await api(`/bugs/${id}`, { method: 'PATCH', body: JSON.stringify(draft) }); setEditing(null); load(); }

  return <main className="page"><header className="page-header"><div><p className="eyebrow">Triage Lead</p><h1>Review queue</h1></div></header>
    {loading && <div className="loading-state">Loading drafts...</div>}{error && <div className="error-state">{error}</div>}
    {!loading && !error && bugs.length === 0 && <div className="empty-state">No drafts awaiting review.</div>}
    <section className="card-list">{bugs.map((bug) => <BugCard key={bug.id} bug={bug} actions={<>
      <button className="button success" onClick={() => approve(bug.id)}>Approve</button>
      <button className="button secondary" onClick={() => { setEditing(editing === bug.id ? null : bug.id); setDraft({ title: bug.title, severity: bug.severity, component: bug.component, owner_id: bug.owner_id }); }}>Edit</button>
      <button className="button danger" onClick={() => setRejecting(rejecting === bug.id ? null : bug.id)}>Reject</button>
    </>} />).concat(bugs.map((bug) => editing === bug.id ? <article className="edit-panel" key={`edit-${bug.id}`}>
      <label>Title<input value={draft.title || ''} onChange={(event) => setDraft({ ...draft, title: event.target.value })} /></label>
      <label>Severity<select value={draft.severity || 'Medium'} onChange={(event) => setDraft({ ...draft, severity: event.target.value })}><option>Critical</option><option>High</option><option>Medium</option><option>Low</option></select></label>
      <label>Component<select value={draft.component || ''} onChange={(event) => setDraft({ ...draft, component: event.target.value })}><option>Checkout/Payment</option><option>Login/Auth</option><option>Dashboard/UI</option><option>Search</option></select></label>
      <label>Owner<select value={draft.owner_id || ''} onChange={(event) => setDraft({ ...draft, owner_id: event.target.value })}>{developers.map((dev) => <option key={dev.id} value={dev.id}>{dev.name}</option>)}</select></label>
      <p className="reasoning"><strong>AI reasoning:</strong> {bug.ai_reasoning || 'No reasoning available'}</p>
      <button className="button primary" onClick={() => saveEdit(bug.id)}>Save</button>
    </article> : rejecting === bug.id ? <article className="edit-panel" key={`reject-${bug.id}`}><label>Reject reason<input value={reason} onChange={(event) => setReason(event.target.value)} /></label><button className="button danger" disabled={!reason.trim()} onClick={() => reject(bug.id)}>Confirm reject</button></article> : null))}</section>
  </main>;
}
