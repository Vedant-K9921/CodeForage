import { Link, Navigate } from 'react-router-dom';
import { useAuth } from '../auth';

export default function Home() {
  const { user } = useAuth();
  if (user) return <Navigate to="/dashboard" replace />;

  return (
    <>
      <title>CodeForage</title>
      <section className="hero">
        <h1>Host your code. Track your work.</h1>
        <p>A small GitHub-style platform built with Python, HTML and CSS.</p>
        <Link className="btn big" to="/register">Get started</Link>{' '}
        <Link className="btn big secondary" to="/login">Login</Link>
      </section>

      <section className="features">
        <div className="card">
          <h3>Repositories</h3>
          <p>Public or private repos stored as real Git repositories.</p>
        </div>
        <div className="card">
          <h3>Code browser</h3>
          <p>Browse files, commits, branches and diffs.</p>
        </div>
        <div className="card">
          <h3>Issues and PRs</h3>
          <p>Discuss problems and merge branches with conflict checks.</p>
        </div>
      </section>
    </>
  );
}
