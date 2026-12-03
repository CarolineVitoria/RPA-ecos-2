"""Configuração central do RPA de ECOs.

Reúne todos os caminhos, constantes de negócio e segredos num único lugar.
Os segredos (credenciais de login e da API) são lidos de variáveis de
ambiente / arquivo .env, e nunca ficam versionados no código-fonte.
"""

import os

import pandas as pd
import pytesseract
from dotenv import load_dotenv
from win32api import GetSystemMetrics

# ── Diretório raiz do projeto ────────────────────────────────────────────────
# settings.py está em <raiz>/ecos/config/, portanto sobe três níveis.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Carrega variáveis do arquivo .env (se existir) na raiz do projeto.
load_dotenv(os.path.join(BASE_DIR, ".env"))


# ── Caminhos das pastas ───────────────────────────────────────────────────────
PATH_IMAGENS = os.path.join(BASE_DIR, "imagens") + os.sep
PATH_PYTESSERACT = os.path.join(BASE_DIR, "pytesseract")
PATH_ENVIO = os.path.join(BASE_DIR, "ECOS_email")
PATH_TEMPORARIOS = os.path.join(BASE_DIR, "arquivos_temporarios")
PATH_USER_DATA = os.path.join(BASE_DIR, "user_data")

# ── Arquivos Excel esperados após download BEN ────────────────────────────────
EXCEL_NAMES = [
    os.path.join(PATH_TEMPORARIOS, "ECR Managed List_DISPLAY"),
    os.path.join(PATH_TEMPORARIOS, "ECR Managed List_MEDIA"),
    os.path.join(PATH_TEMPORARIOS, "ECR Managed List_PC"),
    os.path.join(PATH_TEMPORARIOS, "ECR Managed List_CARAUD"),
]

ORGGRUP = ["MEDIA", "PC", "CARAUD"]


# ── Regras de validação de ECOs ───────────────────────────────────────────────
SUFIXOS_VALIDOS = ["WZ", "WR", "WP", "BRA"]
COLUNAS_VALIDACAO = ["Suffix", "Change BOM?", "Applied to Manaus?"]

# orgCodes por orgGroup (usados na segunda validação via API).
ORG_CODES_POR_GRUPO = {
    "DISPLAY": ["NW1", "NWE", "NWD", "NWZ", "NWW"],
    "MEDIA": ["NW4", "NWU", "NWX"],
    "PC": ["NWH", "NYE"],
}


# ── API where-used-model (BEN) ────────────────────────────────────────────────
API_BASE_URL = os.getenv("API_BASE_URL", "http://150.150.251.103:8001/api/v1")

# Pausa (segundos) entre requisições consecutivas para não sobrecarregar a API.
API_DELAY = int(os.getenv("API_DELAY", "2"))

# Credenciais do enroll da API (lidas do .env — nunca hardcoded no código).
API_ENROLL_PAYLOAD = {
    "lg_user": os.getenv("API_LG_USER", ""),
    "lg_password": os.getenv("API_LG_PASSWORD", ""),
    "lg_emp_number": os.getenv("API_LG_EMP_NUMBER", ""),
    "lg_pic": os.getenv("API_LG_PIC", ""),
    "key_name": os.getenv("API_KEY_NAME", "User Automation"),
    "ftv_user": os.getenv("API_FTV_USER", ""),
    "ftv_password": os.getenv("API_FTV_PASSWORD", ""),
}


# ── Smart Office (log de execução) ────────────────────────────────────────────
LOG_API_URL = os.getenv("LOG_API_URL", "http://150.150.251.132:8000/api/log/")
RPA_ID = int(os.getenv("RPA_ID", "110"))


# ── Serviço SMTP corporativo (envio de e-mail) ────────────────────────────────
SMTP_ENDPOINT = os.getenv("SMTP_ENDPOINT", "http://150.150.251.41:9300/SMTP")


# ── Configuração de bibliotecas externas (efeito no import) ───────────────────
pytesseract.pytesseract.tesseract_cmd = os.path.join(PATH_PYTESSERACT, "tesseract.exe")

pd.set_option("display.width", None)
pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)


# ── Resolução de tela ─────────────────────────────────────────────────────────
SCREEN_W = GetSystemMetrics(0)
SCREEN_H = GetSystemMetrics(1)


# ── Credenciais de login SSO (lidas do .env) ──────────────────────────────────
def carregar_credenciais():
    """Retorna (usuario, senha, matricula, nascimento) a partir do .env."""
    return (
        os.getenv("SSO_USER", ""),
        os.getenv("SSO_PASSWORD", ""),
        os.getenv("SSO_MATRICULA", ""),
        os.getenv("SSO_NASCIMENTO", ""),
    )


def _parse_lista_emails(valor):
    """Converte uma string 'a@x.com, b@y.com' em lista, ignorando vazios."""
    return [e.strip() for e in (valor or "").split(",") if e.strip()]


# ── Destinatários do relatório (lidos do .env) ────────────────────────────────
def carregar_usuarios():
    """Retorna a lista de destinatários principais (campo 'To') do .env."""
    return _parse_lista_emails(os.getenv("EMAIL_TO", ""))


def carregar_usuarios_cc():
    """Retorna a lista de destinatários em cópia (campo 'CC') do .env."""
    return _parse_lista_emails(os.getenv("EMAIL_CC", ""))
