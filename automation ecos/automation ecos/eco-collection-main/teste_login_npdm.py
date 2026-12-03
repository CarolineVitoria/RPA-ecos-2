"""Teste focado: login + NPDM, reaproveitando o juncao.xlsx já gerado.

Pula Outlook e BEN. Lê as ECOs do arquivo arquivos_temporarios/juncao.xlsx
(gerado numa execução anterior), faz login nos sistemas e executa o NPDM
(extração dos CSVs + download dos HTMLs com a nova lógica ordenada).

Uso:
    python teste_login_npdm.py
"""

import os
from time import sleep

import pandas as pd

from ecos.config.settings import PATH_TEMPORARIOS
from ecos.infra.browser import iniciar_driver
from ecos.services.auth import realizar_login
from ecos.services.npdm import ecos_html_download, executar_npdm


def _carregar_eco_pesquisa():
    """Lê o juncao.xlsx e retorna a string de ECOs separadas por vírgula,
    na mesma ordem do arquivo (igual ao que juntar_com_ben produz)."""
    caminho = os.path.join(PATH_TEMPORARIOS, "juncao.xlsx")
    if not os.path.exists(caminho):
        raise FileNotFoundError(f"juncao.xlsx não encontrado: {caminho}")

    df = pd.read_excel(caminho)
    ecos = df["Common ECO No"].dropna().astype(str).str.strip()
    ecos = ecos[ecos != ""]
    return ",".join(ecos)


def main():
    eco_pesquisa = _carregar_eco_pesquisa()
    qtd = len([e for e in eco_pesquisa.split(",") if e.strip()])
    print(f"ECOs carregadas do juncao.xlsx: {qtd}")

    # ── 1. Navegador ───────────────────────────────────────────────────────────
    driver = iniciar_driver()
    sleep(2)

    # ── 2. Login SSO + OTP + Captcha ───────────────────────────────────────────
    realizar_login(driver)
    # Pausa para eventuais ações manuais pós-login (mesmo papel do sleep do pipeline).
    sleep(5)

    # ── 3. NPDM: extração + download dos HTMLs ─────────────────────────────────
    executar_npdm(driver, eco_pesquisa)
    sleep(2)

    ecos_html_download(driver, eco_pesquisa)

    print("\nTeste login + NPDM finalizado. O navegador foi mantido aberto "
          "para inspeção. Feche-o manualmente quando terminar.")


if __name__ == "__main__":
    main()
