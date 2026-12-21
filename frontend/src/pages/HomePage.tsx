import { Link } from 'react-router-dom'
import { ApiStatusCard } from '../components/ApiStatusCard'

export function HomePage() {
  return (
    <div className="page">
      <p className="eyebrow">✦ Assinatura de vinhos e cafés especiais ✦</p>
      <h1 className="page__title">Uma caixa montada pelo seu paladar.</h1>
      <p className="page__intro">
        Cada mês, a curadoria escolhe vinhos e cafés que combinam com o seu perfil sensorial. Você pode trocar
        itens dentro de 48 horas e registrar o que provou no seu diário.
      </p>
      <div className="form__row">
        <Link className="button" to="/catalogo">Ver o catálogo</Link>
        <Link className="button button--ghost" to="/harmonizacao">Harmonizar um prato</Link>
      </div>
      <section className="section" aria-labelledby="estado-api">
        <h2 id="estado-api" className="section__title">Estado do sistema</h2>
        <ApiStatusCard />
      </section>
    </div>
  )
}
