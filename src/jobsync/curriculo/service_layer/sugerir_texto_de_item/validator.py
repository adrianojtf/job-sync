"""Validator de input para o caso de uso SugerirTextoDeItem."""
from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.service_layer.sugerir_texto_de_item.dtos import SugerirTextoDeItemInputDto
from jobsync.curriculo.service_layer.validacoes_sugestao import validar_refino, validar_tamanho_do_texto

DESTINOS_COM_SUGESTAO = (DestinoDoConteudo.RESPONSABILIDADE, DestinoDoConteudo.CONQUISTA)


class SugerirTextoDeItemInputValidator:
    @staticmethod
    def validar(input_dto: SugerirTextoDeItemInputDto) -> None:
        if input_dto.destino not in DESTINOS_COM_SUGESTAO:
            raise ValueError("Só uma responsabilidade ou conquista tem sugestão de IA.")
        if not input_dto.texto.strip():
            raise ValueError("Escreva o texto antes de pedir a sugestão.")
        validar_tamanho_do_texto(input_dto.texto)
        validar_refino(input_dto.refino)
