import { useSearchParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';
import RepoCard from '../components/RepoCard';

export default function SearchResults() {
  const [params] = useSearchParams();
  const q = params.get('q') || '';
  const { data, error } = useApi(`/search?q=${encodeURIComponent(q)}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <title>Search</title>
      <h2>Search results for "{q}"</h2>
      {data.length ? (
        data.map((r) => <RepoCard key={`${r.owner}/${r.name}`} owner={r.owner} repo={r} showOwner />)
      ) : (
        <p className="muted">No repositories found.</p>
      )}
    </>
  );
}
