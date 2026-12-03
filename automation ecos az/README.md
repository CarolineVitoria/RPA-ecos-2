# RPA ECO AZ

Complementa a RPA de coleta de ECOs: preenche no ECO CONTROL os campos da
"segunda atualização" (ECO local / AZ). Não mexe em campos manuais.

## Fluxo

1. Lê no ECO CONTROL os registros recentes com campos por preencher.
2. Busca no NPDM a ECO HQ e a ECO AZ e baixa os HTMLs necessários.
3. Casa a ECO AZ com o registro por `Origin ECO` e OBU.
4. Grava via `PATCH /ecos/{id}`, **somente em campos vazios**.
5. Gera `ECOS_email/ECO-AZ_<data>.xlsx` e envia por e-mail.

Casamento ambíguo não é gravado: aparece como `REVISAR` no relatório.

## Campos

| Campo | Origem no NPDM (ECO AZ) |
|---|---|
| `az_eco_no` | ECO No |
| `change_reason2` | Change Reason |
| `az_eco_creation_date` | Creation Date |
| `effective_date` | Effective Date |
| `second_aprov_rd_finish_1` | Approved Date |
| `change_reason_az` | Title |
| `change_bom_az`, `model_az` | HTML de detalhes |
| `change_bom` | HTML da ECO HQ, quando a primeira RPA deixou vazio |

`Site origem` e `Site SP` saem só no relatório: o ECO CONTROL não tem esses campos.

## Configuração

1. Python 3.12, `pip install -r requirements.txt` e a pasta `pytesseract/` da
   primeira RPA copiada para esta raiz.
2. Copiar `.env.example` para `.env` e preencher.
3. Conta técnica no ECO CONTROL com `can_view` e `can_edit` nos campos da tabela
   acima, e `can_view` em `eco`, `obu`, `status` e `az_eco_register_date`.
4. `NPDM_XPATH_ORIGIN_ECO`: XPath do campo de busca "Origin ECO" no NPDM.

Não rodar junto com a primeira RPA: ambas fecham o Chrome e controlam a tela.

## Uso

```
python main.py                     # simula, não grava
python main.py --gravar            # execução real
python main.py --csv export.csv    # usa exports já baixados, sem abrir o NPDM
python -m unittest discover tests  # testes
```
