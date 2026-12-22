import { useEffect, useState } from 'react'
import { fetchTastingPhoto } from '../services/tastingService'
import { messageOf } from '../hooks/useAsync'

interface Props {
  entryId: number
  token: string
  refreshKey: number
}

// Mostra a foto de um registro. Cria uma URL local a partir do blob autenticado e a libera ao trocar.
export function TastingPhoto({ entryId, token, refreshKey }: Props) {
  const [url, setUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let objectUrl: string | null = null
    let active = true
    fetchTastingPhoto(token, entryId)
      .then((blob) => {
        if (!active) return
        objectUrl = URL.createObjectURL(blob)
        setUrl(objectUrl)
        setError(null)
      })
      .catch((caught: unknown) => {
        if (active) setError(messageOf(caught))
      })
    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
      setUrl(null)
    }
  }, [entryId, token, refreshKey])

  if (error) return <p className="field__hint">{error}</p>
  if (!url) return <p className="field__hint">Carregando foto…</p>
  return <img src={url} alt="Foto da degustação" className="tasting-photo" />
}
