"""Geração do relatório Excel final do dia."""

import os
from datetime import date, datetime

import pandas as pd

from ecos.config.settings import PATH_ENVIO, PATH_TEMPORARIOS


def nome_arquivo_do_dia():
    """Retorna o nome padronizado do arquivo de relatório do dia."""
    return f"ECR-change_reason_{date.today()}.xlsx"


def caminho_arquivo_do_dia():
    """Retorna o caminho completo do arquivo de relatório do dia."""
    return os.path.join(PATH_ENVIO, nome_arquivo_do_dia())


def gerar_relatorio(result_dataframe):
    """Cruza a junção com o CSV do NPDM e gera o Excel final."""
    export = pd.read_csv(os.path.join(PATH_TEMPORARIOS, "export.csv"))
    export = export[
        ["ECO No", "Change Reason", "Approved Date", "Title", "Origin ECO", "ECO Type"]
    ]

    # ── Alinha índices com result_dataframe ───────────────────────────────────
    export = export.set_index("ECO No")
    export = export.reindex(index=result_dataframe["Common ECO No"])
    export = export.reset_index()

    # ── Insere Org Code ────────────────────────────────────────────────────────
    export.insert(0, "Org Code", result_dataframe["Org Code"].values)

    # ── Ajusta datas ───────────────────────────────────────────────────────────
    export["Approved Date"] = (
        export["Approved Date"]
        .str.replace("-", "/")
        .str.split(" ")
        .str[0]
    )
    export["Approved Date"] = pd.to_datetime(
        export["Approved Date"], errors="coerce"
    ).dt.date

    export = export.drop_duplicates()

    # ── Colunas adicionais ─────────────────────────────────────────────────────
    export["AZ ECO REGISTER DATE"] = datetime.now().date()
    export["Auto ECR?"] = export["Org Code"].apply(
        lambda x: "YES" if pd.notnull(x) and str(x).strip() != "" else ""
    )

    # ── Ordena: Org Code preenchido primeiro, vazio ordenado por ECO No ────────
    org_code_not_empty = export[
        export["Org Code"].notna() & (export["Org Code"] != "")
    ]
    org_code_empty = export[
        export["Org Code"].isna() | (export["Org Code"] == "")
    ]
    org_code_empty = org_code_empty.iloc[
        org_code_empty["Common ECO No"].str[1:3].argsort()
    ]

    export = pd.concat([org_code_not_empty, org_code_empty])
    export = export.reset_index(drop=True)

    # ── Salva Excel final ──────────────────────────────────────────────────────
    caminho_final = caminho_arquivo_do_dia()
    export.to_excel(caminho_final, index=False)
    print(f"Relatório final salvo em: {caminho_final}")

    return caminho_final
