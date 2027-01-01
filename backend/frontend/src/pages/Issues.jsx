import { Link, useOutletContext, useSearchParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function Issues() {
  const { repo, base } = useOutletContext();
  const [params] = useSearchParams();
  const wanted = params.get('state') === 'Closed' ? 'Closed' : 'Open';

  const { data, error } = useApi(`/repos/${repo.owner}/${repo.name}/issues?state=${wanted}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <div className="row-between">
        <div className="inline">
          <Link to="?state=Open" className={wanted === 'Open' ? 'active' : ''}>Open</Link>
          <Link to="?state=Closed" className={wanted === 'Closed' ? 'active' : ''}>Closed</Link>
        </div>
        <Link className="btn" to={`${base}/issues/new`}>New issue</Link>
      </div>

      {data.issues.length ? (
        data.issues.map((i) => (
          <div className="card" key={i.id}>
            <Link to={`${base}/issues/${i.id}`}><b>#{i.id} {i.title}</b></Link>
            <p className="muted">opened by {i.author}</p>
          </div>
        ))
      ) : (
        <p className="muted">No {wanted.toLowerCase()} issues.</p>
      )}
    </>
  );
}
