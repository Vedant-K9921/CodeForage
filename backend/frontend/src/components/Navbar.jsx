import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth';

export default function Navbar() {
  const { user, setUser } = useAuth();
  const navigate = useNavigate();
  const [q, setQ] = useState('');

  function search(e) {
    e.preventDefault();
    navigate(`/search?q=${encodeURIComponent(q)}`);
  }

  async function logout(e) {
    e.preventDefault();
    await api('/logout', { method: 'POST' });
    setUser(null);
    navigate('/');
  }

  return (
    <nav className="navbar">
      <Link className="logo" to="/">CodeForage</Link>
      <form className="search" onSubmit={search}>
        <input
          type="text"
          placeholder="Search repositories..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </form>
      <div className="nav-links">
        {user ? (
          <>
            <Link to="/dashboard">Dashboard</Link>
            <Link to="/repo/new">+ New repo</Link>
            <Link to={`/${user.username}`}>{user.username}</Link>
            <a href="/" onClick={logout}>Logout</a>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link className="btn" to="/register">Sign up</Link>
          </>
        )}
      </div>
    </nav>
  );
}
