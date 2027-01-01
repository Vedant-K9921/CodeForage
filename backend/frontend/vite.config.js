import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 127.0.0.1 (not "localhost") on purpose: on Windows, Node may resolve
// localhost to IPv6 (::1) while uvicorn listens on IPv4 only.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
});
