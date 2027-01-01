import { Link } from 'react-router-dom';
import { useApi } from '../api';
import { useAuth } from '../auth';
import ErrorPage from '../components/ErrorPage';
import RepoCard from '../components/RepoCard';

export default function Dashboard() {
  const { user } = useAuth();
  const { data, error } = useApi(`/users/${user.username}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  return (
    <>
      <title>Dashboard</title>
      <div className="row-between">
        <h2>Your repositories</h2>
        <Link className="btn" to="/repo/new">+ New repo</Link>
      </div>

      {data.repos.length ? (
        data.repos.map((r) => <RepoCard key={r.name} owner={user.username} repo={r} />)
      ) : (
        <p className="muted">You have no repositories yet. Create your first one!</p>
      )}
    </>
  );
}
