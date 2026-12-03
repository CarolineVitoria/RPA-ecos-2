"""Ponto de entrada da RPA de ECOs AZ.

python main.py                      simula: consulta tudo, não grava nada
python main.py --gravar             grava no ECO CONTROL e envia o e-mail
python main.py --csv a.csv [b.csv]  usa exports já baixados, sem abrir o NPDM
"""

import argparse

from ecos_az.pipeline import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RPA de ECOs AZ")
    parser.add_argument("--gravar", action="store_true", help="grava no ECO CONTROL")
    parser.add_argument("--csv", nargs="+", help="exports do NPDM já baixados")
    args = parser.parse_args()
    run(gravar=args.gravar, csvs=args.csv)
