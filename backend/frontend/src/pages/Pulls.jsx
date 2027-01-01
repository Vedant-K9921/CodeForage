import { Link, useOutletContext } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function Pulls() {
  const { repo, base } = useOutletContext();
  const { data, error } = useApi(`/repos/${repo.owner}/${repo.name}/pulls`);

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <div className="row-between">
        <h3>Pull requests</h3>
        <Link className="btn" to={`${base}/pull/new`}>New pull request</Link>
      </div>

      {data.length ? (
        data.map((p) => (
          <div className="card" key={p.id}>
            <Link to={`${base}/pull/${p.id}`}><b>#{p.id} {p.title}</b></Link>{' '}
            <span className={`badge ${p.status.toLowerCase()}`}>{p.status}</span>
            <p className="muted">
              {p.source_branch} → {p.target_branch} by {p.author}
            </p>
          </div>
        ))
      ) : (
        <p className="muted">No pull requests yet.</p>
      )}
    </>
  );
}
