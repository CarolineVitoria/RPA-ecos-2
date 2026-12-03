"""Extração de dados e download de HTMLs do sistema NPDM."""

import os
from time import sleep

import pandas as pd
import pyautogui as pyt
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ecos.config.settings import PATH_IMAGENS, PATH_TEMPORARIOS
from ecos.infra.browser import switch
from ecos.infra.screen import localizar


def _fechar_popup_npdm(driver):
    """Fecha popup de aviso do NPDM se existir."""
    try:
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-close"))
        ).click()
    except Exception:
        print("Popup NPDM não encontrado, seguindo.")


def _abrir_npdm(driver):
    """Navega até o sistema NPDM a partir da aba principal."""
    switch(driver, 0)

    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, '//*[@title="NPDM"]'))
    ).click()
    sleep(3)

    switch(driver, 3)
    sleep(2)

    _fechar_popup_npdm(driver)


def _selecionar_divisao(driver, nome_divisao):
    """Seleciona a divisão desejada no dropdown do NPDM."""
    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, ".dropdown-button-label"))
    ).click()

    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((
            By.XPATH, f"//*[contains(text(), '{nome_divisao}')]"
        ))
    ).click()
    sleep(4)

    try:
        sleep(5)
        localizar(PATH_IMAGENS + "OK_npdm.png", 0.99)
        print("Ok localizado")
    except Exception:
        pyt.press("enter")
        print("Enter pressionado")
    sleep(8)

    try:
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "/html/body/div[2]/div/div[21]/div[1]/div/header/div[2]/div[3]/button"
            ))
        ).click()
    except Exception:
        pass


def _abrir_release_eco(driver):
    """Clica no menu 'Release & ECO'."""
    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((
            By.XPATH, "//*[contains(text(), 'Release & ECO')]"
        ))
    ).click()
    sleep(6)


def _resetar_filtros(driver):
    """Reseta os filtros da tela de busca."""
    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'Reset')]"))
    ).click()
    sleep(10)


def _preencher_e_exportar(driver, eco_pesquisa, nome_arquivo):
    """Preenche o campo de busca com os ECOs e exporta o CSV."""
    sleep(3)

    # ── Abre filtro de colunas ─────────────────────────────────────────────────
    driver.find_element(
        By.XPATH,
        '//*[@id="root"]/div/div[2]/div[2]/div[2]/main/div[2]/div/div[1]'
        "/section[1]/div[1]/form/table/tbody/tr[2]/td[1]/div/div/div/div/div[2]/button"
    ).click()
    sleep(2)

    driver.find_element(
        By.CSS_SELECTOR,
        "tr.sc-hmdomO:nth-child(1) > td:nth-child(6) > div:nth-child(1) > "
        "div:nth-child(1) > div:nth-child(2) > svg:nth-child(2)"
    ).click()
    sleep(1)

    # ── Digita os códigos ECO ──────────────────────────────────────────────────
    codigo = driver.find_elements(By.XPATH, "//input[@class='input-text']")[0]
    codigo.click()
    sleep(1)
    codigo.send_keys(Keys.CONTROL + "a")
    codigo.send_keys(Keys.BACKSPACE)
    codigo.send_keys(eco_pesquisa)
    codigo.send_keys(Keys.ENTER)
    sleep(3)

    action = ActionChains(driver)

    # ── Exporta CSV via menu de contexto ───────────────────────────────────────
    try:
        click = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'View')]"))
        )
        sleep(0.7)
        action.context_click(click).perform()

        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'Export')]"))
        ).click()
        sleep(1)

        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((
                By.XPATH, "//*[contains(text(), 'CSV Export')]"
            ))
        ).click()

        # ── Aguarda o download e renomeia export.csv -> {nome_arquivo}.csv ──────
        origem = os.path.join(PATH_TEMPORARIOS, "export.csv")
        destino = os.path.join(PATH_TEMPORARIOS, f"{nome_arquivo}.csv")

        tentativas = 15
        download_sucesso = False

        while tentativas > 0:
            if os.path.exists(origem):
                try:
                    if os.path.exists(destino):
                        os.remove(destino)
                    os.rename(origem, destino)
                    print(f"Sucesso: Arquivo exportado e renomeado para {destino}")
                    download_sucesso = True
                    break
                except PermissionError:
                    # O navegador ainda está escrevendo no arquivo, espera 1 segundo.
                    pass
            sleep(1)
            tentativas -= 1

        if not download_sucesso:
            print("Aviso: O arquivo 'export.csv' não terminou de baixar na pasta temporária.")

    except Exception as e:
        print(f"Erro ao exportar {nome_arquivo}: {e}")


