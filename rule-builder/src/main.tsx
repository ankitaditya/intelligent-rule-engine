import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Provider } from 'react-redux'
import './index.css'
import './styles/theme.css'
import { ThemeProvider } from './context/ThemeContext'
import { PublicClientApplication } from "@azure/msal-browser";
import { MsalProvider } from "@azure/msal-react";
import { store } from './store'

import App from './App.tsx'
// main.tsx / index.tsx
import './components/vscode/index.tsx'
import { msalConfig } from "./authConfig";
const msalInstance = new PublicClientApplication(msalConfig);



createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <MsalProvider instance={msalInstance}>
      <ThemeProvider>
        <App />
      </ThemeProvider>
      </MsalProvider>
    </Provider>
  </StrictMode>,
)
