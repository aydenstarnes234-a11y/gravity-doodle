import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

// Two builds of the same React app:
// - default: served by Flask at /app/, talking to the Python API (`npm run build`). In dev (`npm run dev`), /api is proxied to Flask.
// - artifact: a Claude page with no server; `api` is swapped for src/artifact/api.ts (`npm run build:artifact`).
export default defineConfig(({ mode }) => {
  const artifact = mode === 'artifact';
  return {
    base: artifact ? './' : '/app/',
    plugins: [react(), tailwindcss()],
    resolve: artifact
      ? { alias: [{ find: /^(\.\.?\/)+api$/, replacement: fileURLToPath(new URL('./src/artifact/api.ts', import.meta.url)) }] }
      : undefined,
    build: artifact ? { outDir: 'dist-artifact', emptyOutDir: true } : undefined,
    server: {
      port: 5173,
      proxy: { '/api': 'http://127.0.0.1:5000' },
    },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: ['./src/test-setup.ts'],
    },
  };
});
