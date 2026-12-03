"""Validação das ECOs: primeira análise (HTMLs) e segunda via API (BEN)."""

import os
import re

import pandas as pd

from ecos.config.settings import (
    COLUNAS_VALIDACAO,
    PATH_ENVIO,
    PATH_TEMPORARIOS,
    SUFIXOS_VALIDOS,
)
from ecos.processing.ben_api_client import (
    consultar_eco_via_api,
    obter_api_key,
    org_group_do_site,
)
from ecos.processing.io_utils import normalizar_datas
from ecos.processing.report import caminho_arquivo_do_dia


# ── Primeira validação: regras de negócio a partir dos HTMLs do NPDM ──────────

def _extrair_sufixo(model_no):
    """Extrai o sufixo (WZ/WR/WP/BRA) de um 'Model No.', ou None."""
    match = re.search(r"\..{1}(" + "|".join(SUFIXOS_VALIDOS) + r")", str(model_no))
    return match.group(1) if match else None


def _tem_mudanca_bom(tables):
    """Indica se há mudança de BOM (tabela de índice 7 com algum conteúdo)."""
    try:
        df_bom = tables[7].fillna("")
        return not df_bom.empty and (df_bom.astype(bool).sum(axis=1) > 0).any()
    except Exception:
        return False


def _sufixos_da_eco(tables):
    """Retorna a lista de sufixos válidos da ECO e se o campo de modelos está ausente."""
    df_models = tables[8].fillna("")
    if df_models.empty or str(df_models.iloc[0, 0]).strip() == "":
        return [], True
    sufixos = df_models["Model No."].apply(_extrair_sufixo).dropna().unique()
    return [s for s in sufixos if s in SUFIXOS_VALIDOS], False


def _classificar_eco(tables):
    """Aplica as regras de negócio e retorna (sufixos, change_bom, applied)."""
    sufixos, _ = _sufixos_da_eco(tables)
    tem_bom = _tem_mudanca_bom(tables)

    # Classifica todas as ECOs como análise manual; a segunda etapa
    # (validar_ecos_manuais_via_api) faz o refinamento posterior.
    applied = "MANUAL ANALYSIS"

    return (sufixos or ["NA"]), ("YES" if tem_bom else "NO"), applied


def _processar_htmls(path_temporarios):
    """Lê os HTMLs do NPDM e retorna (df_validacao, ecos_encontradas)."""
    resultados = []
    ecos_processadas = set()
    ecos_encontradas = set()

    arquivos = [f for f in os.listdir(path_temporarios) if f.endswith(".html")]
    print(f"Processando regras de negócio em {len(arquivos)} arquivo(s) HTML...\n")

    for arquivo in arquivos:
        try:
            with open(os.path.join(path_temporarios, arquivo), "r", encoding="utf-8") as f:
                tables = pd.read_html(f)

            eco_no = str(tables[0].iloc[0, 1]).strip()
            ecos_encontradas.add(eco_no)
            if eco_no in ecos_processadas:
                continue
            ecos_processadas.add(eco_no)

            sufixos, change_bom, applied = _classificar_eco(tables)
            # Uma única linha por ECO: múltiplos sufixos ficam separados por
            # quebra de linha (ex.: "WZ\nBRA").
            resultados.append({
                "ECO": eco_no,
                "Suffix": "\n".join(sufixos),
                "Change BOM?": change_bom,
                "Applied to Manaus?": applied,
            })
        except Exception as e:
            print(f"Erro ao processar o arquivo HTML {arquivo}: {e}")

    return pd.DataFrame(resultados), ecos_encontradas


def _imprimir_relatorio_divergencias(lista_ecos_original, ecos_encontradas):
    """Imprime o relatório de ECOs duplicadas e não encontradas no NPDM."""
    limpas = [str(e).strip() for e in lista_ecos_original]
    duplicadas = sorted({e for e in limpas if limpas.count(e) > 1})
    nao_encontradas = sorted(set(limpas) - ecos_encontradas)

    print("=" * 50)
    print("        RELATÓRIO DE RASTREIO E DIVERGÊNCIAS")
    print("=" * 50)
    print(f"Total de ECOs na lista de entrada: {len(lista_ecos_original)}")
    print(f"Total de ECOs baixadas do NPDM:    {len(ecos_encontradas)}")

    print("\n ECOs Duplicadas na Lista de Entrada:")
    print("\n".join(f"   - {d}" for d in duplicadas) or "   Nenhuma ECO duplicada encontrada.")

    print("\n ECOs Não Encontradas no NPDM (Provável Car Audio / NWV / Fora de Escopo):")
    print("\n".join(f"   - {n}" for n in nao_encontradas) or "   Todas as ECOs enviadas foram encontradas.")
    print("=" * 50)


