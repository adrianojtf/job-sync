import pytest

from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga.adapters.serializador_analise import analise_de_json, analise_para_json
from jobsync.vaga.domain.analise_vaga import (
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


def _requisito_completo():
    return RequisitoTecnico(
        nome="java",
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=ImportanciaRequisito.OBRIGATORIO,
        importancia_incerta=False,
        profundidade=ProfundidadeExigida.SOLIDO,
        anos_minimos=5,
        versao=VersaoExigida("11", ou_superior=True),
        grupo="linguagem",
        grupo_aberto=True,
        trecho_origem="5 anos de Java 11 ou superior",
        barreira=True,
        descritivo=False,
        nivel_minimo=NivelCefr.B2,
    )


class TestSerializadorAnalise:
    def test_a_analise_completa_faz_a_ida_e_a_volta(self):
        analise = AnaliseVaga(
            requisitos=(_requisito_completo(),),
            ambiguidade=("trecho ambíguo",),
            texto_original="Texto da vaga.",
            senioridade=Senioridade.SENIOR,
        )

        assert analise_de_json(analise_para_json(analise)) == analise

    def test_json_antigo_sem_os_campos_novos_usa_os_valores_padrao(self):
        antigo = {
            "requisitos": [
                {"nome": "python", "categoria": "TECNOLOGIA", "tipo": "EXPLICITO", "origem": "DESCRICAO_VAGA"}
            ],
            "ambiguidade": [],
            "texto_original": "Texto.",
        }

        analise = analise_de_json(antigo)

        requisito = analise.requisitos[0]
        assert requisito.importancia == ImportanciaRequisito.ESPERADO
        assert requisito.importancia_incerta is True
        assert requisito.versao is None
        assert requisito.nivel_minimo is None
        assert analise.senioridade is None

    def test_o_json_gerado_usa_nomes_das_enumeracoes_e_tipos_simples(self):
        analise = AnaliseVaga(requisitos=(_requisito_completo(),), ambiguidade=(), texto_original="T.")

        dados = analise_para_json(analise)["requisitos"][0]

        assert dados["importancia"] == "OBRIGATORIO"
        assert dados["profundidade"] == "SOLIDO"
        assert dados["versao"] == {"valor": "11", "ou_superior": True}
        assert dados["anos_minimos"] == 5
        assert dados["nivel_minimo"] == "B2"

    def test_rejeita_enumeracao_desconhecida_no_json(self):
        invalido = {
            "requisitos": [
                {
                    "nome": "x",
                    "categoria": "TECNOLOGIA",
                    "tipo": "EXPLICITO",
                    "origem": "DESCRICAO_VAGA",
                    "importancia": "INVENTADA",
                }
            ],
            "ambiguidade": [],
            "texto_original": "T.",
        }

        with pytest.raises(KeyError):
            analise_de_json(invalido)
