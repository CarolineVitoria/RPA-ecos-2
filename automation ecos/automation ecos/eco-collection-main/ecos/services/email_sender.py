"""Envio do relatório diário por e-mail via serviço HTTP SMTP corporativo.

Em vez de falar SMTP diretamente, o robô faz um POST multipart para o
serviço definido em settings.SMTP_ENDPOINT, que dispara o e-mail.
"""

from datetime import date
from pathlib import Path

import requests

from ecos.config.settings import (
    SMTP_ENDPOINT,
    carregar_usuarios,
    carregar_usuarios_cc,
)


class EmailAutomation:
    """Envio de e-mails (com anexos) através do serviço SMTP corporativo."""

    def __init__(self, destinatarios, cc=None):
        """destinatarios: lista de e-mails (obrigatório). cc: lista (opcional)."""
        self.destinatarios = destinatarios
        self.cc = cc or []

    def enviar_relatorio(self, arquivo):
        """Envia o relatório de ECOs por e-mail, com o arquivo como anexo."""
        arquivo = Path(arquivo)
        if not arquivo.exists():
            raise FileNotFoundError(f"Relatório não encontrado: {arquivo}")

        hoje = date.today()
        assunto = f"Eco dia: {hoje}"
        corpo = self._montar_corpo_email(hoje)

        print("Preparando envio do e-mail...")
        self._enviar(assunto=assunto, corpo=corpo, arquivos=[arquivo])
        print("E-mail enviado com sucesso.")

    def _montar_corpo_email(self, data):
        """Monta o corpo HTML do e-mail."""
        return f"""
        <html>
            <body>
                <p>Prezados,</p>
                <p>
                    Segue em anexo a planilha de <b>ECOs</b>
                    referente ao dia <b>{data}</b>.
                </p>
                <br>
                <p>
                    Atenciosamente,<br>
                    RPA ECO
                </p>
            </body>
        </html>
        """

    def _preparar_anexos(self, arquivos):
        """Abre os arquivos que serão enviados como anexos (campo 'Files')."""
        anexos = []
        try:
            for arquivo in arquivos:
                arquivo = Path(arquivo)
                if not arquivo.exists():
                    raise FileNotFoundError(f"Anexo não encontrado: {arquivo}")
                anexos.append(("Files", open(arquivo, "rb")))
            return anexos
        except Exception:
            self._fechar_anexos(anexos)
            raise

    @staticmethod
    def _fechar_anexos(anexos):
        """Fecha os arquivos abertos, ignorando erros de fechamento."""
        for _, arquivo in anexos:
            try:
                arquivo.close()
            except Exception:
                pass

    def _enviar(self, assunto, corpo, arquivos=None):
        """Envia o e-mail através do endpoint SMTP (multipart/form-data)."""
        arquivos = arquivos or []
        anexos = self._preparar_anexos(arquivos)

        try:
            dados = {
                "Subject": assunto,
                "Body": corpo,
                "To": ",".join(self.destinatarios),
                "CC": ",".join(self.cc),
            }

            response = requests.post(
                SMTP_ENDPOINT,
                data=dados,
                files=anexos,
                timeout=60,
            )

            if response.status_code != 200:
                raise RuntimeError(
                    "Não foi possível enviar o e-mail. "
                    f"Status Code: {response.status_code}. "
                    f"Resposta: {response.text}"
                )
        except requests.RequestException as erro:
            raise RuntimeError(
                f"Erro de comunicação com o serviço SMTP: {erro}"
            ) from erro
        finally:
            self._fechar_anexos(anexos)


def enviar_relatorio(driver, caminho_arquivo):
    """Envia o relatório do dia por e-mail.

    Mantém a assinatura antiga (recebe 'driver') por compatibilidade com o
    pipeline, mas o envio agora é via serviço HTTP SMTP e o driver é ignorado.
    """
    email = EmailAutomation(
        destinatarios=carregar_usuarios(),
        cc=carregar_usuarios_cc(),
    )
    email.enviar_relatorio(arquivo=caminho_arquivo)
