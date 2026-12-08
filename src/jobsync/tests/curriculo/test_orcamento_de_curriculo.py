from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.orcamento_de_curriculo import (
    LIMITE_COMPRIMIDA,
    LIMITE_DAS_MAIS_ANTIGAS,
    LIMITE_DAS_RECENTES,
    LIMITE_DO_MAIS_RECENTE,
    OrcamentoDeCurriculo,
)


def _experiencia(cargo: str, conquistas: int = 4, responsabilidades: int = 4) -> ExperienciaAdaptada:
    return ExperienciaAdaptada(
        cargo=cargo,
        empresa="Kron",
        periodo="2020",
        conquistas=tuple(f"{cargo} conquista {n}" for n in range(conquistas)),
        contexto="Contexto.",
        responsabilidades=tuple(f"{cargo} responsabilidade {n}" for n in range(responsabilidades)),
    )


def _itens(experiencia: ExperienciaAdaptada) -> int:
    return len(experiencia.conquistas) + len(experiencia.responsabilidades)


class TestOrcamentoDeCurriculo:
    def test_o_cargo_mais_recente_recebe_o_maior_limite_e_os_antigos_o_menor(self):
        experiencias = [_experiencia(f"Cargo {n}", 6, 6) for n in range(5)]

        resultado = OrcamentoDeCurriculo().aplicar(experiencias, [False] * 5)

        assert [_itens(e) for e in resultado] == [
            LIMITE_DO_MAIS_RECENTE,
            LIMITE_DAS_RECENTES,
            LIMITE_DAS_RECENTES,
            LIMITE_DAS_MAIS_ANTIGAS,
            LIMITE_DAS_MAIS_ANTIGAS,
        ]

    def test_experiencia_dentro_do_limite_nao_muda(self):
        original = _experiencia("Cargo", 2, 1)

        resultado = OrcamentoDeCurriculo().aplicar([original], [False])

        assert resultado == (original,)

    def test_mantem_as_conquistas_antes_das_responsabilidades_e_a_ordem_de_cada_lista(self):
        original = _experiencia("Cargo", 6, 6)

        (resultado,) = OrcamentoDeCurriculo().aplicar([original], [False])

        assert resultado.conquistas == original.conquistas[: len(resultado.conquistas)]
        assert resultado.conquistas == original.conquistas
        assert len(resultado.responsabilidades) == LIMITE_DO_MAIS_RECENTE - len(original.conquistas)
        assert resultado.responsabilidades == original.responsabilidades[: len(resultado.responsabilidades)]

    def test_experiencia_comprimida_recebe_o_limite_minimo_mesmo_sendo_recente(self):
        experiencias = [_experiencia("Projeto pessoal", 6, 6)]

        (resultado,) = OrcamentoDeCurriculo().aplicar(experiencias, [True])

        assert _itens(resultado) == LIMITE_COMPRIMIDA

    def test_a_ordem_e_o_resto_da_experiencia_nao_mudam(self):
        experiencias = [_experiencia("Primeiro", 6, 6), _experiencia("Segundo", 6, 6)]

        resultado = OrcamentoDeCurriculo().aplicar(experiencias, [False, False])

        assert [e.cargo for e in resultado] == ["Primeiro", "Segundo"]
        assert all(e.contexto == "Contexto." and e.empresa == "Kron" for e in resultado)

    def test_o_contexto_e_as_skills_ficam_intactos(self):
        original = _experiencia("Cargo", 6, 6)

        (resultado,) = OrcamentoDeCurriculo().aplicar([original], [True])

        assert resultado.contexto == original.contexto
        assert resultado.skills == original.skills
