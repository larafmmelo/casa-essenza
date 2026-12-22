import type { ReactNode } from 'react'
import './StateMessage.css'

type Tone = 'loading' | 'error' | 'empty' | 'success'

interface Props {
  tone: Tone
  title: string
  children?: ReactNode
  action?: ReactNode
}

// Mensagem padrão para carregamento, erro, ausência de dados e sucesso. Usa role="status" ou "alert"
// para que leitores de tela anunciem a mudança.
export function StateMessage({ tone, title, children, action }: Props) {
  const role = tone === 'error' ? 'alert' : 'status'
  return (
    <div className={`state state--${tone}`} role={role}>
      <p className="state__title">{title}</p>
      {children && <div className="state__body">{children}</div>}
      {action && <div className="state__action">{action}</div>}
    </div>
  )
}
