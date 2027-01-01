import { Link, useOutletContext, useSearchParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function Commits() {
  const { repo, base } = useOutletContext();
  const [params, setParams] = useSearchParams();
  const wanted = params.get('branch') || 'main';

  const { data, error } = useApi(
    `/repos/${repo.owner}/${repo.name}/commits?branch=${encodeURIComponent(wanted)}`
  );

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <select value={data.branch} onChange={(e) => setParams({ branch: e.target.value })}>
        {data.branches.map((b) => (
          <option key={b} value={b}>{b}</option>
        ))}
      </select>

      {data.commits.length ? (
        data.commits.map((c) => (
          <div className="card" key={c.sha}>
            <Link to={`${base}/commit/${c.sha}`}><b>{c.message}</b></Link>
            <p className="muted">
              {c.author} committed {c.when} - <code>{c.short}</code>
            </p>
          </div>
        ))
      ) : (
        <p className="muted">No commits yet.</p>
      )}
    </>
  );
}