def _anexar_validacao_no_arquivo_do_dia(df_validacao, path_envio):
    """Faz o match por ECO e anexa as colunas de validação no arquivo do dia."""
    caminho = os.path.join(path_envio, os.path.basename(caminho_arquivo_do_dia()))
    if not os.path.exists(caminho):
        print(f"Arquivo do dia não encontrado: {caminho}")
        return None

    try:
        df_dia = pd.read_excel(caminho)
    except Exception as e:
        print(f"Erro ao ler o arquivo do dia {caminho}: {e}")
        return None

    coluna_eco = next(
        (c for c in ["Common ECO No", "ECO No", "ECO"] if c in df_dia.columns), None
    )
    if coluna_eco is None:
        print("Coluna de código da ECO não encontrada no arquivo do dia. "
              f"Colunas disponíveis: {list(df_dia.columns)}")
        return None

    if df_validacao.empty:
        for col in COLUNAS_VALIDACAO:
            df_dia[col] = ""
    else:
        # Uma linha por ECO no df_validacao (sufixos já juntos por quebra de
        # linha), então o merge não duplica as linhas do arquivo do dia.
        df_dia["_chave"] = df_dia[coluna_eco].astype(str).str.strip()
        df_validacao = df_validacao.assign(_chave=df_validacao["ECO"].astype(str).str.strip())
        df_dia = (
            df_dia.merge(df_validacao[["_chave"] + COLUNAS_VALIDACAO], on="_chave", how="left")
            .drop(columns="_chave")
        )
        df_dia[COLUNAS_VALIDACAO] = df_dia[COLUNAS_VALIDACAO].fillna("")

    df_dia = normalizar_datas(df_dia)

    try:
        df_dia.to_excel(caminho, index=False)
        print(f"Validação anexada com sucesso em: {caminho}")
    except Exception as e:
        print(f"Erro ao salvar o arquivo do dia {caminho}: {e}")
        return None

    return caminho


def validar_ecos(lista_ecos_original=None, path_temporarios=PATH_TEMPORARIOS,
                 path_envio=PATH_ENVIO):
    """Valida as ECOs a partir dos HTMLs do NPDM e anexa as colunas de validação
    (Suffix, Change BOM?, Applied to Manaus?) nas últimas colunas do arquivo do
    dia na pasta ECOS_email, fazendo o match pelo código da ECO.

    Se 'lista_ecos_original' for informada, imprime também o relatório de
    duplicadas e ECOs não encontradas no NPDM.

    Retorna o caminho do arquivo do dia atualizado, ou None em caso de falha.
    """
    if not os.path.exists(path_temporarios):
        print(f"A pasta '{path_temporarios}' não foi encontrada.")
        return None

    df_validacao, ecos_encontradas = _processar_htmls(path_temporarios)

    if lista_ecos_original:
        _imprimir_relatorio_divergencias(lista_ecos_original, ecos_encontradas)

    return _anexar_validacao_no_arquivo_do_dia(df_validacao, path_envio)


# ── Segunda validação: análise manual via API (where-used-model) ─────────────

def _mapear_eco_para_html(path_temporarios):
    """Retorna um dict {eco_no: caminho_html} lido dos HTMLs do NPDM."""
    mapa = {}
    for arquivo in os.listdir(path_temporarios):
        if not arquivo.endswith(".html"):
            continue
        caminho = os.path.join(path_temporarios, arquivo)
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                tables = pd.read_html(f)
            eco_no = str(tables[0].iloc[0, 1]).strip()
            mapa.setdefault(eco_no, caminho)
        except Exception:
            pass
    return mapa


def _dados_da_eco(caminho_html):
    """Lê o HTML uma única vez e retorna (site, partnumbers 'PART1, PART2')."""
    with open(caminho_html, "r", encoding="utf-8") as f:
        tables = pd.read_html(f, encoding="utf-8")

    site = str(tables[0].fillna("").iloc[2, 1]).strip()

    itens = tables[5].fillna("")["Item No."]
    itens = itens[itens.astype(str).str.strip() != ""]
    part_no = ", ".join(itens.astype(str).str.strip())

    return site, part_no