def executar_npdm(driver, eco_pesquisa):
    """Executa o fluxo completo de extração de dados do NPDM."""
    _abrir_npdm(driver)

    # ── Divisão CAR AUDIO ───────────────────────────────────────────────────────
    _selecionar_divisao(driver, "AZ_Car Audio Parts Division")
    _abrir_release_eco(driver)
    _resetar_filtros(driver)
    _preencher_e_exportar(driver, eco_pesquisa, "CAR")

    sleep(1)
    pyt.press("esc")
    sleep(3)

    # ── Divisão LCD TV ──────────────────────────────────────────────────────────
    driver.find_element(By.CSS_SELECTOR, ".dropdown-button-label").click()
    sleep(2)
    driver.find_element(
        By.XPATH, "//*[contains(text(), 'AZ_LCD TV Division(SP)')]"
    ).click()
    try:
        sleep(5)
        localizar(PATH_IMAGENS + "OK_npdm.png", 0.99)
        print("Ok localizado")
    except Exception:
        pyt.press("enter")
        print("Enter pressionado")
    sleep(8)

    try:
        print("tentando fechar alerta no npdm")
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((
                By.XPATH,
                "/html/body/div[2]/div/div[21]/div[1]/div/header/div[2]/div[3]/button"
            ))
        ).click()
    except Exception:
        print("não achou")

    WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((
            By.XPATH, "//*[contains(text(), 'Release & ECO')]"
        ))
    ).click()

    sleep(15)
    _preencher_e_exportar(driver, eco_pesquisa, "TV")

    sleep(2)
    pyt.press("esc")

    print("Extração NPDM concluída.")


def _normalizar_lista_ecos(eco_pesquisa):
    """Aceita string 'ECO1,ECO2' ou lista/iterável e retorna lista limpa de ECOs."""
    if isinstance(eco_pesquisa, str):
        itens = eco_pesquisa.split(",")
    else:
        itens = list(eco_pesquisa)
    return [str(e).strip() for e in itens if str(e).strip()]


def _ecos_do_tv():
    """Lê as ECOs do TV.csv exportado do NPDM, na ordem do arquivo.

    O download dos HTMLs segue essa ordem. Retorna lista vazia se o arquivo
    não existir ou não tiver a coluna 'ECO No'.
    """
    caminho = os.path.join(PATH_TEMPORARIOS, "TV.csv")
    if not os.path.exists(caminho):
        print(f"Aviso: TV.csv não encontrado em {caminho}.")
        return []
    try:
        df = pd.read_csv(caminho)
    except Exception as e:
        print(f"Aviso: falha ao ler TV.csv: {e}")
        return []
    if "ECO No" not in df.columns:
        print(f"Aviso: coluna 'ECO No' não encontrada no TV.csv. "
              f"Colunas: {list(df.columns)}")
        return []
    ecos = df["ECO No"].dropna().astype(str).str.strip()
    ecos = ecos[ecos != ""]
    # Remove duplicadas preservando a ordem de aparição.
    vistos = set()
    ordenadas = []
    for e in ecos:
        if e not in vistos:
            vistos.add(e)
            ordenadas.append(e)
    return ordenadas


def _downloads_na_pasta():
    """Retorna o conjunto de arquivos baixáveis (.html/.txt) em PATH_TEMPORARIOS.

    O NPDM baixa um .html quando o relatório existe, ou um .txt quando o
    download falha. Ambos são monitorados para detectar o resultado real.
    """
    try:
        return {
            f for f in os.listdir(PATH_TEMPORARIOS)
            if f.lower().endswith((".html", ".txt"))
        }
    except OSError:
        return set()


