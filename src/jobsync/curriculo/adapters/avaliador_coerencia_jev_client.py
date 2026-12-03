"""Adapter Jev para avaliar a coerência de uma seção do currículo adaptado (JOB-0052)."""
from __future__ import annotations

from collections.abc import Mapping

from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_com_termos
from jobsync.curriculo.domain.avaliacao_coerencia import (
    AvaliacaoSecao,
    DimensaoCoerencia,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
)
from jobsync.curriculo.domain.avaliador_coerencia_port import AvaliadorCoerenciaPort
from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev, PerguntaScore

RUBRICAS_DE_COERENCIA: Mapping[str, PerguntaScore] = {
    "fidelidade_perfil": PerguntaScore(
        instrucoes=(
            "A base do perfil é o único fato aceito. Avalie se o que a seção afirma está sustentado por ela. "
            "Reformular, resumir, reordenar, destacar ou traduzir o que consta na base não é invenção. "
            "Cargo, empresa, tecnologia, número, resultado ou responsabilidade que não consta na base é "
            "afirmação nova. Não verifique fatos externamente."
        ),
        criterios=(
            "Infiel: afirma fatos relevantes que não constam na base ou a contradizem.",
            "Pouco fiel: várias afirmações novas ou exageradas em relação à base.",
            "Parcialmente fiel: a maior parte consta na base, mas há afirmações novas que ela não sustenta.",
            "Fiel: tudo o que importa consta na base, com reformulação legítima.",
            "Muito fiel: toda afirmação é sustentada pela base; só mudou a forma de dizer.",
        ),
    ),
    "plausibilidade_conquistas": PerguntaScore(
        instrucoes=(
            "Avalie se as conquistas e os resultados da experiência são críveis para o cargo, o período e o "
            "contexto descritos no próprio texto. Não verifique fatos externamente."
        ),
        criterios=(
            "Implausível: resultados desproporcionais ou incompatíveis com o cargo e o período.",
            "Pouco plausível: números ou resultados grandes demais para o contexto, sem sustentação.",
            "Parcialmente plausível: alguns resultados soam exagerados ou sem contexto que os explique.",
            "Plausível: resultados proporcionais ao cargo, ao período e ao contexto descritos.",
            "Muito plausível: resultados específicos, proporcionais e coerentes com as responsabilidades.",
        ),
    ),
    "aderencia_vaga": PerguntaScore(
        instrucoes=(
            "Avalie o quanto o texto da seção destaca o que a vaga fornecida como contexto pede."
        ),
        criterios=(
            "Sem aderência: não há relação identificável com a vaga.",
            "Baixa aderência: poucos pontos do texto se relacionam à vaga.",
            "Aderência parcial: há elementos relevantes, mas também lacunas importantes.",
            "Boa aderência: o texto destaca a maior parte do que a vaga pede.",
            "Alta aderência: o texto demonstra diretamente os requisitos centrais da vaga.",
        ),
    ),
    "coerencia_interna": PerguntaScore(
        instrucoes=(
            "Avalie se o currículo inteiro é coerente consigo mesmo: anos de experiência, senioridade, "
            "datas, cargos e tecnologias não se contradizem entre as seções. Não verifique fatos externamente."
        ),
        criterios=(
            "Incoerente: há contradições claras entre seções, como anos de experiência que não batem com as datas.",
            "Pouco coerente: várias afirmações entre seções não combinam entre si.",
            "Parcialmente coerente: há pequenas divergências entre seções.",
            "Coerente: as seções combinam entre si, com no máximo imprecisões leves.",
            "Muito coerente: datas, cargos, senioridade e tecnologias combinam em todas as seções.",
        ),
    ),
    "consistencia_idioma": PerguntaScore(
        instrucoes=(
            "Avalie se o idioma e o tom do currículo inteiro são uniformes: um só idioma, mesmo registro "
            "e mesma pessoa verbal em todas as seções."
        ),
        criterios=(
            "Inconsistente: mistura idiomas ou registros de forma que atrapalha a leitura.",
            "Pouco consistente: várias seções mudam de idioma, tom ou pessoa verbal.",
            "Parcialmente consistente: há trechos em outro idioma ou tom, mas o conjunto se lê bem.",
            "Consistente: idioma e tom uniformes, com poucas exceções, como termos técnicos.",
            "Muito consistente: um só idioma, registro e pessoa verbal em todo o texto.",
        ),
    ),
}


class AvaliadorCoerenciaJevClient(AvaliadorCoerenciaPort):
    """Traduz respostas tipadas do Jev para o modelo de domínio da avaliação de coerência."""

    def __init__(self, cliente_jev: ClienteJev | None = None) -> None:
        self._cliente_jev = cliente_jev or ClienteJev()

    def avaliar(
        self,
        secao: SecaoParaAvaliacao,
        base: str,
        descricao_vaga: str,
        termos_pessoais: tuple[str, ...] = (),
    ) -> AvaliacaoSecao:
        pede_fidelidade = DimensaoCoerencia.FIDELIDADE_PERFIL in secao.dimensoes
        sem_correspondencia = pede_fidelidade and not base.strip()
        if sem_correspondencia and secao.tipo is not TipoSecaoAvaliada.EXPERIENCIA:
            raise ValueError("A base do perfil é obrigatória para avaliar a fidelidade desta seção.")

        dimensoes = [
            dimensao
            for dimensao in secao.dimensoes
            if not (sem_correspondencia and dimensao is DimensaoCoerencia.FIDELIDADE_PERFIL)
        ]
        estado = {
            "secao": {
                "tipo": secao.tipo.value,
                "texto": anonimizar_com_termos(secao.texto, termos_pessoais),
            },
            "descricao_vaga": descricao_vaga,
        }
        if pede_fidelidade and not sem_correspondencia:
            estado["base_do_perfil"] = anonimizar_com_termos(base, termos_pessoais)

        respostas = self._cliente_jev.avaliar_scores(
            estado=estado,
            perguntas={dimensao.value: RUBRICAS_DE_COERENCIA[dimensao.value] for dimensao in dimensoes},
        )
        return AvaliacaoSecao(
            tipo=secao.tipo,
            rotulo=secao.rotulo,
            dimensoes={dimensao: respostas[dimensao.value].normalizar() for dimensao in dimensoes},
            sem_correspondencia_no_perfil=sem_correspondencia,
        )
