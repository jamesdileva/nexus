import { defineConfig } from '@tauri-apps/cli/config';

// Tauri 2 desktop shell config. Requires the Rust toolchain (cargo) to build.
export default defineConfig({
  productName: 'Nexus',
  version: '0.1.0',
  identifier: 'app.nexus.desktop',
  build: {
    beforeDevCommand: 'npm run dev',
    devUrl: 'http://127.0.0.1:5173',
    beforeBuildCommand: 'npm run build',
    frontendDist: '../dist',
  },
  app: {
    windows: [
      {
        title: 'Nexus',
        width: 1200,
        height: 800,
      },
    ],
    security: {
      csp: null,
    },
  },
});