def _aguardar_novo_download(antes, timeout=30):
    """Aguarda surgir um novo arquivo baixado (.html ou .txt) e retorna seu nome.

    Compara o conjunto antes/depois. Ignora downloads em andamento
    (.crdownload). Retorna o nome do arquivo novo, ou None se nada surgir
    dentro do timeout.
    """
    for _ in range(timeout):
        try:
            arquivos = os.listdir(PATH_TEMPORARIOS)
        except OSError:
            arquivos = []

        em_andamento = any(f.lower().endswith(".crdownload") for f in arquivos)
        novos = _downloads_na_pasta() - antes
        if novos and not em_andamento:
            # Em geral só há um novo; se houver mais, pega o mais recente.
            return max(
                novos,
                key=lambda f: os.path.getmtime(os.path.join(PATH_TEMPORARIOS, f)),
            )
        sleep(1)
    return None


def _renomear_html(nome_arquivo, eco):
    """Garante que o HTML baixado tenha o nome do número da ECO ('<ECO>.html').

    O NPDM normalmente já baixa o arquivo com o nome '<ECO>.html'. Nesse caso
    nada é feito (renomear origem==destino apagaria o arquivo). Só renomeia
    quando o nome baixado for diferente do esperado.
    """
    origem = os.path.join(PATH_TEMPORARIOS, nome_arquivo)
    destino = os.path.join(PATH_TEMPORARIOS, f"{eco}.html")

    # Já veio com o nome correto: não mexer (evita apagar o próprio arquivo).
    if os.path.abspath(origem) == os.path.abspath(destino):
        return destino

    try:
        if os.path.exists(destino):
            os.remove(destino)
        os.rename(origem, destino)
        return destino
    except OSError as e:
        print(f"   Aviso: não foi possível renomear {nome_arquivo}: {e}")
        return origem


def _fechar_detalhes_eco(driver):
    """Fecha a janela de detalhes da ECO para voltar ao grid."""
    try:
        botao_fechar = driver.find_element(
            By.XPATH,
            "//button[contains(@class, 'close') or contains(text(), 'Close')]"
        )
        botao_fechar.click()
        sleep(2)
    except Exception:
        pyt.press("esc")
        sleep(2)


def _criar_marcador_falha(eco):
    """Cria um arquivo-marcador .txt sinalizando falha no download da ECO.

    Usa extensão .txt (não .html) de propósito, para que a validação — que
    só processa arquivos .html — ignore este marcador.
    """
    caminho = os.path.join(PATH_TEMPORARIOS, f"{eco}.html.txt")
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(f"Falha ao baixar o HTML da ECO {eco} apos 3 tentativas.\n")
        print(f"   Marcador de falha criado: {os.path.basename(caminho)}")
    except OSError as e:
        print(f"   Aviso: não foi possível criar o marcador de falha para {eco}: {e}")


def _tentar_baixar_eco(driver, eco):
    """Faz UMA tentativa de abrir o View da ECO e baixar o HTML.

    Retorna True se o HTML foi baixado (e renomeado), False caso contrário.
    Sempre fecha a janela de detalhes ao final.
    """
    item_view = _localizar_view_da_eco(driver, eco)
    if item_view is None:
        print(f"   Aviso: linha/View não encontrada para a ECO {eco}.")
        return False

    try:
        ActionChains(driver).double_click(item_view).perform()
        sleep(6)

        try:
            botao_download = WebDriverWait(driver, 60).until(
                EC.element_to_be_clickable((
                    By.XPATH,
                    "//button[contains(text(), 'Download') or contains(@class, 'download')]"
                ))
            )
            # Captura os downloads existentes antes de disparar o download.
            antes = _downloads_na_pasta()

            sleep(4.8)
            botao_download.click()
            sleep(3.2)
            pyt.press("esc")

            novo = _aguardar_novo_download(antes)
            if novo is None:
                print(f"   Aviso: nenhum arquivo baixado para a ECO {eco}.")
                return False

            # O NPDM baixa .html em caso de sucesso e .txt em caso de erro.
            if novo.lower().endswith(".txt"):
                # Download falhou: remove o .txt de erro e sinaliza falha.
                try:
                    os.remove(os.path.join(PATH_TEMPORARIOS, novo))
                except OSError:
                    pass
                print(f"   Falha: NPDM baixou .txt de erro para a ECO {eco}.")
                return False

            destino = _renomear_html(novo, eco)
            print(f"   Sucesso: ECO {eco} -> {os.path.basename(destino)}")
            return True
        except Exception as ex:
            print(f"   Aviso: não achou o botão de download para a ECO {eco}: {ex}")
            return False
    except Exception as ex:
        print(f"   Erro ao abrir detalhes da ECO {eco}: {ex}")
        return False
    finally:
        # Fecha a janela de detalhes para voltar ao grid (sucesso ou falha).
        _fechar_detalhes_eco(driver)


