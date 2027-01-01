import { Link } from 'react-router-dom';

// One repository card. Used by Dashboard, UserProfile and SearchResults.
export default function RepoCard({ owner, repo, showOwner = false }) {
  return (
    <div className="card">
      <Link className="repo-link" to={`/${owner}/${repo.name}`}>
        {showOwner ? `${owner}/` : ''}
        {repo.name}
      </Link>
      {!showOwner && <span className="badge">{repo.is_private ? 'Private' : 'Public'}</span>}
      <p className="muted">{repo.description || 'No description'}</p>
    </div>
  );
}
