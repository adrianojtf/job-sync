"""Testes do schema AnaliseVagaSchema (ida e volta do domínio)."""

import pytest

from jobsync.entrypoints.api.schemas.vaga import AnaliseVagaSchema
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _analise() -> AnaliseVaga:
    return AnaliseVaga(
        requisitos=(
            RequisitoTecnico(
                nome="Java",
                categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
                tipo=TipoRequisitoTecnico.EXPLICITO,
                origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
            ),
            RequisitoTecnico(
                nome="Comunicação",
                categoria=CategoriaRequisitoTecnico.HABILIDADE,
                tipo=TipoRequisitoTecnico.IMPLICITO,
                origem=OrigemRequisitoTecnico.INTERPRETACAO,
            ),
        ),
        ambiguidade=("Desejável Kafka",),
        texto_original="Vaga Java com Kafka",
    )


class TestAnaliseVagaSchema:
    def test_from_domain_usa_os_nomes_dos_enums(self):
        schema = AnaliseVagaSchema.from_domain(_analise())

        assert schema.requisitos[0].model_dump() == {
            "nome": "Java",
            "categoria": "TECNOLOGIA",
            "tipo": "EXPLICITO",
            "origem": "DESCRICAO_VAGA",
            "importancia": "ESPERADO",
            "importancia_incerta": True,
            "profundidade": None,
            "anos_minimos": None,
            "versao": None,
            "grupo": None,
            "grupo_aberto": False,
            "trecho_origem": None,
            "barreira": False,
            "descritivo": False,
            "nivel_minimo": None,
        }
        assert schema.ambiguidade == ["Desejável Kafka"]
        assert schema.texto_original == "Vaga Java com Kafka"

    def test_ida_e_volta_preserva_a_analise(self):
        analise = _analise()

        assert AnaliseVagaSchema.from_domain(analise).to_domain() == analise

    def test_origem_e_ambiguidade_sao_opcionais_na_entrada(self):
        schema = AnaliseVagaSchema.model_validate(
            {
                "requisitos": [{"nome": "Go", "categoria": "TECNOLOGIA", "tipo": "EXPLICITO"}],
                "texto_original": "Vaga Go",
            }
        )

        analise = schema.to_domain()

        assert analise.requisitos[0].origem == OrigemRequisitoTecnico.DESCONHECIDA
        assert analise.ambiguidade == ()

    def test_ida_e_volta_preserva_os_campos_novos(self):
        requisito = RequisitoTecnico(
            nome="java",
            categoria=CategoriaRequisitoTecnico.BANCO_DE_DADOS,
            tipo=TipoRequisitoTecnico.EXPLICITO,
            origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
            importancia=ImportanciaRequisito.OBRIGATORIO,
            importancia_incerta=False,
            profundidade=ProfundidadeExigida.SOLIDO,
            anos_minimos=5,
            versao=VersaoExigida("11", ou_superior=True),
            grupo="linguagem",
            grupo_aberto=True,
            trecho_origem="5 anos de Java 11+",
            barreira=True,
            descritivo=True,
        )
        analise = AnaliseVaga((requisito,), (), "Texto.", senioridade=Senioridade.SENIOR)

        schema = AnaliseVagaSchema.from_domain(analise)

        assert schema.requisitos[0].versao.valor == "11"
        assert schema.senioridade == "SENIOR"
        assert schema.to_domain() == analise

    def test_payload_antigo_sem_os_campos_novos_continua_valido(self):
        schema = AnaliseVagaSchema.model_validate(
            {
                "requisitos": [{"nome": "Go", "categoria": "TECNOLOGIA", "tipo": "EXPLICITO"}],
                "texto_original": "Vaga Go",
            }
        )

        requisito = schema.to_domain().requisitos[0]

        assert requisito.importancia == ImportanciaRequisito.ESPERADO
        assert requisito.importancia_incerta is True
        assert schema.to_domain().senioridade is None

    def test_rejeita_importancia_desconhecida(self):
        with pytest.raises(ValueError):
            AnaliseVagaSchema.model_validate(
                {
                    "requisitos": [
                        {"nome": "Go", "categoria": "TECNOLOGIA", "tipo": "EXPLICITO", "importancia": "MUITO"}
                    ],
                    "texto_original": "Vaga Go",
                }
            )

    def test_rejeita_anos_negativos(self):
        with pytest.raises(ValueError):
            AnaliseVagaSchema.model_validate(
                {
                    "requisitos": [
                        {"nome": "Go", "categoria": "TECNOLOGIA", "tipo": "EXPLICITO", "anos_minimos": -1}
                    ],
                    "texto_original": "Vaga Go",
                }
            )


class TestNivelMinimoNoSchema:
    def test_o_nivel_minimo_de_idioma_faz_a_ida_e_a_volta(self):
        analise = AnaliseVaga(
            requisitos=(
                RequisitoTecnico(
                    nome="Inglês",
                    categoria=CategoriaRequisitoTecnico.IDIOMA,
                    tipo=TipoRequisitoTecnico.EXPLICITO,
                    origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
                    nivel_minimo=NivelCefr.B2,
                ),
            ),
            ambiguidade=(),
            texto_original="Inglês B2",
        )

        schema = AnaliseVagaSchema.from_domain(analise)

        assert schema.requisitos[0].nivel_minimo == "B2"
        assert schema.to_domain() == analise

    def test_rejeita_nivel_que_nao_e_cefr(self):
        with pytest.raises(ValueError):
            AnaliseVagaSchema.model_validate(
                {
                    "requisitos": [
                        {"nome": "Inglês", "categoria": "IDIOMA", "tipo": "EXPLICITO", "nivel_minimo": "avançado"}
                    ],
                    "texto_original": "Vaga",
                }
            )
