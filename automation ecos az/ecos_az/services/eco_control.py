"""Cliente da API do ECO CONTROL.

Usa PATCH /ecos/{id}: o endpoint /integrations/eco-automation só aceita os
campos da primeira automação e rejeita os campos da ECO AZ (extra="forbid").
"""

import requests

from ecos_az.config.settings import (
    ECO_CONTROL_API_BASE_URL,
    ECO_CONTROL_EMAIL,
    ECO_CONTROL_PASSWORD,
)

TIMEOUT = 60


class EcoControl:
    """Sessão autenticada no ECO CONTROL (token mantido só em memória)."""

    def __init__(self, sessao=None, base_url=ECO_CONTROL_API_BASE_URL):
        if not base_url:
            raise RuntimeError("ECO_CONTROL_API_BASE_URL não configurada no .env.")
        self.sessao = sessao or requests.Session()
        self.base_url = base_url

    def _chamar(self, metodo, caminho, **kwargs):
        resp = self.sessao.request(
            metodo, f"{self.base_url}{caminho}", timeout=TIMEOUT, **kwargs
        )
        if resp.status_code >= 400:
            raise RuntimeError(
                f"ECO CONTROL {metodo} {caminho}: HTTP {resp.status_code} - {resp.text[:300]}"
            )
        return resp.json()

    def login(self, email=ECO_CONTROL_EMAIL, senha=ECO_CONTROL_PASSWORD):
        """Autentica e guarda o Bearer token na sessão."""
        dados = self._chamar("POST", "/auth/login", json={"email": email, "password": senha})
        self.sessao.headers["Authorization"] = f"Bearer {dados['access_token']}"

    def listar_ecos(self):
        """Retorna todos os registros, percorrendo a paginação."""
        registros, pagina = [], 1
        while True:
            dados = self._chamar("GET", "/ecos", params={"page": pagina, "page_size": 500})
            registros.extend(dados["items"])
            if not dados["items"] or len(registros) >= dados["total"]:
                return registros
            pagina += 1

    def atualizar(self, eco_id, campos):
        """Atualiza somente os campos informados."""
        return self._chamar("PATCH", f"/ecos/{eco_id}", json=campos)
