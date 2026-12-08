"""Validator de input para o caso de uso AplicarCompletudeNoPerfil."""

from jobsync.curriculo.domain.completude_do_perfil import TipoDePerguntaDeCompletude
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil.dtos import (
    AplicarCompletudeNoPerfilInputDto,
)


class AplicarCompletudeNoPerfilInputValidator:
    @staticmethod
    def validar(input_dto: AplicarCompletudeNoPerfilInputDto) -> None:
        """Levanta ValueError sem confirmação, sem respostas, com resposta em branco ou versão sem tecnologia."""
        if not input_dto.confirmado:
            raise ValueError("Confirme as respostas antes de gravá-las no perfil.")
        if not input_dto.respostas:
            raise ValueError("Informe ao menos uma resposta para gravar no perfil.")
        for resposta in input_dto.respostas:
            if not resposta.resposta or not resposta.resposta.strip():
                raise ValueError("A resposta não pode ser vazia.")
            if resposta.tipo is TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA and not (resposta.tecnologia or "").strip():
                raise ValueError("Informe a tecnologia da versão.")