def validar_ecos_manuais_via_api(caminho_arquivo_dia=None, path_temporarios=PATH_TEMPORARIOS):
    """Segunda validação: revisa via API (where-used-model) as ECOs marcadas
    como 'MANUAL ANALYSIS' na primeira análise e atualiza a coluna
    'Applied to Manaus?' no arquivo do dia.

    Para cada ECO em análise manual:
      - Lê o 'site' (table[0].iloc[2,1]) e mapeia para o orgGroup
        (TV -> DISPLAY, Monitor -> PC, Media -> MEDIA). Sem match, marca
        'MANUAL ANALYSIS (campo não encontrado)'.
      - Lê os partnumbers (table[5], 'Item No.').
      - Consulta a API para cada orgCode do orgGroup, salvando os CSVs
        ('{ECO}_{orgCode}.csv' e o concatenado '{ECO}.csv') em arquivos_temporarios.
      - Se algum orgCode retornar dados, registra as ORGs onde foram
        encontradas informações; caso contrário, marca 'NO'.

    Retorna o caminho do arquivo do dia atualizado, ou None em caso de falha.
    """
    if caminho_arquivo_dia is None:
        caminho_arquivo_dia = caminho_arquivo_do_dia()

    if not os.path.exists(caminho_arquivo_dia):
        print(f"Arquivo do dia não encontrado: {caminho_arquivo_dia}")
        return None

    df_dia = pd.read_excel(caminho_arquivo_dia)

    if "Applied to Manaus?" not in df_dia.columns:
        print("Coluna 'Applied to Manaus?' não encontrada no arquivo do dia.")
        return None

    coluna_eco = next(
        (c for c in ["Common ECO No", "ECO No", "ECO"] if c in df_dia.columns), None
    )
    if coluna_eco is None:
        print("Coluna de código da ECO não encontrada no arquivo do dia.")
        return None

    mapa_html = _mapear_eco_para_html(path_temporarios)

    # ECOs únicas que ficaram em análise manual.
    manuais = (
        df_dia.loc[df_dia["Applied to Manaus?"] == "MANUAL ANALYSIS", coluna_eco]
        .astype(str).str.strip().unique()
    )
    print(f"ECOs em análise manual para revisar via API: {len(manuais)}")

    if len(manuais) == 0:
        return caminho_arquivo_dia

    try:
        api_key = obter_api_key()
        print("api_key obtido com sucesso.")
    except Exception as e:
        print(f"Erro ao obter api_key: {e}")
        return None

    # Garante a coluna de detalhamento do plano de produção por ORG.
    if "Prod Plan?" not in df_dia.columns:
        df_dia["Prod Plan?"] = ""

    def _atualizar(eco, valor, prod_plan=""):
        mask = df_dia[coluna_eco].astype(str).str.strip() == eco
        df_dia.loc[mask, "Applied to Manaus?"] = valor
        df_dia.loc[mask, "Prod Plan?"] = prod_plan

    for eco in manuais:
        caminho_html = mapa_html.get(eco)
        if not caminho_html:
            print(f"HTML não encontrado para a ECO {eco}, pulando.")
            continue

        try:
            site, part_no = _dados_da_eco(caminho_html)

            org_group = org_group_do_site(site)
            if org_group is None:
                msg = "MANUAL ANALYSIS (campo não encontrado: site)"
                _atualizar(eco, msg)
                print(f"ECO {eco} sem site mapeável -> {msg}")
                continue

            if not part_no.strip():
                msg = "MANUAL ANALYSIS (Affected Part List Not Found: partnumbers / Item No.)"
                _atualizar(eco, msg)
                print(f"ECO {eco} sem partnumbers -> {msg}")
                continue

            # Partnumbers com '@' não são consultáveis na API: descarta-os.
            # Só vira análise manual se TODOS tiverem '@'.
            partnumbers = [p.strip() for p in part_no.split(",") if p.strip()]
            partnumbers_validos = [p for p in partnumbers if "@" not in p]

            if not partnumbers_validos:
                _atualizar(eco, "MANUAL ANALYSIS")
                print(f"ECO {eco} com '@' em todos os partnumbers -> MANUAL ANALYSIS")
                continue

            part_no = ", ".join(partnumbers_validos)

            orgs_status, sem_producao = consultar_eco_via_api(
                api_key, eco, org_group, part_no, path_temporarios
            )

            prod_plan = ""
            if not orgs_status:
                decisao = "Parts not found BEN System"
            elif sem_producao:
                decisao = "No models in production"
            else:
                decisao = "Parts found in BEN System"
                # Detalhe por ORG, uma por linha: "NWD: YES\nNWZ: NO".
                prod_plan = "\n".join(f"{org}: {status}" for org, status in orgs_status)

            _atualizar(eco, decisao, prod_plan)
            print(f"ECO {eco} ({org_group}) -> {decisao}")
        except Exception as e:
            print(f"Erro ao revisar a ECO {eco} via API: {e}")

    df_dia = normalizar_datas(df_dia)

    try:
        df_dia.to_excel(caminho_arquivo_dia, index=False)
        print(f"Segunda validação anexada com sucesso em: {caminho_arquivo_dia}")
    except Exception as e:
        print(f"Erro ao salvar o arquivo do dia {caminho_arquivo_dia}: {e}")
        return None

    return caminho_arquivo_dia


# Alias para compatibilidade com chamadas existentes.
validar_ecos_manuais_no_ben = validar_ecos_manuais_via_api
