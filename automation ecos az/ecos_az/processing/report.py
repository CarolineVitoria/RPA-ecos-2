"""Relatório Excel do dia com o resultado da atualização."""

import os
from datetime import date

import pandas as pd

from ecos_az.config.settings import CAMPOS_AZ, PATH_ENVIO


def gerar_relatorio(linhas, pasta=PATH_ENVIO):
    """Salva o relatório. 'Site origem' e 'Site SP' só existem aqui: o ECO
    CONTROL ainda não tem esses campos."""
    colunas = ["eco", "obu", "Site origem", "Site SP", "change_bom", *CAMPOS_AZ, "Situação"]
    caminho = os.path.join(pasta, f"ECO-AZ_{date.today()}.xlsx")
    pd.DataFrame(linhas, columns=colunas).to_excel(caminho, index=False)
    print(f"Relatório salvo em: {caminho}")
    return caminho
