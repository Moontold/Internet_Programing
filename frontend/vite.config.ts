import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const VENDOR_CHUNKS: [string, RegExp][] = [
  ['calendar', /[\\/]node_modules[\\/](@fullcalendar|preact)[\\/]/],
  ['mantine', /[\\/]node_modules[\\/](@mantine|@floating-ui|react-remove-scroll|react-textarea-autosize)/],
  ['markdown', /[\\/]node_modules[\\/](react-markdown|remark-|micromark|mdast-|hast-|unist-|unified|vfile|property-information)/],
  ['react', /[\\/]node_modules[\\/](react|react-dom|react-router|react-router-dom|@remix-run|scheduler)[\\/]/],
];

const vendorChunk = (id: string) => VENDOR_CHUNKS.find(([, pattern]) => pattern.test(id))?.[0];

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: { manualChunks: vendorChunk },
    },
  },
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://localhost:8000', changeOrigin: false } },
  },
});
