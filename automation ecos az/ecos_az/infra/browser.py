"""Inicialização e utilitários do WebDriver Chrome (Selenium)."""

import glob
import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from ecos_az.config.settings import PATH_TEMPORARIOS, PATH_USER_DATA


def _chromedriver_em_cache():
    """Procura o chromedriver já baixado no cache do Selenium Manager.

    Isso evita que o Selenium Manager faça a consulta online (que trava
    quando a rede está lenta). Retorna o caminho do chromedriver.exe mais
    recente encontrado, ou None se não houver nenhum em cache.
    """
    base = os.path.join(
        os.path.expanduser("~"),
        ".cache", "selenium", "chromedriver", "win64",
    )
    candidatos = glob.glob(os.path.join(base, "*", "chromedriver.exe"))
    if not candidatos:
        return None
    # Ordena por data de modificação (mais recente primeiro).
    candidatos.sort(key=os.path.getmtime, reverse=True)
    return candidatos[0]


def iniciar_driver():
    """Cria e retorna um WebDriver Chrome configurado para o RPA."""
    # Fecha todas as janelas do Chrome para liberar o perfil (user-data-dir).
    # ATENÇÃO: isso encerra TODAS as janelas do Chrome, inclusive as pessoais.
    os.system("taskkill /f /im chrome.exe")

    chrome_options = Options()
    chrome_options.headless = False
    chrome_options.add_argument("--disable-features=InsecureDownloadWarnings")
    chrome_options.add_argument(f"--user-data-dir={PATH_USER_DATA}")

    # Evita detecção de automação.
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)

    # Evita bug de carregamento.
    chrome_options.add_argument("--remote-debugging-port=9222")

    # Preferências de download.
    chrome_options.add_experimental_option("prefs", {
        "download.default_directory": PATH_TEMPORARIOS,
        "plugins.always_open_pdf_externally": True,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    })

    # Usa o chromedriver já baixado no cache, se existir, para evitar a
    # consulta online lenta do Selenium Manager. Caso não exista, deixa o
    # Selenium Manager resolver automaticamente (fallback).
    driver_em_cache = _chromedriver_em_cache()
    if driver_em_cache:
        print(f"[browser] Usando chromedriver em cache: {driver_em_cache}")
        service = Service(executable_path=driver_em_cache)
        driver = webdriver.Chrome(service=service, options=chrome_options)
    else:
        print("[browser] Nenhum chromedriver em cache; usando Selenium Manager.")
        driver = webdriver.Chrome(options=chrome_options)

    return driver


def switch(driver, indice_aba):
    """Alterna o foco do driver para a aba de índice informado."""
    driver.switch_to.window(driver.window_handles[indice_aba])
