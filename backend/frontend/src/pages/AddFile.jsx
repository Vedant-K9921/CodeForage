import { useState } from 'react';
import { useNavigate, useOutletContext, useSearchParams } from 'react-router-dom';
import { api } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function AddFile() {
  const { repo, base, reload } = useOutletContext();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const branch = params.get('branch') || 'main';

  const [form, setForm] = useState({ filename: '', content: '', message: 'Add file' });
  const [error, setError] = useState('');

  if (!repo.is_owner) return <ErrorPage message="Only the owner can add files" />;

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      await api(`/repos/${repo.owner}/${repo.name}/files`, {
        method: 'POST',
        body: { ...form, branch },
      });
      reload();
      navigate(`${base}?branch=${encodeURIComponent(branch)}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box wide">
      <h3>Add a file to <b>{branch}</b></h3>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>File name (use folder/name.txt to create folders)</label>
        <input type="text" name="filename" value={form.filename} onChange={change} required />
        <label>Content</label>
        <textarea
          name="content"
          rows={14}
          className="mono"
          value={form.content}
          onChange={change}
        />
        <label>Commit message</label>
        <input type="text" name="message" value={form.message} onChange={change} />
        <button className="btn" type="submit">Commit file</button>
      </form>
    </div>
  );
}
