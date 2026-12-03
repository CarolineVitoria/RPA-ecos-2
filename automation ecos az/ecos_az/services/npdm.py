"""Extração de dados e download de HTMLs do sistema NPDM."""

import os
from time import sleep

import pyautogui as pyt
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ecos_az.config.settings import (
    NPDM_XPATH_ORIGIN_ECO,
    PATH_IMAGENS,
    PATH_TEMPORARIOS,
    TAMANHO_LOTE,
)
from ecos_az.infra.browser import switch
from ecos_az.infra.screen import localizar
from ecos_az.processing.matching import vazio
from ecos_az.processing.npdm_dados import ler_exports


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


def _digitar_ecos(campo, ecos):
    """Substitui o conteúdo do campo de busca e executa a pesquisa."""
    campo.click()
    sleep(1)
    campo.send_keys(Keys.CONTROL + "a")
    campo.send_keys(Keys.BACKSPACE)
    campo.send_keys(",".join(ecos))
    campo.send_keys(Keys.ENTER)
    sleep(3)


def _buscar_por_numero(driver, ecos):
    """Pesquisa pelo número da ECO (mesmos seletores da primeira RPA)."""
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

    campo = driver.find_elements(By.XPATH, "//input[@class='input-text']")[0]
    _digitar_ecos(campo, ecos)


def _buscar_por_origem(driver, ecos):
    """Pesquisa pelo campo 'Origin ECO' (seletor configurado no .env)."""
    campo = WebDriverWait(driver, 30).until(
        EC.element_to_be_clickable((By.XPATH, NPDM_XPATH_ORIGIN_ECO))
    )
    _digitar_ecos(campo, ecos)


def _exportar(driver, nome_arquivo):
    """Exporta o grid em CSV e retorna o caminho, ou None se não houver dados."""
    origem = os.path.join(PATH_TEMPORARIOS, "export.csv")
    destino = os.path.join(PATH_TEMPORARIOS, f"{nome_arquivo}.csv")
    # Sobras de outra execução seriam confundidas com o download atual.
    for caminho in (origem, destino):
        if os.path.exists(caminho):
            os.remove(caminho)

    try:
        linha = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//*[contains(text(), 'View')]"))
        )
        sleep(0.7)
        ActionChains(driver).context_click(linha).perform()
        for texto in ("Export", "CSV Export"):
            WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(), '{texto}')]"))
            ).click()
            sleep(1)
    except Exception as e:
        print(f"Aviso: {nome_arquivo} sem resultados ou sem export: {e}")
        return None

    for _ in range(30):
        if os.path.exists(origem):
            try:
                os.rename(origem, destino)
                return destino
            except PermissionError:
                pass  # O navegador ainda está escrevendo no arquivo.
        sleep(1)
    print(f"Aviso: download de {nome_arquivo} não terminou.")
    return None


def _baixar_htmls(driver, ecos):
    """Baixa o HTML de cada ECO, na ordem do grid, com até 3 tentativas."""
    for i, eco in enumerate(ecos, start=1):
        print(f"[{i}/{len(ecos)}] HTML da ECO {eco}...")
        for _ in range(3):
            if _tentar_baixar_eco(driver, eco):
                break
            sleep(2)
        else:
            _criar_marcador_falha(eco)


def _coletar_lotes(driver, nome, ecos, buscar, precisa_html):
    """Pesquisa em lotes, exporta cada um e baixa os HTMLs necessários."""
    caminhos = []
    ecos = list(dict.fromkeys(ecos))
    for n in range(0, len(ecos), TAMANHO_LOTE):
        lote = ecos[n:n + TAMANHO_LOTE]
        try:
            _abrir_release_eco(driver)
            _resetar_filtros(driver)
            buscar(driver, lote)
            caminho = _exportar(driver, f"{nome}_{n // TAMANHO_LOTE + 1}")
            if caminho is None:
                continue
            caminhos.append(caminho)
            df = ler_exports([caminho])
            _baixar_htmls(driver, [
                linha["ECO No"] for linha in df.to_dict("records") if precisa_html(linha)
            ])
        except Exception as e:
            print(f"Erro no lote {nome} {lote[0]}...{lote[-1]}: {e}")
        finally:
            pyt.press("esc")
            sleep(2)
    return caminhos


def coletar(driver, pendentes):
    """Busca no NPDM as ECOs HQ e AZ dos registros pendentes; retorna os CSVs."""
    _abrir_npdm(driver)
    _selecionar_divisao(driver, "AZ_LCD TV Division(SP)")

    def codigo(registro, campo):
        return str(registro.get(campo) or "").strip().upper()

    # ECOs HQ: 'Site origem' e o Change BOM? que a primeira RPA deixou vazio.
    sem_bom = {codigo(r, "eco") for r in pendentes if vazio(r, "change_bom")}
    caminhos = _coletar_lotes(
        driver, "HQ", [codigo(r, "eco") for r in pendentes],
        _buscar_por_numero, lambda linha: linha["ECO No"] in sem_bom,
    )

    def eh_az(linha):
        return linha["Site"].upper().startswith("AZ_")

    # ECOs AZ já conhecidas: pesquisa direta pelo número.
    conhecidas = [codigo(r, "az_eco_no") for r in pendentes if codigo(r, "az_eco_no")]
    caminhos += _coletar_lotes(driver, "AZ", conhecidas, _buscar_por_numero, eh_az)

    # ECOs AZ ainda desconhecidas: pesquisa pela ECO de origem.
    sem_az = [codigo(r, "eco") for r in pendentes if not codigo(r, "az_eco_no")]
    if sem_az and not NPDM_XPATH_ORIGIN_ECO:
        print(f"AVISO: NPDM_XPATH_ORIGIN_ECO não configurado; {len(sem_az)} registro(s) "
              "sem AZ_ECO_NO. não serão pesquisados.")
    elif sem_az:
        caminhos += _coletar_lotes(driver, "ORIGEM", sem_az, _buscar_por_origem, eh_az)
    return caminhos
