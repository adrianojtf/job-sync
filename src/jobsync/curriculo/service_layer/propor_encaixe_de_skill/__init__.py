"""Caso de uso: propor o encaixe de uma skill do ATS nas responsabilidades existentes."""

from jobsync.curriculo.service_layer.propor_encaixe_de_skill.dtos import ProporEncaixeDeSkillInputDto
from jobsync.curriculo.service_layer.propor_encaixe_de_skill.service import ProporEncaixeDeSkill

__all__ = ["ProporEncaixeDeSkill", "ProporEncaixeDeSkillInputDto"]
