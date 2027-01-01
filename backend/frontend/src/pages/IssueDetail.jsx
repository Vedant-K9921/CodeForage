import { useState } from 'react';
import { useOutletContext, useParams } from 'react-router-dom';
import { api, formatDate, useApi } from '../api';
import { useAuth } from '../auth';
import ErrorPage from '../components/ErrorPage';

const wrap = { whiteSpace: 'pre-wrap' };

export default function IssueDetail() {
  const { repo } = useOutletContext();
  const { issueId } = useParams();
  const { user } = useAuth();
  const url = `/repos/${repo.owner}/${repo.name}/issues/${issueId}`;
  const { data: issue, error, reload } = useApi(url);
  const [comment, setComment] = useState('');
  const [actionError, setActionError] = useState('');

  if (error) return <ErrorPage message={error.message} />;
  if (!issue) return null;

  async function postComment(e) {
    e.preventDefault();
    setActionError('');
    try {
      await api(`${url}/comment`, { method: 'POST', body: { content: comment } });
      setComment('');
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  async function toggle() {
    setActionError('');
    try {
      await api(`${url}/toggle`, { method: 'POST' });
      reload();
    } catch (err) {
      setActionError(err.message);
    }
  }

  return (
    <>
      <div className="card">
        <h3>
          #{issue.id} {issue.title}{' '}
          <span className={`badge ${issue.status.toLowerCase()}`}>{issue.status}</span>
        </h3>
        <p className="muted">opened by {issue.author}</p>
        <p style={wrap}>{issue.description || ''}</p>
      </div>

      <h4>Comments</h4>
      {issue.comments.length ? (
        issue.comments.map((c) => (
          <div className="card" key={c.id}>
            <b>{c.author}</b>{' '}
            <span className="muted">{formatDate(c.created_at)}</span>
            <p style={wrap}>{c.content}</p>
          </div>
        ))
      ) : (
        <p className="muted">No comments yet.</p>
      )}

      {actionError && <div className="alert">{actionError}</div>}

      {user && (
        <>
          <form onSubmit={postComment} className="form-box wide">
            <textarea
              rows={4}
              required
              placeholder="Write a comment..."
              value={comment}
              onChange={(e) => setComment(e.target.value)}
            />
            <button className="btn" type="submit">Comment</button>
          </form>

          <button className="btn secondary" type="button" onClick={toggle}>
            {issue.status === 'Open' ? 'Close issue' : 'Reopen issue'}
          </button>
        </>
      )}
    </>
  );
}