def _localizar_view_da_eco(driver, eco):
    """Localiza o elemento 'View' (viewReport) da linha de uma ECO específica.

    Usa o grid do NPDM (ag-Grid), que é virtualizado: a linha só existe no DOM
    quando está visível. Por isso, rola o grid procurando a linha da ECO até
    encontrá-la ou esgotar as tentativas.
    """
    xpath = (
        f'//div[@role="row"]'
        f'[.//div[@col-id="names" and normalize-space(.)="{eco}"]]'
        f'//div[@col-id="viewReport"]'
    )

    # Tenta localizar; se não estiver renderizada, rola o grid e tenta de novo.
    for tentativa in range(40):
        elementos = driver.find_elements(By.XPATH, xpath)
        if elementos:
            elemento = elementos[0]
            # Garante que a linha está visível na viewport antes de interagir.
            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", elemento
            )
            sleep(0.4)
            return elemento

        # Rola o grid para baixo para carregar as próximas linhas virtualizadas.
        pyt.scroll(-500)
        sleep(0.6)

    return None


def ecos_html_download(driver, eco_pesquisa):
    """Abre cada ECO da lista no NPDM e dispara o download do HTML de detalhes.

    Em vez de iterar pelos 'View' visíveis (que falha com o grid virtualizado),
    percorre cada ECO e localiza o 'View' da linha correspondente pelo número
    da ECO, rolando o grid quando necessário.
    """
    # A ordem do download segue o TV.csv exportado do NPDM. Se o TV.csv não
    # estiver disponível, usa a lista recebida (eco_pesquisa) como fallback.
    ecos = _ecos_do_tv()
    if ecos:
        print(f"Ordem de download baseada no TV.csv ({len(ecos)} ECOs).")
    else:
        ecos = _normalizar_lista_ecos(eco_pesquisa)
        print(f"TV.csv indisponível; usando a lista recebida ({len(ecos)} ECOs).")
    total = len(ecos)
    print(f"Total de ECOs para baixar HTML no NPDM: {total}")

    sleep(2)
    # Aguarda o grid de resultados carregar.
    try:
        WebDriverWait(driver, 30).until(
            EC.presence_of_all_elements_located(
                (By.XPATH, '//div[@role="row"]//div[@col-id="viewReport"]')
            )
        )
    except Exception as e:
        print(f"Aviso: grid de resultados não carregou como esperado: {e}")

    baixadas = 0
    falhas = []
    max_tentativas = 3

    for i, eco in enumerate(ecos, start=1):
        print(f"[{i}/{total}] ECO {eco}...")

        sucesso = False
        for tentativa in range(1, max_tentativas + 1):
            print(f"   Tentativa {tentativa}/{max_tentativas}...")
            if _tentar_baixar_eco(driver, eco):
                sucesso = True
                break
            # Falhou: a janela já foi fechada; aguarda e reabre na próxima volta.
            sleep(2)

        if sucesso:
            baixadas += 1
        else:
            # Após 3 tentativas sem sucesso, cria o marcador e pula para a próxima.
            print(f"   Falha: ECO {eco} não baixada após {max_tentativas} tentativas.")
            _criar_marcador_falha(eco)
            falhas.append(eco)

    print("=" * 50)
    print(f"Download de HTMLs finalizado: {baixadas}/{total} ECOs baixadas.")
    if falhas:
        print(f"ECOs com falha ({len(falhas)}): {', '.join(falhas)}")
    print("=" * 50)
