"""Limpeza dos arquivos temporários e envio do log de execução."""

import os
from time import sleep

import requests
import send2trash

from ecos_az.config.settings import LOG_API_URL, PATH_TEMPORARIOS, RPA_ID


def _deletar_arquivos_temporarios():
    """Move para a lixeira todos os .xlsx, .csv, .xls e .html da pasta temporários."""
    for folder, _subfolders, files in os.walk(PATH_TEMPORARIOS):
        for file in files:
            if file.endswith((".xlsx", ".csv", ".xls", ".html")):
                caminho = os.path.join(folder, file)
                send2trash.send2trash(caminho)
                print(f"Removido: {caminho}")


def _enviar_log(rpa_id):
    """Envia log de execução para o Smart Office."""
    try:
        requests.post(LOG_API_URL, {"rpa_id": rpa_id})
        print(f"Log enviado com sucesso. RPA ID: {rpa_id}")
    except Exception as e:
        print(f"Falha ao enviar log: {e}")


def executar_cleanup(rpa_id=RPA_ID):
    """Executa limpeza dos arquivos temporários e envia log de conclusão."""
    sleep(2)
    _deletar_arquivos_temporarios()
    sleep(2)
    if rpa_id:
        _enviar_log(rpa_id)
    else:
        print("RPA_ID não configurado; log não enviado.")
    print("Cleanup concluído.")
