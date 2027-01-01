import { Link, Outlet, useParams } from 'react-router-dom';
import { useApi } from '../api';
import ErrorPage from './ErrorPage';

// Replaces repo_base.html: repo header + tabs, then the tab's page.
// Child pages get { repo, base, reload } from useOutletContext().
export default function RepoLayout() {
  const { username, repoName } = useParams();
  const { data: repo, error, reload } = useApi(`/repos/${username}/${repoName}`);

  if (error) return <ErrorPage message={error.message} />;
  if (!repo) return null;

  const base = `/${username}/${repoName}`;
  return (
    <>
      <title>{`${username}/${repo.name}`}</title>
      <div className="repo-header">
        <h1>
          <Link to={`/${username}`}>{username}</Link> /{' '}
          <Link to={base}>{repo.name}</Link>{' '}
          <span className="badge">{repo.is_private ? 'Private' : 'Public'}</span>
        </h1>
        <p className="muted">{repo.description || ''}</p>
      </div>

      <div className="tabs">
        <Link to={base}>Code</Link>
        <Link to={`${base}/commits`}>Commits</Link>
        <Link to={`${base}/branches`}>Branches</Link>
        <Link to={`${base}/issues`}>Issues</Link>
        <Link to={`${base}/pulls`}>Pull requests</Link>
      </div>

      <Outlet context={{ repo, base, reload }} />
    </>
  );
}
