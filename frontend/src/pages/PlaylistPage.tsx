import { useEffect, useState } from 'react'
import { Pause, Play, SkipBack, SkipForward } from 'lucide-react'
import { StateMessage } from '../components/StateMessage'
import { messageOf, useAsync } from '../hooks/useAsync'
import { fetchPlaylist } from '../services/experienceService'
import { occasionOptions } from '../lib/labels'
import type { PlaylistTrack } from '../types/api'

// Duração de cada faixa de demonstração. Não há áudio: a barra só mostra o andamento simulado.
const DEMO_SECONDS = 30

export function PlaylistPage() {
  const tracks = useAsync(() => fetchPlaylist(), [])
  return (
    <div className="page">
      <p className="eyebrow">Playlist de harmonização</p>
      <h1 className="page__title">Trilha para cada ocasião</h1>
      <p className="page__intro">
        Estas faixas são de demonstração: títulos e artistas são fictícios e não há áudio. Quando houver links autorizados, eles aparecem na ficha de cada faixa.
      </p>
      {tracks.loading && <StateMessage tone="loading" title="Carregando a playlist…" />}
      {tracks.error && <StateMessage tone="error" title="Não consegui carregar a playlist.">{messageOf(tracks.error)}</StateMessage>}
      {tracks.data && tracks.data.length === 0 && <StateMessage tone="empty" title="Nenhuma faixa cadastrada ainda." />}
      {tracks.data && tracks.data.length > 0 && <Player tracks={tracks.data} />}
    </div>
  )
}

function Player({ tracks }: { tracks: PlaylistTrack[] }) {
  // Índice e andamento ficam juntos: a troca de faixa é uma transição pura, sem efeito colateral.
  const [state, setState] = useState({ index: 0, progress: 0 })
  const [playing, setPlaying] = useState(false)
  const track = tracks[state.index]
  const progress = state.progress

  useEffect(() => {
    if (!playing) return undefined
    const id = window.setInterval(() => {
      setState((current) =>
        current.progress + 1 >= DEMO_SECONDS
          ? { index: (current.index + 1) % tracks.length, progress: 0 }
          : { ...current, progress: current.progress + 1 },
      )
    }, 1000)
    return () => window.clearInterval(id)
  }, [playing, tracks.length])

  function go(next: number) {
    setState({ index: (next + tracks.length) % tracks.length, progress: 0 })
  }

  const index = state.index
  const occasion = occasionOptions.find((option) => option.value === track.occasion)?.label

  return (
    <div className="two-col">
      <section className="player" aria-label="Mini-player da playlist de demonstração">
        <div className="player__screen">
          <p className="player__artist">Demonstração · {index + 1} de {tracks.length}</p>
          <p className="player__track">{track.title}</p>
          <p className="player__artist">{track.artist}</p>
        </div>
        <div className="player__bar" role="progressbar" aria-label="Andamento da demonstração" aria-valuemin={0} aria-valuemax={DEMO_SECONDS} aria-valuenow={progress}>
          <div className="player__fill" style={{ width: `${(progress / DEMO_SECONDS) * 100}%` }} />
        </div>
        <div className="player__controls">
          <button type="button" className="button button--small button--ghost" onClick={() => go(index - 1)} aria-label="Faixa anterior"><SkipBack size={16} aria-hidden="true" /></button>
          {playing ? (
            <button type="button" className="button button--small" onClick={() => setPlaying(false)} aria-label="Pausar"><Pause size={16} aria-hidden="true" /> Pausar</button>
          ) : (
            <button type="button" className="button button--small" onClick={() => setPlaying(true)} aria-label="Tocar"><Play size={16} aria-hidden="true" /> Tocar</button>
          )}
          <button type="button" className="button button--small button--ghost" onClick={() => go(index + 1)} aria-label="Próxima faixa"><SkipForward size={16} aria-hidden="true" /></button>
        </div>
        <p className="player__note">Sem áudio: demonstração visual apenas.</p>
      </section>

      <section className="section" style={{ borderTop: 0, paddingTop: 0 }} aria-labelledby="faixas">
        <h2 id="faixas" className="section__title">Faixas</h2>
        <ol style={{ paddingLeft: '1.2rem', margin: 0, display: 'grid', gap: 'var(--space-2)' }}>
          {tracks.map((item, position) => (
            <li key={item.id}>
              <button type="button" className="chip" aria-pressed={position === index} onClick={() => go(position)}>
                {item.title}
              </button>
              <span className="field__hint"> · {occasionOptions.find((o) => o.value === item.occasion)?.label ?? 'Geral'}</span>
            </li>
          ))}
        </ol>
        {occasion && <p className="field__hint">Ocasião desta faixa: {occasion}.</p>}
      </section>
    </div>
  )
}
