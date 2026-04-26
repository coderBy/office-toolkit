import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  base: './', // Important for pywebview to load assets using relative paths
  build: {
    outDir: 'dist',
    emptyOutDir: true
  }
})
