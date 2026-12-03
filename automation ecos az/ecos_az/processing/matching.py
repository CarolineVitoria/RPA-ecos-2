"""Seleção das pendências e casamento entre registros do controle e ECOs AZ."""

import re
from datetime import date, timedelta

from ecos_az.config.settings import (
    CAMPOS_AZ,
    CAMPOS_CSV,
    CAMPOS_DATA,
    DIAS_PENDENCIA,
    SITE_PARA_OBU,
    STATUS_IGNORADOS,
)


def _codigo(valor):
    return str(valor or "").strip().upper()


def vazio(registro, campo):
    """True se o campo está visível e vazio.

    A API omite campos sem permissão de visualização; omitido não é vazio,
    senão a RPA sobrescreveria um dado que não consegue enxergar.
    """
    return campo in registro and str(registro[campo] or "").strip() == ""


def selecionar_pendentes(registros, hoje=None):
    """Registros recentes, não cancelados, com algum campo por preencher."""
    limite = ((hoje or date.today()) - timedelta(days=DIAS_PENDENCIA)).isoformat()
    return [
        r for r in registros
        if _codigo(r.get("eco"))
        and _codigo(r.get("status")) not in STATUS_IGNORADOS
        and str(r.get("az_eco_register_date") or limite)[:10] >= limite
        and any(vazio(r, c) for c in (*CAMPOS_AZ, "change_bom"))
    ]


def obu_da_eco_az(linha):
    """Descobre a OBU da ECO AZ, ou None se não houver evidência única."""
    orgs = set(re.findall(r"_(N[A-Z][A-Z0-9])\b", linha["Primary Doc/Part"]))
    if len(orgs) == 1:
        return orgs.pop()
    return None if orgs else SITE_PARA_OBU.get(linha["Site"])


def _compativeis(registro, linhas):
    """ECOs AZ cuja OBU não contradiz a do registro."""
    obu = _codigo(registro.get("obu"))
    return [
        a for a in linhas
        if not obu or obu_da_eco_az(a) in (None, obu)
    ]


def casar(registros, df_az):
    """Casa registros com ECOs AZ. Retorna {id: (linha ou None, situação)}.

    'registros' deve conter TODOS os registros do controle, não só os pendentes:
    um registro já preenchido disputa a ECO AZ com os demais da mesma ECO HQ.
    """
    # ECOs da matriz também têm 'Origin ECO'; só as de site AZ são ECO local.
    linhas = [a for a in df_az.to_dict("records") if a["Site"].upper().startswith("AZ_")]
    por_numero = {_codigo(a["ECO No"]): a for a in linhas}
    por_origem = {}
    for a in linhas:
        for origem in re.split(r"[,;\s]+", _codigo(a["Origin ECO"])):
            if origem:
                por_origem.setdefault(origem, []).append(a)

    ja_usadas = {_codigo(r.get("az_eco_no")) for r in registros} - {""}
    por_eco = {}
    for r in registros:
        por_eco.setdefault(_codigo(r.get("eco")), []).append(r)

    resultado = {}
    for eco, grupo in por_eco.items():
        livres = [a for a in por_origem.get(eco, []) if _codigo(a["ECO No"]) not in ja_usadas]
        abertos = []
        for r in grupo:
            numero = _codigo(r.get("az_eco_no"))
            if numero:
                linha = por_numero.get(numero)
                resultado[r["id"]] = (linha, "OK" if linha else "ECO AZ NÃO ENCONTRADA")
            elif "az_eco_no" not in r:
                resultado[r["id"]] = (None, "SEM PERMISSÃO PARA VER AZ_ECO_NO")
            else:
                abertos.append(r)

        candidatos = {r["id"]: _compativeis(r, livres) for r in abertos}
        for r in abertos:
            opcoes = candidatos[r["id"]]
            if not livres:
                resultado[r["id"]] = (None, "ECO AZ NÃO ENCONTRADA")
                continue
            # Só casa quando há uma única opção e nenhum outro registro a disputa.
            disputada = len(opcoes) == 1 and any(
                opcoes[0] in candidatos[o["id"]] for o in abertos if o is not r
            )
            if len(opcoes) == 1 and not disputada:
                resultado[r["id"]] = (opcoes[0], "OK")
            else:
                numeros = ", ".join(a["ECO No"] for a in (opcoes or livres))
                resultado[r["id"]] = (None, f"REVISAR: {numeros}")
    return resultado


def montar_campos(registro, linha, html_az, html_hq):
    """Monta os campos a gravar: somente valores existentes em campos vazios."""
    valores = {"change_bom": html_hq.get("change_bom")}
    if linha:
        for campo, coluna in CAMPOS_CSV.items():
            valor = linha[coluna]
            if campo in CAMPOS_DATA:
                valor = _data_iso(valor)
            valores[campo] = valor
        valores["change_bom_az"] = html_az.get("change_bom")
        valores["model_az"] = html_az.get("model")
    return {c: v for c, v in valores.items() if v and vazio(registro, c)}


def _data_iso(valor):
    """'2026-11-25 13:53:57' (ou com barras) -> '2026-11-25'; inválida -> None."""
    texto = str(valor)[:10].replace("/", "-")
    try:
        return date.fromisoformat(texto).isoformat()
    except ValueError:
        return None
