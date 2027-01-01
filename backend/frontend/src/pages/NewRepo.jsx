import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';

export default function NewRepo() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', description: '', is_private: false });
  const [error, setError] = useState('');

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      const repo = await api('/repos', { method: 'POST', body: form });
      navigate(`/${repo.owner}/${repo.name}`);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box">
      <title>New repository</title>
      <h2>Create a new repository</h2>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>Repository name</label>
        <input
          type="text"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          required
        />
        <label>Description (optional)</label>
        <input
          type="text"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <label className="check">
          <input
            type="checkbox"
            checked={form.is_private}
            onChange={(e) => setForm({ ...form, is_private: e.target.checked })}
          />{' '}
          Private repository
        </label>
        <button className="btn" type="submit">Create repository</button>
      </form>
    </div>
  );
}
