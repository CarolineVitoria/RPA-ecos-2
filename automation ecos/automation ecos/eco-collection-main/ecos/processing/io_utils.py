"""Utilitários de leitura/normalização de arquivos de dados (pandas)."""

import pandas as pd


def remove_before_last_newline(text):
    """Mantém apenas o conteúdo após o último newline."""
    if isinstance(text, str):
        return text.split("\n")[-1]
    return text


def ler_excel_seguro(caminho, colunas):
    """Lê um Excel e retorna apenas as colunas desejadas.

    Retorna um DataFrame vazio (com as colunas) se o arquivo não existir.
    """
    try:
        df = pd.read_excel(caminho)
        return df[colunas]
    except Exception:
        return pd.DataFrame(columns=colunas)


def ler_csv_seguro(caminho):
    """Lê um CSV e retorna o DataFrame. Retorna None se falhar."""
    try:
        return pd.read_csv(caminho)
    except Exception:
        return None


def normalizar_datas(df):
    """Converte colunas datetime para apenas a data (sem 00:00:00).

    Evita que datas re-lidas do Excel voltem como '2026-09-22 00:00:00'.
    """
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.date
    return df
