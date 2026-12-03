"""Testes sem rede: python -m unittest discover tests"""

import os
import tempfile
import unittest
from datetime import date

import pandas as pd

from ecos_az.pipeline import processar
from ecos_az.processing.matching import casar, montar_campos, selecionar_pendentes
from ecos_az.processing.npdm_dados import ler_html


def az(numero, origem, site="AZ_LCD TV Division(SP)", parte="", **extra):
    return {
        "ECO No": numero, "Origin ECO": origem, "Site": site, "Primary Doc/Part": parte,
        "Change Reason": "BOM Sync.", "Title": "Titulo AZ",
        "Creation Date": "2026-11-16 17:15:22", "Effective Date": "2026-11-16 00:00:00",
        "Approved Date": "2026-11-24 17:20:58", **extra,
    }


def reg(id_, eco, obu=None, **extra):
    campos = dict.fromkeys([
        "az_eco_no", "change_reason2", "change_bom_az", "az_eco_creation_date",
        "effective_date", "second_aprov_rd_finish_1", "change_reason_az", "model_az",
        "change_bom", "az_eco_register_date", "status",
    ])
    return {**campos, "id": id_, "eco": eco, "obu": obu, **extra}


OLED = az("E99QB00039", "EKLQA00977", "AZ_OLED TV Division(SP)", "Part:X@GLZ.ESSP_NWD")
OLZ = az("E9LQB00024", "EKLQA00977", "AZ_OLZ Export Product Division", "Part:X@GLZ.ESSP_NWZ")


class Casamento(unittest.TestCase):
    def casar(self, registros, linhas):
        return {k: (v[0] and v[0]["ECO No"], v[1])
                for k, v in casar(registros, pd.DataFrame(linhas)).items()}

    def test_uma_hq_com_varias_az_casa_pela_obu(self):
        r = self.casar([reg(1, "EKLQA00977", "NWD"), reg(2, "EKLQA00977", "NWZ")], [OLED, OLZ])
        self.assertEqual(r, {1: ("E99QB00039", "OK"), 2: ("E9LQB00024", "OK")})

    def test_sem_obu_e_varias_az_vai_para_revisao(self):
        r = self.casar([reg(1, "EKLQA00977")], [OLED, OLZ])
        self.assertIsNone(r[1][0])
        self.assertIn("REVISAR", r[1][1])

    def test_dois_registros_disputando_a_mesma_az_vao_para_revisao(self):
        r = self.casar([reg(1, "H", "NW1"), reg(2, "H", "NWE")], [az("A1", "H")])
        self.assertTrue(all(v[0] is None and "REVISAR" in v[1] for v in r.values()))

    def test_obu_contraditoria_nao_casa(self):
        self.assertIsNone(self.casar([reg(1, "EKLQA00977", "NW1")], [OLED])[1][0])

    def test_eco_da_matriz_com_origem_nao_e_eco_az(self):
        r = self.casar([reg(1, "H")], [az("EKLQ9", "H", "KR_LCD TV Division")])
        self.assertEqual(r[1], (None, "ECO AZ NÃO ENCONTRADA"))

    def test_az_ja_usada_por_outro_registro_nao_e_reaproveitada(self):
        r = self.casar([reg(1, "H", az_eco_no="A1"), reg(2, "H")], [az("A1", "H")])
        self.assertEqual(r, {1: ("A1", "OK"), 2: (None, "ECO AZ NÃO ENCONTRADA")})


class Campos(unittest.TestCase):
    def test_nao_sobrescreve_nem_grava_vazio(self):
        r = reg(1, "H", effective_date="2026-01-01")
        campos = montar_campos(r, az("A1", "H", **{"Approved Date": ""}), {}, {})
        self.assertNotIn("effective_date", campos)
        self.assertNotIn("second_aprov_rd_finish_1", campos)
        self.assertNotIn("change_bom_az", campos)
        self.assertEqual(campos["az_eco_creation_date"], "2026-11-16")

    def test_campo_oculto_por_permissao_nao_e_gravado(self):
        r = reg(1, "H")
        del r["model_az"]
        self.assertNotIn("model_az", montar_campos(r, az("A1", "H"), {"model": "M"}, {}))

    def test_pendentes(self):
        rs = [reg(1, "A", az_eco_register_date="2026-11-30"),
              reg(2, "B", az_eco_register_date="2020-01-01"),
              reg(3, "C", status="CANCELLED"), reg(4, "D")]
        self.assertEqual([r["id"] for r in selecionar_pendentes(rs, date(2026, 12, 2))], [1, 4])


class Fluxo(unittest.TestCase):
    def test_html_e_simulacao_nao_gravam(self):
        class Api:
            chamadas = []

            def atualizar(self, *args):
                self.chamadas.append(args)

        with tempfile.TemporaryDirectory() as pasta:
            t = "<table><tr><th>a</th><th>b</th></tr><tr><td>x</td><td>y</td></tr></table>"
            html = ("<table><tr><td>ECO No</td><td>E99QB00039</td></tr></table>" + t * 7
                    + "<table><tr><th>Model No.</th></tr><tr><td>OLED65G7PSA.AWZQLSZ</td></tr></table>")
            with open(os.path.join(pasta, "E99QB00039.html"), "w", encoding="utf-8") as f:
                f.write(html)
            self.assertEqual(ler_html("E99QB00039", pasta),
                             {"change_bom": "YES", "model": "OLED65G7PSA.AWZQLSZ"})
            rs = [reg(1, "EKLQA00977", "NWD")]
            df = pd.DataFrame([OLED])
            processar(Api(), rs, rs, df, False, pasta)
            self.assertEqual(Api.chamadas, [])
            linhas = processar(Api(), rs, rs, df, True, pasta)
            self.assertEqual(Api.chamadas[0][1]["model_az"], "OLED65G7PSA.AWZQLSZ")
            self.assertIn("GRAVADO", linhas[0]["Situação"])


if __name__ == "__main__":
    unittest.main()
