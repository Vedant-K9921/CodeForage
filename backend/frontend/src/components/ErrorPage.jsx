import { Link } from 'react-router-dom';

export default function ErrorPage({ message = 'Something went wrong' }) {
  return (
    <div className="form-box">
      <title>Error</title>
      <h2>Oops</h2>
      <p>{message}</p>
      <Link className="btn" to="/">Go home</Link>
    </div>
  );
}
