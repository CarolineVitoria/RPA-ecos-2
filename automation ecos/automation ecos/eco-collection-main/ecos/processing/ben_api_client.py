"""Cliente HTTP da API where-used-model (BEN).

Encapsula o enroll (obtenção do Bearer token), a consulta por orgCode e o
parsing dos CSVs retornados, usados pela segunda validação das ECOs manuais.
"""

import io
import os
from time import sleep

import pandas as pd
import requests

from ecos.config.settings import (
    API_BASE_URL,
    API_DELAY,
    API_ENROLL_PAYLOAD,
    ORG_CODES_POR_GRUPO,
)

# Sessão HTTP reutilizável (keep-alive) para evitar reabrir conexão a cada chamada.
_SESSION = requests.Session()


def obter_api_key():
    """Faz o enroll e retorna o api_key (usado como Bearer token)."""
    resp = _SESSION.post(
        f"{API_BASE_URL}/enroll",
        headers={"accept": "application/json", "Content-Type": "application/json"},
        json=API_ENROLL_PAYLOAD,
    )
    resp.raise_for_status()
    api_key = resp.json().get("api_key")
    if not api_key:
        raise RuntimeError(f"api_key não encontrado na resposta do enroll: {resp.text}")
    return api_key


def org_group_do_site(site):
    """Mapeia o 'site' (table[0].iloc[2,1]) para o orgGroup correspondente.

    TV -> DISPLAY, Monitor -> PC, Media -> MEDIA. Retorna None se não bater.
    """
    texto = str(site)
    if "TV" in texto:
        return "DISPLAY"
    if "Monitor" in texto:
        return "PC"
    if "Media" in texto:
        return "MEDIA"
    return None


def _consultar_where_used_model(api_key, org_group, org_code, part_no):
    """Consulta a API where-used-model e retorna o conteúdo CSV (texto)."""
    resp = _SESSION.post(
        f"{API_BASE_URL}/pph/where-used-model?format=csv",
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "concat": False,
            "condition": "OR",
            "conn": "",
            "dMaster": False,
            "dMasterJoinFlag": "",
            "distinct": False,
            "endDate": "",
            "factoryCode": "",
            "families": "",
            "group": False,
            "onlyNewModel": False,
            "orgCode": org_code,
            "orgGroup": org_group,
            "partNo": part_no,
            "searchColumn": "",
            "startDate": "",
            "substitute": False,
        },
    )
    resp.raise_for_status()
    return resp.text


def _csv_tem_dados(conteudo_csv):
    """Retorna True se o CSV retornado da API tiver linhas de dados.

    A API sinaliza retorno vazio com '(no rows)'.
    """
    texto = (conteudo_csv or "").strip()
    if not texto or "(no rows)" in texto.lower():
        return False
    # Considera dados quando há ao menos uma linha além do cabeçalho.
    return len(texto.splitlines()) > 1


def _tem_producao(df):
    """Retorna True se a coluna 'PRODUCTION_PLAN' existir e tiver ao menos uma
    linha com 'Y' (algum modelo em produção)."""
    if df.empty or "PRODUCTION_PLAN" not in df.columns:
        return False
    valores = df["PRODUCTION_PLAN"].astype(str).str.strip().str.upper()
    return (valores == "Y").any()


def consultar_eco_via_api(api_key, eco, org_group, part_no, path_temporarios):
    """Consulta a API para cada orgCode do orgGroup, salva os CSVs em
    arquivos_temporarios e retorna (orgs_status, sem_producao).

    - orgs_status: lista de tuplas (org_code, 'YES'/'NO'), onde YES indica que
      aquela ORG tem algum modelo em produção (PRODUCTION_PLAN == 'Y').
    - sem_producao: True quando NENHUMA ORG com dados tem modelo em produção
      (todo o consolidado com PRODUCTION_PLAN == 'N').

    Gera '{ECO}_{orgCode}.csv' por orgCode e um '{ECO}.csv' concatenado.
    """
    org_codes = ORG_CODES_POR_GRUPO.get(org_group, [])
    orgs_status = []
    dfs_com_dados = []
    arquivos_apoio = []

    for i, org_code in enumerate(org_codes):
        try:
            conteudo_csv = _consultar_where_used_model(api_key, org_group, org_code, part_no)
        except Exception as e:
            print(f"   Erro na consulta {eco} / {org_code}: {e}")
            continue

        caminho_csv = os.path.join(path_temporarios, f"{eco}_{org_code}.csv")
        with open(caminho_csv, "w", encoding="utf-8", newline="") as f:
            f.write(conteudo_csv)
        arquivos_apoio.append(caminho_csv)

        if _csv_tem_dados(conteudo_csv):
            try:
                df_org = pd.read_csv(io.StringIO(conteudo_csv))
                dfs_com_dados.append(df_org)
                orgs_status.append((org_code, "YES" if _tem_producao(df_org) else "NO"))
            except Exception as e:
                print(f"   Erro ao ler CSV {eco} / {org_code}: {e}")

        # Pausa curta entre requisições (não após a última) para aliviar a API.
        if i < len(org_codes) - 1:
            sleep(API_DELAY)

    # Concatena os retornos com dados num único arquivo por ECO. Como todas as
    # ORGs têm as mesmas colunas, o conteúdo de uma é anexado ao fim da outra
    # (cabeçalho mantido uma única vez).
    sem_producao = False
    if dfs_com_dados:
        df_concat = pd.concat(dfs_com_dados, ignore_index=True)
        caminho_concat = os.path.join(path_temporarios, f"{eco}.csv")
        df_concat.to_csv(caminho_concat, index=False, encoding="utf-8")

        # Sem produção = há dados, mas nenhuma linha com PRODUCTION_PLAN == 'Y'.
        sem_producao = not _tem_producao(df_concat)

        # Limpa os arquivos de apoio, mantendo apenas o concatenado.
        for caminho in arquivos_apoio:
            try:
                os.remove(caminho)
            except OSError:
                pass

    return orgs_status, sem_producao
