import { useEffect, useState } from 'react';
import { api } from '../api';

export default function Notifications() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function load() { setLoading(true); try { setItems(await api('/notifications')); } catch (failure) { setError(failure.message); } finally { setLoading(false); } }
  useEffect(() => { load(); }, []);

  async function read(id) { await api(`/notifications/${id}/read`, { method: 'POST' }); load(); }

  return <main className="page"><header className="page-header"><div><p className="eyebrow">Inbox</p><h1>Notifications</h1></div></header>
    {loading && <div className="loading-state">Loading notifications...</div>}{error && <div className="error-state">{error}</div>}
    {!loading && items.length === 0 && <div className="empty-state">No notifications yet.</div>}
    <section className="notification-list">{items.map((item) => <article className={`notification ${item.read ? '' : 'unread'}`} key={item.id}><span className="notification-dot" /><div><p>{item.message}</p><small>{item.created_at}</small></div>{!item.read && <button className="button ghost small" onClick={() => read(item.id)}>Mark read</button>}</article>)}</section>
  </main>;
}
