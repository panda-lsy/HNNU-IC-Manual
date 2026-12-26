import React from 'react';
import ReactDOM from 'react-dom/client';
import { HashRouter } from 'react-router-dom';
import App from './App';
import './index.css';
import { documentRoute } from './services/docs';

// Only emitted, manifest-listed /view aliases serve this shell. Convert their URLs
// to shareable hash routes (GitHub Pages needs no catch-all server rewrite).
const {pathname, hash, search} = window.location;
if (pathname.startsWith('/view/')) {
  try {
    const path = decodeURIComponent(pathname.slice(5).replace(/\/$/, ''));
    const anchor = hash ? decodeURIComponent(hash.slice(1)) : (new URLSearchParams(search).get("anchor") || undefined);
    window.history.replaceState(null, '', '/#' + documentRoute(path, anchor));
  } catch { window.history.replaceState(null, '', '/'); }
} else if (hash && !hash.startsWith('#/')) {
  try { window.history.replaceState(null, '', '/#' + documentRoute('/README.md', decodeURIComponent(hash.slice(1)))); }
  catch { window.history.replaceState(null, '', '/'); }
}
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><HashRouter><App /></HashRouter></React.StrictMode>,
);
