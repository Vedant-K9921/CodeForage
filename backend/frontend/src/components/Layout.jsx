import { Outlet } from 'react-router-dom';
import Navbar from './Navbar';

// Replaces base.html: navbar on top, page in the middle, footer at the bottom.
export default function Layout() {
  return (
    <>
      <Navbar />
      <main className="container">
        <Outlet />
      </main>
      <footer className="footer">CodeForage - Code Storage</footer>
    </>
  );
}
