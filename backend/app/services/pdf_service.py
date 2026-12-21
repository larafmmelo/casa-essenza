from datetime import date
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.models.subscription import Subscription
from app.services.pricing import BOX_DESCRIPTION, SubscriptionQuote, format_brl

LEFT_MARGIN = 50
LINE_HEIGHT = 18


def build_subscription_summary_pdf(subscription: Subscription, subscriber_name: str, quote: SubscriptionQuote) -> bytes:
    """Resumo da assinatura em PDF. Usa apenas fontes padrão do ReportLab, sem arquivos externos."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    _, page_height = A4
    y = page_height - 70

    def line(text: str, font: str = "Helvetica", size: int = 11, gap: float = LINE_HEIGHT) -> None:
        nonlocal y
        pdf.setFont(font, size)
        pdf.drawString(LEFT_MARGIN, y, text)
        y -= gap

    line("CASA ESSENZA", font="Helvetica-Bold", size=20, gap=28)
    line("Resumo da assinatura", font="Helvetica-Bold", size=14, gap=30)

    line(f"Assinatura nº {subscription.id}", font="Helvetica-Bold")
    line(f"Assinante: {subscriber_name}")
    line(f"Plano: {_plan_label(subscription.plan)}")
    line(f"Periodicidade: {_frequency_label(subscription.frequency)}")
    line(f"Situação: {_status_label(subscription.status)}", gap=28)

    line("Box", font="Helvetica-Bold")
    line(BOX_DESCRIPTION[subscription.plan], gap=28)

    line("Cupom", font="Helvetica-Bold")
    line(f"Produtos (por caixa)............ {format_brl(quote.products_cents)}")
    line(f"Desconto da periodicidade....... -{format_brl(quote.discount_cents)}")
    line(f"Frete (por caixa)............... {format_brl(quote.shipping_cents)}")
    line(f"Total por caixa................. {format_brl(quote.box_total_cents)}")
    line(f"Caixas no ciclo................. {quote.boxes_per_cycle}")
    line(f"Total do ciclo.................. {format_brl(quote.cycle_total_cents)}", font="Helvetica-Bold", gap=28)

    line(f"Próxima cobrança: {_format_date(subscription.next_billing_date)}", font="Helvetica-Bold", gap=40)
    line("Documento de demonstração. Dados fictícios: nenhuma cobrança real foi feita.", font="Helvetica-Oblique", size=9)

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _plan_label(plan: str) -> str:
    return {"WINE": "Vinhos", "COFFEE": "Cafés especiais", "DUO": "Duo (vinhos + cafés)"}[plan]


def _frequency_label(frequency: str) -> str:
    return {"MONTHLY": "Mensal", "SEMIANNUAL": "Semestral", "ANNUAL": "Anual"}[frequency]


def _status_label(status: str) -> str:
    return {"ATIVA": "Ativa", "PAUSADA": "Pausada", "CANCELADA": "Cancelada"}[status]


def _format_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")
