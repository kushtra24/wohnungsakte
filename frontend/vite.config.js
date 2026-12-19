import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// In development the FastAPI app on :8000 answers the API and the pages that are not in Vue yet.
const backend = ['/api', '/documents', '/afa', '/chat', '/e1', '/labels', '/notes', '/photos']

export default defineConfig({
  base: '/app/',
  plugins: [vue(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: { proxy: Object.fromEntries(backend.map((path) => [path, 'http://localhost:8000'])) },
})
