import { useEffect, useState } from 'react';

// Small fetch wrapper. Cookies are sent automatically (same origin via the
// Vite proxy in dev, and via FastAPI itself in production).
export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await res.json();
  } catch {
    /* empty or non-JSON body */
  }

  if (!res.ok) {
    let message = 'Something went wrong. Please try again.';
    if (typeof data?.detail === 'string') message = data.detail;
    else if (res.status === 422) message = 'Please check the form fields.';
    throw Object.assign(new Error(message), { status: res.status });
  }
  return data;
}

// GET helper for pages. Returns { data, error, reload }.
// data/error are null while a new path is loading, so a page never shows
// the previous repo's data for a moment.
export function useApi(path) {
  const [state, setState] = useState({ data: null, error: null, path });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api(path)
      .then((data) => !cancelled && setState({ data, error: null, path }))
      .catch((error) => !cancelled && setState({ data: null, error, path }));
    return () => {
      cancelled = true;
    };
  }, [path, tick]);

  const stale = state.path !== path;
  return {
    data: stale ? null : state.data,
    error: stale ? null : state.error,
    reload: () => setTick((t) => t + 1),
  };
}

// "2026-11-19T13:22:00Z" -> "19 Nov 2026, 13:22"
export function formatDate(iso) {
  return new Date(iso).toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
