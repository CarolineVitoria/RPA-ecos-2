"""Orquestrador do RPA de coleta e validação de ECOs.

Executa, em sequência, todas as etapas do processo: login, leitura do
Outlook, download no BEN, extração no NPDM, geração do relatório, as duas
validações (HTML e via API), envio do e-mail e limpeza.
"""

from time import sleep

from ecos.cleanup import executar_cleanup
from ecos.infra.browser import iniciar_driver
from ecos.processing.ben_merge import juntar_com_ben, juntar_csv_npdm
from ecos.processing.email_parsing import processar_emails
from ecos.processing.report import gerar_relatorio
from ecos.processing.validation import validar_ecos, validar_ecos_manuais_via_api
from ecos.services.auth import realizar_login
from ecos.services.ben import executar_ben
from ecos.services.email_sender import enviar_relatorio
from ecos.services.npdm import ecos_html_download, executar_npdm
from ecos.services.outlook import marcar_emails_como_lidos, processar_outlook


def run():
    """Executa o pipeline completo do RPA."""
    # ── 1. Inicializa o navegador ──────────────────────────────────────────────
    driver = iniciar_driver()
    sleep(2)

    # ── 2. Realiza login SSO + OTP + Captcha ───────────────────────────────────
    realizar_login(driver)
    sleep(5)

    # ── 3. Lê e-mails não lidos no Outlook ─────────────────────────────────────
    lista_emails = processar_outlook(driver)
    sleep(2)

    # ── 4. Baixa arquivos ECR via BEN ──────────────────────────────────────────
    executar_ben(driver)
    sleep(2)

    # ── 5. Processa e-mails e junta com BEN ────────────────────────────────────
    df_emails = processar_emails(lista_emails)
    result_dataframe, eco_pesquisa = juntar_com_ben(df_emails)
    sleep(2)

    # ── 6. Extrai dados do NPDM ─────────────────────────────────────────────────
    executar_npdm(driver, eco_pesquisa)
    sleep(2)

    # ── 6.1. Baixa os HTMLs das ECOs (usa a ordem do TV.csv) ───────────────────
    # IMPORTANTE: roda antes de juntar_csv_npdm(), que consome/renomeia o TV.csv.
    ecos_html_download(driver, eco_pesquisa)
    sleep(2)

    # ── 7. Junta CSVs TV + CAR do NPDM ─────────────────────────────────────────
    juntar_csv_npdm()
    sleep(2)

    # ── 8. Gera relatório Excel final ───────────────────────────────────────────
    gerar_relatorio(result_dataframe)
    sleep(2)

    lista_ecos = [e.strip() for e in eco_pesquisa.split(",") if e.strip()]

    # ── 8.1. Primeira validação (gera/atualiza o arquivo do dia) ───────────────
    caminho_arquivo = validar_ecos(lista_ecos_original=lista_ecos)
    sleep(2)

    # ── 8.2. Segunda validação: revisa via API as ECOs em análise manual ───────
    validar_ecos_manuais_via_api(caminho_arquivo_dia=caminho_arquivo)
    sleep(2)

    # ── 9. Marca e-mails como lidos ─────────────────────────────────────────────
    marcar_emails_como_lidos(driver)
    sleep(2)

    # ── 10. Envia e-mail com relatório anexado ──────────────────────────────────
    enviar_relatorio(driver, caminho_arquivo)
    sleep(2)

    # ── 11. Limpeza de arquivos temporários + log ──────────────────────────────
    executar_cleanup()
    sleep(2)

    # ── 12. Encerra o navegador ─────────────────────────────────────────────────
    driver.quit()
    print("RPA finalizado com sucesso.")
