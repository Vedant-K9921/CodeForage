import { useState } from 'react';
import { useOutletContext, useParams } from 'react-router-dom';
import { api, useApi } from '../api';
import DiffView from '../components/DiffView';
import ErrorPage from '../components/ErrorPage';

export default function PullDetail() {
  const { repo } = useOutletContext();
  const { prId } = useParams();
  const url = `/repos/${repo.owner}/${repo.name}/pulls/${prId}`;
  const { data: pr, error, reload } = useApi(url);
  const [actionError, setActionError] = useState('');

  if (error) return <ErrorPage message={error.message} />;
  if (!pr) return null;

  async function act(action) {
    setActionError('');
    try {
      await api(`${url}/${action}`, { method: 'POST' });
    } catch (err) {
      setActionError(err.message);
    }
    reload();
  }

  return (
    <>
      <div className="card">
        <h3>
          #{pr.id} {pr.title}{' '}
          <span className={`badge ${pr.status.toLowerCase()}`}>{pr.status}</span>
        </h3>
        <p className="muted">
          {pr.author} wants to merge <code>{pr.source_branch}</code> into{' '}
          <code>{pr.target_branch}</code>
        </p>
        <p style={{ whiteSpace: 'pre-wrap' }}>{pr.description || ''}</p>
      </div>

      {actionError && <div className="alert">{actionError}</div>}

      {pr.status === 'Open' && (
        <>
          {pr.mergeable ? (
            <div className="ok">No conflicts. This branch can be merged.</div>
          ) : (
            <div className="alert">This branch has conflicts with the target branch.</div>
          )}

          {pr.is_owner && (
            <div className="inline">
              {pr.mergeable && (
                <button className="btn" type="button" onClick={() => act('merge')}>
                  Merge pull request
                </button>
              )}
              <button className="btn secondary" type="button" onClick={() => act('close')}>
                Close
              </button>
            </div>
          )}

          <h4>Changes</h4>
          <DiffView lines={pr.diff} />
        </>
      )}
    </>
  );
}
