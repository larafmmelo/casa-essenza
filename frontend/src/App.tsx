import { ApiStatusCard } from './components/ApiStatusCard'
import './App.css'

function App() {
  return (
    <main className="app">
      <header className="app__header">
        <p className="app__eyebrow">✦ Assinatura de vinhos e cafés especiais ✦</p>
        <h1 className="app__title">CASA ESSENZA</h1>
      </header>
      <ApiStatusCard />
    </main>
  )
}

export default App
