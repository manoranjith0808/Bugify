import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api';
import StatusBadge from '../components/StatusBadge';

export default function BugDetail() {
  const { id } = useParams();
  const [bug, setBug] = useState(null);
  const [activity, setActivity] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api(`/bugs/${id}`), api(`/bugs/${id}/activity`)])
      .then(([bugData, activityData]) => { setBug(bugData); setActivity(activityData); })
      .catch((failure) => setError(failure.message))
      .finally(() => setLoading(false));
  }, [id]);

  return <main className="page"><header className="page-header"><div><p className="eyebrow">Bug record</p><h1>{bug?.title || `BUG-${id?.slice(-6).toUpperCase()}`}</h1></div></header>
    {loading && <div className="loading-state">Loading bug...</div>}{error && <div className="error-state">{error}</div>}
    {bug && <>
      <section className="detail-grid"><article className="detail-main"><div className="badge-row"><span className={`badge severity-${bug.severity?.toLowerCase()}`}>{bug.severity}</span><StatusBadge status={bug.status} /></div>
        <dl><dt>Component</dt><dd>{bug.component}</dd><dt>Description</dt><dd>{bug.description}</dd><dt>Steps</dt><dd>{bug.steps?.join(' → ') || 'Not recorded'}</dd><dt>Expected</dt><dd>{bug.expected || 'Not recorded'}</dd><dt>Actual</dt><dd>{bug.actual || 'Not recorded'}</dd><dt>Environment</dt><dd>{bug.environment || 'Not recorded'}</dd><dt>AI reasoning</dt><dd>{bug.ai_reasoning || 'No AI reasoning available'}</dd>{bug.duplicate_of && <><dt>Duplicate of</dt><dd>BUG-{String(bug.duplicate_of).slice(-6).toUpperCase()}</dd></>}</dl>
      </article>
      <aside className="timeline"><h2>Activity</h2>{activity.map((item) => <article className="timeline-item" key={item.id}><span>{item.action}</span><small>{item.timestamp}</small><p>{item.actor_type === 'agent' ? 'Agent action' : 'User action'}</p></article>)}</aside>
      </section>
    </>}
  </main>;
}
