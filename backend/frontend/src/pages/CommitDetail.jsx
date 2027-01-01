import { useOutletContext, useParams } from 'react-router-dom';
import { useApi } from '../api';
import DiffView from '../components/DiffView';
import ErrorPage from '../components/ErrorPage';

export default function CommitDetail() {
  const { repo } = useOutletContext();
  const { sha } = useParams();
  const { data: c, error } = useApi(`/repos/${repo.owner}/${repo.name}/commits/${sha}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!c) return null;

  return (
    <>
      <div className="card">
        <h3>{c.message}</h3>
        <p className="muted">
          {c.author} - {c.date} - <code>{c.sha.slice(0, 7)}</code>
        </p>
      </div>
      <DiffView lines={c.diff} />
    </>
  );
}
