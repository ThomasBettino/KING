import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import AccountGate from './components/Account.jsx';
import { StoreProvider, useStore } from './lib/store.jsx';
import { listenForInstall } from './lib/platform.js';
import './index.css';

listenForInstall(); // prima del render: Chrome può proporre l'installazione subito

// con gli account (script SQL versione 3) prima si entra e si dice chi si è, poi c'è l'app
function Root() {
  const { access } = useStore();
  return ['checking', 'login', 'claim'].includes(access.status) ? <AccountGate /> : <App />;
}

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <StoreProvider>
      <Root />
    </StoreProvider>
  </React.StrictMode>
);

if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => navigator.serviceWorker.register('./sw.js').catch(() => {}));
}
