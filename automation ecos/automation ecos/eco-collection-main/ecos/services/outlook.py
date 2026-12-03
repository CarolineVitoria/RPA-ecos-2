"""Leitura de e-mails não lidos no Outlook web."""

from time import sleep

import pyautogui as pyt
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ecos.config.settings import SCREEN_H, SCREEN_W
from ecos.infra.browser import switch


def _abrir_outlook(driver):
    """Abre o Outlook em nova aba e aguarda carregamento."""
    try:
        driver.switch_to.new_window()
        driver.get("https://outlook.office.com/mail/")
        driver.switch_to.window(driver.window_handles[1])
        print("Outlook abriu com sucesso.")
    except Exception:
        print("Tentando abrir Outlook novamente...")
        sleep(2)
        driver.switch_to.new_window()
        driver.get("https://outlook.office.com/mail/")
        driver.switch_to.window(driver.window_handles[1])

    pyt.press("esc")
    driver.refresh()
    sleep(20)


def _fechar_banner_encaminhamento(driver):
    """Fecha o banner de encaminhamento se existir."""
    try:
        driver.find_element(
            By.XPATH, "/html/body/div[8]/div/div[1]/button/span/i"
        ).click()
    except Exception:
        print("Caixa 'encaminhando' não existe.")


def _aplicar_filtro_nao_lidos(driver):
    """Navega até a pasta 'Eco origem' e aplica filtro de não lidos."""
    WebDriverWait(driver, 200).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Eco origem')]"))
    ).click()
    sleep(5)

    WebDriverWait(driver, 200).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Filtrar')]"))
    ).click()
    sleep(2)

    WebDriverWait(driver, 200).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Não lidos')]"))
    ).click()
    sleep(7)


def _ativar_modo_tela_cheia(driver):
    """Ativa o painel de leitura em modo tela cheia."""
    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Exibir')]"))
    ).click()
    sleep(2)

    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Layout')]"))
    ).click()
    sleep(1)

    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Painel de leitura')]"))
    ).click()
    sleep(1)

    try:
        WebDriverWait(driver, 40).until(
            EC.element_to_be_clickable((By.XPATH, "//*[(text()='Preencher tela')]"))
        ).click()
    except Exception:
        sleep(2)


def _coletar_emails(driver):
    """Faz scroll e coleta todos os títulos de e-mails visíveis."""
    emails = set()
    anterior = 0

    sleep(3)
    pyt.moveTo(x=SCREEN_W / 2, y=SCREEN_H / 2)
    sleep(3)

    while True:
        elementos = driver.find_elements(By.XPATH, "//div[@class='OD8Ue hQj7T']")
        for elemento in elementos:
            emails.add(elemento.text)
            print(emails)

        pyt.scroll(-700)
        sleep(2)

        if len(emails) == anterior:
            break
        anterior = len(emails)

    print(f"Quantidade de emails carregados: {len(emails)}")
    return list(emails)


def _restaurar_painel_leitura(driver):
    """Restaura o painel de leitura para a direita após a coleta."""
    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Layout')]"))
    ).click()
    sleep(1)

    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Painel de leitura')]"))
    ).click()
    sleep(1)

    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Mostrar à direita')]"))
    ).click()
    sleep(1)

    WebDriverWait(driver, 40).until(
        EC.element_to_be_clickable((By.XPATH, "//*[(text()='Página Inicial')]"))
    ).click()


def marcar_emails_como_lidos(driver):
    """Seleciona todos os e-mails e marca como lidos."""
    switch(driver, 1)
    try:
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//span[@id='MailListSelectAllSLV']"))
        ).click()
        sleep(1)

        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((
                By.XPATH,
                '//*[@id="Pular para lista de mensagens-region"]/div[1]/div[1]'
                "/div/div[1]/div/label/div"
            ))
        ).click()
        sleep(1)

        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//*[(text()='Lido / Não lido')]"))
        ).click()
        sleep(5)

        try:
            WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.XPATH, "//*[(text()='OK')]"))
            ).click()
        except Exception:
            print("OK")

    except Exception:
        pass


def processar_outlook(driver):
    """Executa o fluxo completo de leitura do Outlook e retorna a lista de e-mails."""
    _abrir_outlook(driver)
    _fechar_banner_encaminhamento(driver)
    _aplicar_filtro_nao_lidos(driver)
    _ativar_modo_tela_cheia(driver)

    lista_emails = _coletar_emails(driver)

    _restaurar_painel_leitura(driver)

    return lista_emails
