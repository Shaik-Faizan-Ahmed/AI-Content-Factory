import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    watch: {
      // Static video/image assets don't need HMR watching, and on Windows
      // a locked file in here (e.g. mid-copy, open in a viewer, AV scan)
      // crashes the whole dev server with an uncaught EBUSY error.
      ignored: ['**/public/videos/**', '**/public/images/**'],
    },
  },
})
