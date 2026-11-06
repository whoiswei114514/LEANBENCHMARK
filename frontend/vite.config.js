import { defineConfig } from "vite";

const target = process.env.LEANBENCHMARK_API_PROXY || "http://127.0.0.1:18765";

export function forwardLocalOrigin(proxyRequest, request) {
  // Preserve the backend's CSRF check when the browser is on the local Vite origin.
  try {
    if (new URL(request.headers.origin).host === request.headers.host) {
      proxyRequest.setHeader("Origin", new URL(target).origin);
    }
  } catch {
    // Missing or malformed origins are left for the backend to handle.
  }
}

export default defineConfig({
  server: {
    host: "127.0.0.1",
    port: 5173,
    watch: {
      ignored: ["**/work/**", "**/test-results/**", "**/playwright-report/**"],
    },
    proxy: {
      "/api": {
        target,
        changeOrigin: true,
        timeout: 0,
        proxyTimeout: 0,
        configure(proxy) {
          proxy.on("proxyReq", forwardLocalOrigin);
        },
      },
    },
  },
  optimizeDeps: {
    entries: ["index.html"],
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
