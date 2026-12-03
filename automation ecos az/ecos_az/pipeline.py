"""Orquestrador da RPA de ECOs AZ."""

from ecos_az.config.settings import PATH_TEMPORARIOS
from ecos_az.processing.matching import casar, montar_campos, selecionar_pendentes, vazio
from ecos_az.processing.npdm_dados import ler_exports, ler_html
from ecos_az.processing.report import gerar_relatorio
from ecos_az.services.eco_control import EcoControl


def _coletar_no_npdm(pendentes):
    """Abre o NPDM e retorna os CSVs baixados (os HTMLs ficam na pasta)."""
    # Import tardio: Selenium/pyautogui só são necessários neste modo.
    from ecos_az.infra.browser import iniciar_driver
    from ecos_az.services.auth import realizar_login
    from ecos_az.services.npdm import coletar

    driver = iniciar_driver()
    try:
        realizar_login(driver)
        return coletar(driver, pendentes)
    finally:
        driver.quit()


def processar(api, registros, pendentes, df, gravar, pasta=PATH_TEMPORARIOS):
    """Casa, grava (se pedido) e devolve as linhas do relatório."""
    casamentos = casar(registros, df)
    sites = dict(zip(df["ECO No"], df["Site"]))
    linhas = []
    for r in pendentes:
        linha, situacao = casamentos[r["id"]]
        eco = str(r["eco"]).strip()
        html_az = ler_html(linha["ECO No"], pasta) if linha else {}
        html_hq = ler_html(eco, pasta) if vazio(r, "change_bom") else {}
        campos = montar_campos(r, linha, html_az, html_hq)

        if campos and gravar:
            try:
                api.atualizar(r["id"], campos)
                resultado = "GRAVADO"
            except Exception as e:
                # Uma ECO com erro não interrompe as demais.
                resultado = f"ERRO AO GRAVAR: {e}"
        else:
            resultado = "SIMULADO" if campos else "NADA A PREENCHER"

        print(f"{eco} ({r.get('obu') or '-'}): {situacao} | {resultado}")
        linhas.append({
            "eco": eco,
            "obu": r.get("obu"),
            "Site origem": sites.get(eco, ""),
            "Site SP": linha["Site"] if linha else "",
            **campos,
            "Situação": f"{situacao} | {resultado}",
        })
    return linhas


def run(gravar=False, csvs=None):
    """Executa o pipeline completo."""
    # ── 1. Pendências do ECO CONTROL ───────────────────────────────────────────
    api = EcoControl()
    api.login()
    registros = api.listar_ecos()
    pendentes = selecionar_pendentes(registros)
    print(f"Registros: {len(registros)} | pendentes: {len(pendentes)}")
    if not pendentes:
        return

    # ── 2. Dados do NPDM (ou CSVs já baixados) ─────────────────────────────────
    do_npdm = not csvs
    if do_npdm:
        csvs = _coletar_no_npdm(pendentes)
    df = ler_exports(csvs)

    # ── 3. Casamento, gravação e relatório ─────────────────────────────────────
    if do_npdm:
        # A coleta leva tempo: relê o controle para não sobrescrever edições
        # feitas por pessoas enquanto o NPDM era consultado.
        api.login()
        registros = api.listar_ecos()
        pendentes = selecionar_pendentes(registros)
    linhas = processar(api, registros, pendentes, df, gravar)
    caminho = gerar_relatorio(linhas)

    # ── 4. E-mail e limpeza (só na execução real) ──────────────────────────────
    if gravar:
        from ecos_az.cleanup import executar_cleanup
        from ecos_az.services.email_sender import enviar_relatorio

        enviar_relatorio(caminho)
        if do_npdm:
            executar_cleanup()
    print("RPA finalizada.")
