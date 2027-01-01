import { useState } from 'react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { api } from '../api';

export default function NewIssue() {
  const { repo, base } = useOutletContext();
  const navigate = useNavigate();
  const [form, setForm] = useState({ title: '', description: '' });
  const [error, setError] = useState('');

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      const issue = await api(`/repos/${repo.owner}/${repo.name}/issues`, {
        method: 'POST',
        body: form,
      });
      navigate(`${base}/issues/${issue.id}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box wide">
      <h3>New issue</h3>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>Title</label>
        <input type="text" name="title" value={form.title} onChange={change} required />
        <label>Description</label>
        <textarea name="description" rows={6} value={form.description} onChange={change} />
        <button className="btn" type="submit">Submit issue</button>
      </form>
    </div>
  );
}
