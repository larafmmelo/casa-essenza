import { Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { StateMessage } from './components/StateMessage'
import { AdminPage } from './pages/AdminPage'
import { AuthLoginRedirect } from './pages/AuthRedirect'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { BrewTimerPage } from './pages/BrewTimerPage'
import { CatalogPage } from './pages/CatalogPage'
import { HomePage } from './pages/HomePage'
import { PairingPage } from './pages/PairingPage'
import { PalatePage } from './pages/PalatePage'
import { PlaylistPage } from './pages/PlaylistPage'
import { SommelierPage } from './pages/SommelierPage'
import { SubscriptionPage } from './pages/SubscriptionPage'
import { TastingPage } from './pages/TastingPage'
import './pages/pages.css'
import './App.css'

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="entrar" element={<AuthLoginRedirect><LoginPage /></AuthLoginRedirect>} />
        <Route path="cadastro" element={<AuthLoginRedirect><RegisterPage /></AuthLoginRedirect>} />
        <Route path="catalogo" element={<CatalogPage />} />
        <Route path="harmonizacao" element={<PairingPage />} />
        <Route path="cafes/:productId/preparo" element={<BrewTimerPage />} />
        <Route path="playlist" element={<PlaylistPage />} />

        <Route element={<RequireAuth />}>
          <Route path="paladar" element={<PalatePage />} />
          <Route path="assinatura" element={<SubscriptionPage />} />
          <Route path="diario" element={<TastingPage />} />
          <Route path="sommelier" element={<SommelierPage />} />
        </Route>

        <Route element={<RequireAuth role="ADMIN" />}>
          <Route path="admin" element={<AdminPage />} />
        </Route>

        <Route
          path="*"
          element={<StateMessage tone="empty" title="Esta página não existe." />}
        />
      </Route>
    </Routes>
  )
}

export default App
