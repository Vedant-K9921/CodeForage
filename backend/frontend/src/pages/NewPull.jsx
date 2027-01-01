import { useState } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { api, useApi } from '../api';
import ErrorPage from '../components/ErrorPage';

export default function NewPull() {
  const { repo, base } = useOutletContext();
  const navigate = useNavigate();
  const { data, error: loadError } = useApi(`/repos/${repo.owner}/${repo.name}/branches`);
  const [form, setForm] = useState({ source_branch: '', target_branch: '', title: '', description: '' });
  const [error, setError] = useState('');

  if (loadError) return <ErrorPage message={loadError.message} />;
  if (!data) return null;

  const { branches } = data;
  // Defaults match the old page: source = first branch, target = main.
  const source = form.source_branch || branches[0];
  const target = form.target_branch || (branches.includes('main') ? 'main' : branches[0]);
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      const pr = await api(`/repos/${repo.owner}/${repo.name}/pulls`, {
        method: 'POST',
        body: { ...form, source_branch: source, target_branch: target },
      });
      navigate(`${base}/pull/${pr.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box wide">
      <h3>Open a pull request</h3>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>Merge this branch (source)</label>
        <select name="source_branch" value={source} onChange={change}>
          {branches.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>

        <label>Into this branch (target)</label>
        <select name="target_branch" value={target} onChange={change}>
          {branches.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>

        <label>Title</label>
        <input type="text" name="title" value={form.title} onChange={change} required />
        <label>Description</label>
        <textarea name="description" rows={5} value={form.description} onChange={change} />
        <button className="btn" type="submit">Create pull request</button>
      </form>
    </div>
  );
}
