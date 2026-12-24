import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Forward /api to the local bench, so the browser sees one origin and no CORS setup is needed.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        headers: { 'X-Frappe-Site-Name': process.env.FRAPPE_SITE ?? 'saitdesk.localhost' },
      },
    },
  },
});
