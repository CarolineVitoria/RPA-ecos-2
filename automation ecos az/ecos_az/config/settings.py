"""Configuração central da RPA de ECOs AZ (segredos sempre via .env)."""

import os

from dotenv import load_dotenv

# settings.py está em <raiz>/ecos_az/config/, portanto sobe três níveis.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, ".env"))


# ── Caminhos ──────────────────────────────────────────────────────────────────
PATH_IMAGENS = os.path.join(BASE_DIR, "imagens") + os.sep
PATH_PYTESSERACT = os.path.join(BASE_DIR, "pytesseract")
PATH_ENVIO = os.path.join(BASE_DIR, "ECOS_email")
PATH_TEMPORARIOS = os.path.join(BASE_DIR, "arquivos_temporarios")
PATH_USER_DATA = os.path.join(BASE_DIR, "user_data")

for _pasta in (PATH_ENVIO, PATH_TEMPORARIOS):
    os.makedirs(_pasta, exist_ok=True)


# ── Regras de negócio ─────────────────────────────────────────────────────────
# Campo do ECO CONTROL -> coluna do export do NPDM (ECO AZ).
CAMPOS_CSV = {
    "az_eco_no": "ECO No",
    "change_reason2": "Change Reason",
    "az_eco_creation_date": "Creation Date",
    "effective_date": "Effective Date",
    "second_aprov_rd_finish_1": "Approved Date",
    "change_reason_az": "Title",
}
CAMPOS_DATA = {"az_eco_creation_date", "effective_date", "second_aprov_rd_finish_1"}

# Campos que vêm do HTML de detalhes da ECO AZ.
CAMPOS_HTML = ("change_bom_az", "model_az")

CAMPOS_AZ = (*CAMPOS_CSV, *CAMPOS_HTML)

# Site da ECO AZ -> OBU, usado quando o 'Primary Doc/Part' não traz a ORG
# (ex.: "...@GLZ.ESSP_NWD"). Só entram os pares confirmados nas amostras.
# 'AZ_LCD TV Division(SP)' atende mais de uma ORG e fica de fora de propósito.
SITE_PARA_OBU = {
    "AZ_OLED TV Division(SP)": "NWD",
    "AZ_OLZ Export Product Division": "NWZ",
}

STATUS_IGNORADOS = {"CANCELLED", "TO BE CANCELLED"}
DIAS_PENDENCIA = int(os.getenv("DIAS_PENDENCIA") or 90)

# Quantidade de ECOs por busca no NPDM.
TAMANHO_LOTE = 50
NPDM_XPATH_ORIGIN_ECO = os.getenv("NPDM_XPATH_ORIGIN_ECO", "").strip()


# ── Serviços externos ─────────────────────────────────────────────────────────
ECO_CONTROL_API_BASE_URL = os.getenv("ECO_CONTROL_API_BASE_URL", "").rstrip("/")
ECO_CONTROL_EMAIL = os.getenv("ECO_CONTROL_EMAIL", "")
ECO_CONTROL_PASSWORD = os.getenv("ECO_CONTROL_PASSWORD", "")

LOG_API_URL = os.getenv("LOG_API_URL", "http://150.150.251.132:8000/api/log/")
RPA_ID = os.getenv("RPA_ID", "").strip()
SMTP_ENDPOINT = os.getenv("SMTP_ENDPOINT", "http://150.150.251.41:9300/SMTP")


def carregar_credenciais():
    """Retorna (usuario, senha, matricula, nascimento) a partir do .env."""
    return (
        os.getenv("SSO_USER", ""),
        os.getenv("SSO_PASSWORD", ""),
        os.getenv("SSO_MATRICULA", ""),
        os.getenv("SSO_NASCIMENTO", ""),
    )


def _parse_lista_emails(valor):
    return [e.strip() for e in (valor or "").split(",") if e.strip()]


def carregar_usuarios():
    """Destinatários principais (campo 'To')."""
    return _parse_lista_emails(os.getenv("EMAIL_TO", ""))


def carregar_usuarios_cc():
    """Destinatários em cópia (campo 'CC')."""
    return _parse_lista_emails(os.getenv("EMAIL_CC", ""))
