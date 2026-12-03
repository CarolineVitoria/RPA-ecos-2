"""Processamento dos títulos de e-mail coletados do Outlook."""

import pandas as pd

from ecos.processing.io_utils import remove_before_last_newline


def processar_emails(lista_emails):
    """Filtra e-mails NPDM e extrai código ECO e data."""
    df = pd.DataFrame({"Título do E-mail": lista_emails})

    df_output = df[df["Título do E-mail"].str.contains("NPDM")].copy()

    new = df_output["Título do E-mail"].str.split("] ", n=1, expand=True)
    df_output["First Name"] = new[1]

    new1 = df_output["First Name"].str.split(" :", n=1, expand=True)
    df_output["codigo"] = new1[0]
    df_output.drop(columns=["First Name"], inplace=True)

    df_output["Título do E-mail"] = df_output["Título do E-mail"].apply(
        remove_before_last_newline
    )

    df_output["data_ajustada"] = df_output["Título do E-mail"]
    df_output = df_output.drop(columns=["Título do E-mail"])

    df_output.insert(0, "Org Code", "")

    df_output = df_output.rename(columns={
        "codigo": "Common ECO No",
        "data_ajustada": "Receiving Date④",
    })

    return df_output
