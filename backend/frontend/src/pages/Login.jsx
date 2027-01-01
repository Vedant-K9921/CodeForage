import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth';

export default function Login() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: '', password: '' });
  const [error, setError] = useState('');

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      setUser(await api('/login', { method: 'POST', body: form }));
      navigate('/dashboard');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box">
      <title>Login</title>
      <h2>Login</h2>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>Username</label>
        <input type="text" name="username" value={form.username} onChange={change} required />
        <label>Password</label>
        <input type="password" name="password" value={form.password} onChange={change} required />
        <button className="btn" type="submit">Login</button>
      </form>
      <p className="muted">New here? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
