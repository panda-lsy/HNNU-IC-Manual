import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
export default defineConfig({
 plugins:[react()],
 resolve:{alias:{'@':path.resolve(__dirname,'./src')}},
 publicDir:false,
 build:{assetsDir:'marki-assets',sourcemap:false},
 server:{host:'127.0.0.1'}
});
