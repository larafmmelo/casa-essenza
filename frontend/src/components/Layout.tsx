import { Coffee, Disc3, Flame, Home, LayoutDashboard, LogIn, LogOut, Sparkles, Wine, BookOpen, ClipboardList, Package, Timer } from 'lucide-react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { useBrewTimer } from '../hooks/useBrewTimer'
import { formatClock } from '../features/brew/timer'
import './Layout.css'

export function Layout() {
  const { user, status, logout } = useAuth()
  const navigate = useNavigate()
  const { running, elapsedSeconds, productName, productId } = useBrewTimer()

  function handleLogout() {
    logout()
    navigate('/')
  }

  return (
    <div className="shell">
      <a className="skip-link" href="#conteudo">Pular para o conteúdo</a>
      <header className="shell__header">
        <NavLink to="/" className="brand" aria-label="CASA ESSENZA, página inicial">
          <span className="brand__mark" aria-hidden="true">✦</span>
          <span className="brand__name">CASA ESSENZA</span>
        </NavLink>

        <nav className="nav" aria-label="Principal">
          <NavLink to="/" end><Home size={16} aria-hidden="true" /> Início</NavLink>
          <NavLink to="/catalogo"><Wine size={16} aria-hidden="true" /> Catálogo</NavLink>
          <NavLink to="/harmonizacao"><Sparkles size={16} aria-hidden="true" /> Harmonização</NavLink>
          <NavLink to="/playlist"><Disc3 size={16} aria-hidden="true" /> Playlist</NavLink>
          {status === 'authenticated' && (
            <>
              <NavLink to="/paladar"><Flame size={16} aria-hidden="true" /> Paladar</NavLink>
              <NavLink to="/assinatura"><Package size={16} aria-hidden="true" /> Assinatura</NavLink>
              <NavLink to="/diario"><BookOpen size={16} aria-hidden="true" /> Diário</NavLink>
              <NavLink to="/sommelier"><ClipboardList size={16} aria-hidden="true" /> Sommelier</NavLink>
            </>
          )}
          {user?.role === 'ADMIN' && (
            <NavLink to="/admin"><LayoutDashboard size={16} aria-hidden="true" /> Painel</NavLink>
          )}
        </nav>

        <div className="shell__session">
          {status === 'authenticated' && user ? (
            <>
              <span className="shell__user">Olá, {user.full_name.split(' ')[0]}</span>
              <button type="button" className="button button--ghost" onClick={handleLogout}>
                <LogOut size={16} aria-hidden="true" /> Sair
              </button>
            </>
          ) : (
            <NavLink to="/entrar" className="button button--ghost"><LogIn size={16} aria-hidden="true" /> Entrar</NavLink>
          )}
        </div>
      </header>

      {running && productId !== null && (
        <Link className="timer-banner" to={`/cafes/${productId}/preparo`}>
          <Timer size={16} aria-hidden="true" />
          <span>Extração em andamento: {productName} · {formatClock(elapsedSeconds)}</span>
        </Link>
      )}

      <main id="conteudo" className="shell__main">
        <Outlet />
      </main>

      <footer className="shell__footer">
        <p>Produto fictício de demonstração. Dados de catálogo, preços e pagamentos são simulados.</p>
        <p className="shell__footer-mark"><Coffee size={14} aria-hidden="true" /> Vinhos e cafés com identidade própria.</p>
      </footer>
    </div>
  )
}
