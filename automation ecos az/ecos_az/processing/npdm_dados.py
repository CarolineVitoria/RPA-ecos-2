"""Leitura dos arquivos do NPDM: export CSV e HTML de detalhes da ECO."""

import os

import pandas as pd

from ecos_az.config.settings import CAMPOS_CSV, PATH_TEMPORARIOS

COLUNAS = {*CAMPOS_CSV.values(), "Site", "Origin ECO", "Primary Doc/Part"}


def ler_exports(caminhos):
    """Lê e une os CSVs exportados do NPDM, sem repetir ECO."""
    dfs = []
    for caminho in caminhos:
        df = pd.read_csv(caminho, dtype=str, keep_default_na=False)
        faltando = COLUNAS - set(df.columns)
        if faltando:
            raise ValueError(f"{os.path.basename(caminho)} sem as colunas: {sorted(faltando)}")
        dfs.append(df)
    if not dfs:
        return pd.DataFrame(columns=sorted(COLUNAS))
    df = pd.concat(dfs, ignore_index=True).apply(lambda col: col.str.strip())
    return df[df["ECO No"] != ""].drop_duplicates("ECO No").reset_index(drop=True)


def ler_html(eco, pasta=PATH_TEMPORARIOS):
    """Retorna {'change_bom': 'YES'/'NO', 'model': ...} do HTML da ECO.

    Só devolve o que conseguiu ler: dado ausente nunca vira 'NO'.
    Usa as mesmas tabelas da primeira RPA (0 = cabeçalho, 7 = BOM, 8 = modelos).
    """
    caminho = os.path.join(pasta, f"{eco}.html")
    if not os.path.exists(caminho):
        return {}

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            tabelas = pd.read_html(f)
        if str(tabelas[0].iloc[0, 1]).strip() != eco:
            print(f"Aviso: {eco}.html pertence a outra ECO; ignorado.")
            return {}
    except Exception as e:
        print(f"Aviso: falha ao ler {eco}.html: {e}")
        return {}

    dados = {}
    if len(tabelas) > 7:
        bom = tabelas[7].fillna("").astype(str)
        tem_bom = bom.apply(lambda col: col.str.strip() != "").to_numpy().any()
        dados["change_bom"] = "YES" if tem_bom else "NO"
    if len(tabelas) > 8 and "Model No." in tabelas[8].columns:
        modelos = tabelas[8]["Model No."].dropna().astype(str).str.strip()
        modelos = list(dict.fromkeys(m for m in modelos if m))
        if modelos:
            dados["model"] = "\n".join(modelos)
    return dados
