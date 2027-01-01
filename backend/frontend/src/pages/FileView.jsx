import { Link, useOutletContext, useParams, useSearchParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function FileView() {
  const { repo, base } = useOutletContext();
  const { '*': filepath = '' } = useParams();
  const [params] = useSearchParams();
  const wanted = params.get('branch') || 'main';

  const { data, error } = useApi(
    `/repos/${repo.owner}/${repo.name}/blob?path=${encodeURIComponent(filepath)}&branch=${encodeURIComponent(wanted)}`
  );

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <p className="crumbs">
        <Link to={`${base}?branch=${encodeURIComponent(data.branch)}`}>{repo.name}</Link>
        {' / '}{filepath}{' '}
        <span className="muted">({data.branch}, {data.lines} lines)</span>
      </p>
      <pre className="code">{data.content}</pre>
    </>
  );
}
