import { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { api, useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function Branches() {
  const { repo, base } = useOutletContext();
  const { data, error, reload } = useApi(`/repos/${repo.owner}/${repo.name}/branches`);
  const [name, setName] = useState('');
  const [from, setFrom] = useState('');
  const [formError, setFormError] = useState('');

  if (error) return <ErrorPage message={error.message} />;
  if (!data) return null;

  const { branches, is_owner } = data;

  async function submit(e) {
    e.preventDefault();
    setFormError('');
    try {
      await api(`/repos/${repo.owner}/${repo.name}/branches`, {
        method: 'POST',
        body: { name, from_branch: from || branches[0] },
      });
      setName('');
      reload();
    } catch (err) {
      setFormError(err.message);
    }
  }

  return (
    <>
      <h3>Branches</h3>

      {branches.map((b) => (
        <div className="card row-between" key={b}>
          <Link to={`${base}?branch=${encodeURIComponent(b)}`}>{b}</Link>
          <Link className="muted" to={`${base}/commits?branch=${encodeURIComponent(b)}`}>history</Link>
        </div>
      ))}

      {is_owner && branches.length > 0 && (
        <form onSubmit={submit} className="form-box wide">
          <h3>Create a branch</h3>
          {formError && <div className="alert">{formError}</div>}
          <label>New branch name</label>
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
          <label>Create from</label>
          <select value={from || branches[0]} onChange={(e) => setFrom(e.target.value)}>
            {branches.map((b) => (
              <option key={b} value={b}>{b}</option>
            ))}
          </select>
          <button className="btn" type="submit">Create branch</button>
        </form>
      )}
    </>
  );
}
