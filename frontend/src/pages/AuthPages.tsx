import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { messageOf } from '../hooks/useAsync'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: string } | null)?.from ?? '/'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<{ email?: string; password?: string }>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: typeof errors = {}
    if (!EMAIL_PATTERN.test(email.trim())) nextErrors.email = 'Informe um e-mail válido, como nome@exemplo.com.'
    if (!password) nextErrors.password = 'Digite sua senha.'
    setErrors(nextErrors)
    setSubmitError(null)
    if (Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate(from, { replace: true })
    } catch (error) {
      setSubmitError(messageOf(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="page">
      <h1 className="page__title">Entrar</h1>
      <form className="form" onSubmit={handleSubmit} noValidate>
        {submitError && <p className="feedback feedback--error" role="alert">{submitError}</p>}
        <label className="field">
          <span className="field__label">E-mail</span>
          <input type="email" name="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? 'erro-email' : undefined} />
          {errors.email && <span id="erro-email" className="field__error">{errors.email}</span>}
        </label>
        <label className="field">
          <span className="field__label">Senha</span>
          <input type="password" name="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={Boolean(errors.password)} aria-describedby={errors.password ? 'erro-senha' : undefined} />
          {errors.password && <span id="erro-senha" className="field__error">{errors.password}</span>}
        </label>
        <div className="form__row">
          <button className="button" type="submit" disabled={submitting}>{submitting ? 'Entrando…' : 'Entrar'}</button>
          <Link to="/cadastro">Ainda não tenho conta</Link>
        </div>
      </form>
    </div>
  )
}

export function RegisterPage() {
  const { signUp } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}
    if (fullName.trim().length < 2) nextErrors.fullName = 'Informe seu nome completo.'
    if (!EMAIL_PATTERN.test(email.trim())) nextErrors.email = 'Informe um e-mail válido.'
    if (password.length < 8) nextErrors.password = 'A senha precisa ter pelo menos 8 caracteres.'
    if (confirmation !== password) nextErrors.confirmation = 'As senhas não são iguais.'
    setErrors(nextErrors)
    setSubmitError(null)
    if (Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    try {
      await signUp(fullName.trim(), email.trim(), password)
      navigate('/assinatura', { replace: true })
    } catch (error) {
      setSubmitError(messageOf(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="page">
      <h1 className="page__title">Criar conta</h1>
      <p className="page__intro">A conta é de assinante. Depois do cadastro, você configura o seu perfil de paladar.</p>
      <form className="form" onSubmit={handleSubmit} noValidate>
        {submitError && <p className="feedback feedback--error" role="alert">{submitError}</p>}
        <label className="field">
          <span className="field__label">Nome completo</span>
          <input name="full_name" autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} aria-invalid={Boolean(errors.fullName)} />
          {errors.fullName && <span className="field__error">{errors.fullName}</span>}
        </label>
        <label className="field">
          <span className="field__label">E-mail</span>
          <input type="email" name="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={Boolean(errors.email)} />
          {errors.email && <span className="field__error">{errors.email}</span>}
        </label>
        <label className="field">
          <span className="field__label">Senha</span>
          <input type="password" name="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={Boolean(errors.password)} aria-describedby="dica-senha" />
          <span id="dica-senha" className="field__hint">Mínimo de 8 caracteres.</span>
          {errors.password && <span className="field__error">{errors.password}</span>}
        </label>
        <label className="field">
          <span className="field__label">Confirmar senha</span>
          <input type="password" name="confirmation" autoComplete="new-password" value={confirmation} onChange={(e) => setConfirmation(e.target.value)} aria-invalid={Boolean(errors.confirmation)} />
          {errors.confirmation && <span className="field__error">{errors.confirmation}</span>}
        </label>
        <div className="form__row">
          <button className="button" type="submit" disabled={submitting}>{submitting ? 'Criando conta…' : 'Criar conta'}</button>
          <Link to="/entrar">Já tenho conta</Link>
        </div>
      </form>
    </div>
  )
}
