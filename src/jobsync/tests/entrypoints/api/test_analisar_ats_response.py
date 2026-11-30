from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.ats_score.domain.calculador_de_nota import AlertaAts, FaixaDaNota
from jobsync.ats_score.domain.resultado_ats_score import ResultadoAtsScore
from jobsync.curriculo import Curriculo
from jobsync.curriculo.service_layer.analisar_ats_vaga.dtos import AnalisarAtsVagaOutputDto
from jobsync.entrypoints.api.schemas.curriculo import AnalisarAtsResponse
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)


def _dto(resultado: ResultadoAtsScore) -> AnalisarAtsVagaOutputDto:
    return AnalisarAtsVagaOutputDto(
        curriculo=Curriculo(nome_completo="Fulano", email="f@e.com", linkedin="", secoes=()),
        analise_vaga=AnaliseVaga((), (), "texto"),
        resultado_ats=resultado,
        sugestoes=("Cite Kafka.",),
    )


def _requisito(nome="kafka", **campos):
    return RequisitoTecnico(
        nome,
        CategoriaRequisitoTecnico.TECNOLOGIA,
        TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA,
        **campos,
    )


class TestAnalisarAtsResponse:
    def test_devolve_os_campos_novos_de_forma_aditiva(self):
        requisito = _requisito(importancia=ImportanciaRequisito.OBRIGATORIO, profundidade=ProfundidadeExigida.SOLIDO)
        resultado = ResultadoAtsScore(
            nota=69,
            requisitos_faltantes=(requisito,),
            avaliacoes=(
                AvaliacaoRequisito(requisito, SituacaoRequisito.AUSENTE),
                AvaliacaoRequisito(_requisito("java"), SituacaoRequisito.APENAS_CITADO, "Java, Python"),
                AvaliacaoRequisito(_requisito("go"), SituacaoRequisito.APENAS_CITADO, "Go", via_grupo=True),
            ),
            faixa=FaixaDaNota.BAIXA,
            alertas=(AlertaAts("IDIOMA_NAO_COMPROVADO", "ingles"),),
            anos_calculados=5.9,
        )

        resposta = AnalisarAtsResponse.from_dto(_dto(resultado))

        assert resposta.nota == 69
        assert resposta.faixa == "BAIXA"
        assert resposta.inconclusiva is False
        assert resposta.anos_calculados == 5.9
        assert [(a.tipo, a.requisito) for a in resposta.alertas] == [("IDIOMA_NAO_COMPROVADO", "ingles")]
        assert resposta.requisitos_faltantes[0].nome == "kafka"
        assert resposta.avaliacoes[0].importancia == "OBRIGATORIO"
        assert resposta.avaliacoes[0].profundidade_exigida == "SOLIDO"
        assert resposta.avaliacoes[1].trecho_de_apoio == "Java, Python"
        assert resposta.avaliacoes[2].via_grupo is True

    def test_analise_inconclusiva_nao_tem_nota_nem_faixa(self):
        resultado = ResultadoAtsScore(nota=None, requisitos_faltantes=(), inconclusiva=True)

        resposta = AnalisarAtsResponse.from_dto(_dto(resultado))

        assert resposta.nota is None
        assert resposta.faixa is None
        assert resposta.inconclusiva is True
        assert resposta.avaliacoes == []

    def test_resultado_simples_continua_valido(self):
        resposta = AnalisarAtsResponse.from_dto(_dto(ResultadoAtsScore(nota=100, requisitos_faltantes=())))

        assert resposta.nota == 100
        assert resposta.alertas == []
        assert resposta.anos_calculados is None
