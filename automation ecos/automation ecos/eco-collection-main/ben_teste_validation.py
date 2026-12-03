"""Script de teste isolado para a segunda validação via API (where-used-model).

Usa o arquivo de ECOs gerado para o dia de hoje na pasta ECOS_email e revisa
as ECOs marcadas como "MANUAL ANALYSIS" consultando a API do BEN.
"""

import os

from ecos.processing.report import caminho_arquivo_do_dia
from ecos.processing.validation import validar_ecos_manuais_via_api


def main():
    caminho = caminho_arquivo_do_dia()

    if not os.path.exists(caminho):
        print(f"Arquivo do dia não encontrado: {caminho}")
        print("Rode a primeira validação (validar_ecos) antes de testar a API.")
        return

    print(f"Usando arquivo do dia: {caminho}")
    resultado = validar_ecos_manuais_via_api(caminho)

    if resultado:
        print(f"Validação via API concluída. Arquivo atualizado: {resultado}")
    else:
        print("A validação via API não foi concluída. Verifique os logs acima.")


if __name__ == "__main__":
    main()
