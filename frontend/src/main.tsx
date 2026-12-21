import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App.tsx'
import { AuthProvider } from './context/AuthProvider'
import { BrewTimerProvider } from './context/BrewTimerProvider'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <BrewTimerProvider>
          <App />
        </BrewTimerProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)
