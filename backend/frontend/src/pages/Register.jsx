import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api';

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: '', email: '', password: '' });
  const [error, setError] = useState('');

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError('');
    try {
      await api('/register', { method: 'POST', body: form });
      navigate('/login');
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="form-box">
      <title>Sign up</title>
      <h2>Create your account</h2>
      {error && <div className="alert">{error}</div>}
      <form onSubmit={submit}>
        <label>Username</label>
        <input type="text" name="username" value={form.username} onChange={change} required />
        <label>Email</label>
        <input type="email" name="email" value={form.email} onChange={change} required />
        <label>Password</label>
        <input
          type="password"
          name="password"
          value={form.password}
          onChange={change}
          required
          minLength={6}
        />
        <button className="btn" type="submit">Sign up</button>
      </form>
      <p className="muted">Already have an account? <Link to="/login">Login</Link></p>
    </div>
  );
}
