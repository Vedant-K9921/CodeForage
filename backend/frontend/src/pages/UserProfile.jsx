import { useParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from '../components/ErrorPage';
import RepoCard from '../components/RepoCard';

export default function UserProfile() {
  const { username } = useParams();
  const { data, error } = useApi(`/users/${username}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <title>{data.username}</title>
      <h2>{data.username}</h2>
      <p className="muted">{data.repos.length} repositories</p>

      {data.repos.length ? (
        data.repos.map((r) => <RepoCard key={r.name} owner={data.username} repo={r} />)
      ) : (
        <p className="muted">No public repositories yet.</p>
      )}
    </>
  );
}
