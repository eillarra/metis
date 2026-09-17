import * as fs from 'fs';
import { resolve } from 'path';

import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import { quasar, transformAssetUrls } from '@quasar/vite-plugin';

// Recursively find all main.ts files under ./vue/src/apps and build entries
function findMainEntries(dir: string, entries: Record<string, string> = {}) {
  const files = fs.readdirSync(dir, { withFileTypes: true });
  for (const file of files) {
    const fullPath = resolve(dir, file.name);
    if (file.isDirectory()) {
      findMainEntries(fullPath, entries);
    } else if (file.name === 'main.ts') {
      // Generate a unique key based on the full path relative to ./vue/src/apps
      const relPath = fullPath.replace(resolve(import.meta.dirname, './vue/src/apps') + '/', '');
      const pathParts = relPath.split('/');
      // Remove the 'main.ts' part from the end
      pathParts.pop();
      // Create a key using the folder structure
      const entryKey = pathParts.join('-');
      entries[entryKey] = fullPath;
    }
  }
  return entries;
}

const appsToBuild = findMainEntries(resolve(import.meta.dirname, './vue/src/apps'));

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    vue({
      template: { transformAssetUrls },
    }),
    quasar({
      sassVariables: resolve(import.meta.dirname, './vue/src/assets/quasar-variables.scss'),
    }),
  ],
  root: resolve('./vue/src'),
  cacheDir: resolve(import.meta.dirname, 'node_modules/.vite'),
  base: '/static/vite/',
  server: {
    host: 'localhost',
    port: 5173,
    open: false,
    watch: {
      usePolling: true,
      disableGlobbing: false,
    },
    fs: {
      allow: ['..'],
    },
    origin: 'http://localhost:5173',
  },
  resolve: {
    extensions: ['.vue', '.ts', '.js', '.json'],
    alias: {
      '@': resolve(import.meta.dirname, './vue/src'),
    },
  },
  build: {
    outDir: resolve('./vue/dist'),
    assetsDir: '',
    manifest: 'manifest.json',
    emptyOutDir: true,
    target: 'es2020',
    rollupOptions: {
      input: appsToBuild,
      output: {
        chunkFileNames: undefined,
        manualChunks(id) {
          if (id.includes('node_modules/axios') || id.includes('node_modules/@sentry')) return 'helpers';
          if (id.includes('node_modules/quasar')) return 'quasar';
          if (id.includes('node_modules/lodash') || id.includes('node_modules/date-fns')) return 'utils';
          if (
            id.includes('node_modules/vue/') ||
            id.includes('node_modules/vue-router') ||
            id.includes('node_modules/pinia') ||
            id.includes('node_modules/vue-i18n')
          )
            return 'vue';
        },
      },
    },
  },
  define: {
    __VUE_I18N_FULL_INSTALL__: true,
    __VUE_I18N_LEGACY_API__: false,
    __INTLIFY_PROD_DEVTOOLS__: false,
  },
  test: {
    globals: true,
    environment: 'happy-dom',
    pool: 'vmThreads',
    fsModuleCache: true,
    include: ['**/__tests__/**/*.{test,spec}.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html', 'lcov'],
      reportsDirectory: resolve(import.meta.dirname, '.coverage_ts'),
    },
  },
});
