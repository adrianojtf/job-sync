"""Validator de input para o caso de uso AplicarAdicaoDeSkillNoPerfil."""
from jobsync.curriculo.domain.adicao_de_skill import reescrita_so_acrescenta_a_skill
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil.dtos import (
    AplicarAdicaoDeSkillNoPerfilInputDto,
)


class AplicarAdicaoDeSkillNoPerfilInputValidator:
    @staticmethod
    def validar(input_dto: AplicarAdicaoDeSkillNoPerfilInputDto) -> None:
        """Levanta ValueError sem skill ou com uma reescrita que faz mais do que acrescentar a skill."""
        if not input_dto.skill or not input_dto.skill.strip():
            raise ValueError("Informe a skill a adicionar.")
        for substituicao in input_dto.substituicoes:
            if not reescrita_so_acrescenta_a_skill(substituicao.original, substituicao.nova, input_dto.skill):
                raise ValueError("A reescrita só pode acrescentar a skill ao texto original.")
