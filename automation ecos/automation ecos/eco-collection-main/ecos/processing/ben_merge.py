"""Junção dos e-mails processados com os arquivos do BEN e os CSVs do NPDM."""

import os

import pandas as pd

from ecos.config.settings import PATH_TEMPORARIOS
from ecos.processing.io_utils import ler_csv_seguro, ler_excel_seguro


def juntar_com_ben(df_output):
    """Junta os e-mails processados com os arquivos baixados do BEN."""
    colunas = ["Org Code", "Common ECO No", "Receiving Date④"]

    df_display = ler_excel_seguro(
        os.path.join(PATH_TEMPORARIOS, "ECR Managed List_DISPLAY.xls"), colunas
    )
    df_medd = ler_excel_seguro(
        os.path.join(PATH_TEMPORARIOS, "ECR Managed List_MEDIA.xls"), colunas
    )
    df_ppc = ler_excel_seguro(
        os.path.join(PATH_TEMPORARIOS, "ECR Managed List_PC.xls"), colunas
    )
    df_carr = ler_excel_seguro(
        os.path.join(PATH_TEMPORARIOS, "ECR Managed List_CARAUD.xls"), colunas
    )

    juntou = pd.concat([df_display, df_medd, df_ppc, df_carr], ignore_index=True)

    # ── Remove ECOs que já existem no BEN ─────────────────────────────────────
    dataframe2_filtered = df_output[
        ~df_output["Common ECO No"].isin(juntou["Common ECO No"])
    ]

    result_dataframe = pd.concat([juntou, dataframe2_filtered], ignore_index=True)

    # ── Salva junção intermediária ────────────────────────────────────────────
    juncao_path = os.path.join(PATH_TEMPORARIOS, "juncao.xlsx")
    result_dataframe.to_excel(juncao_path, index=False)
    print(f"Junção salva em: {juncao_path}")

    eco_pesquisa = ",".join(result_dataframe["Common ECO No"].dropna().astype(str))

    return result_dataframe, eco_pesquisa


def juntar_csv_npdm():
    """Junta os CSVs exportados do NPDM (TV + CAR) em um único arquivo."""
    tv_path = os.path.join(PATH_TEMPORARIOS, "TV.csv")
    car_path = os.path.join(PATH_TEMPORARIOS, "CAR.csv")
    out_path = os.path.join(PATH_TEMPORARIOS, "export.csv")

    tv = ler_csv_seguro(tv_path)
    car = ler_csv_seguro(car_path)

    if tv is not None and car is not None:
        tv_car_juncao = pd.concat([tv, car], ignore_index=True)
        tv_car_juncao.to_csv(out_path, index=False)
        print("CSV TV + CAR unidos com sucesso.")
    elif tv is not None:
        os.rename(tv_path, out_path)
        print("Apenas CSV TV encontrado, renomeado.")
    else:
        print("Nenhum CSV encontrado para junção.")
