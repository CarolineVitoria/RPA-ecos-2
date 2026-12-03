"""Download das planilhas ECR via sistema BEN (automação de tela)."""

from time import sleep

import pyautogui as pyt
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ecos.config.settings import EXCEL_NAMES, ORGGRUP, PATH_IMAGENS
from ecos.infra.browser import switch
from ecos.infra.screen import deve_fechar, isnt_image_present, localizar


def _abrir_ben(driver):
    """Navega até o sistema BEN a partir da aba principal."""
    switch(driver, 0)
    sleep(1)

    try:
        driver.find_element(By.XPATH, '//*[@title="PIS"]').click()
    except Exception:
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn_open"))
        ).click()
        sleep(1)
        driver.find_element(By.XPATH, '//*[@title="PIS"]').click()

    sleep(2)
    switch(driver, 2)
    sleep(4)

    try:
        driver.find_elements(By.XPATH, '//*[@id="ESSP"]')[0].click()
    except Exception:
        pass

    sleep(2)
    driver.find_element(By.XPATH, "/html/body/div[1]/div/a[1]").click()
    sleep(6)

    pyt.press("tab")
    sleep(2)

    pyt.press("enter")
    sleep(15)


def _aguardar_tela_busca():
    """Aguarda a tela de busca do BEN aparecer e clica nos botões iniciais."""
    while isnt_image_present(PATH_IMAGENS + "ben_search.png", 0.8):
        sleep(1)
    sleep(1)

    localizar(PATH_IMAGENS + "ben_search.png", 0.99)
    sleep(1)

    while isnt_image_present(PATH_IMAGENS + "button_select.png", 0.8):
        sleep(1)

    localizar(PATH_IMAGENS + "button_select.png", 0.9)
    sleep(3)


def _baixar_arquivos():
    """Loop de download dos 4 arquivos Excel via BEN."""
    for index in range(len(EXCEL_NAMES)):
        # ── Inicia download do arquivo atual ────────────────────────────────
        localizar(PATH_IMAGENS + "Search.png", 0.99)
        sleep(4)

        localizar(PATH_IMAGENS + "Excel.png", 0.8)
        sleep(10)

        pyt.write(EXCEL_NAMES[index])
        sleep(3)
        pyt.press("enter")
        sleep(15)

        # ── Fecha Excel se abrir automaticamente ────────────────────────────
        if deve_fechar(PATH_IMAGENS + "open_excel.png", 0.9) == "fecha":
            pyt.hotkey("alt", "f4")
        sleep(5)

        # ── Avança tabs para a próxima iteração ──────────────────────────────
        for _ in range(2):
            pyt.press("tab")
        sleep(2)

        # ── Último arquivo: encerra o sistema ────────────────────────────────
        if index == len(EXCEL_NAMES) - 1:
            sleep(2)
            pyt.hotkey("alt", "f4")
            break

        sleep(2)
        print(f"Seguindo: {ORGGRUP[index]}")
        pyt.write(ORGGRUP[index])


def executar_ben(driver):
    """Executa o fluxo completo de download dos arquivos via BEN."""
    _abrir_ben(driver)
    _aguardar_tela_busca()
    _baixar_arquivos()
    print("Download BEN concluído.")
