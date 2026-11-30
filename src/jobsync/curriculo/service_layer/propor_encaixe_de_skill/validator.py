"""Validator de input para o caso de uso ProporEncaixeDeSkill."""

from jobsync.curriculo.service_layer.propor_encaixe_de_skill.dtos import ProporEncaixeDeSkillInputDto


class ProporEncaixeDeSkillInputValidator:
    @staticmethod
    def validar(input_dto: ProporEncaixeDeSkillInputDto) -> None:
        """Levanta ValueError se a skill estiver vazia."""
        if not input_dto.skill or not input_dto.skill.strip():
            raise ValueError("Informe a skill a adicionar.")
