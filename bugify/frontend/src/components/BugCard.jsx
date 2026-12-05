import { Link } from 'react-router-dom';
import StatusBadge from './StatusBadge';

export default function BugCard({ bug, actions }) {
  return (
    <article className="bug-card">
      <div className="bug-card-head">
        <div>
          <Link className="bug-title" to={`/bugs/${bug.id}`}>{bug.title || bug.description}</Link>
          <p className="muted">{bug.component || 'Unclassified'} · {bug.id?.slice(-6).toUpperCase()}</p>
        </div>
        <div className="badge-row">
          {bug.severity && <span className={`badge severity-${bug.severity.toLowerCase()}`}>{bug.severity}</span>}
          {bug.status && <StatusBadge status={bug.status} />}
        </div>
      </div>
      {actions && <div className="card-actions">{actions}</div>}
    </article>
  );
}
