"""Adapter Jev para avaliar descrições de vagas por rubricas estruturadas."""
from __future__ import annotations

from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev, PerguntaNoul, PerguntaScore
from jobsync.vaga.domain.avaliacao_descricao_vaga import (
    AvaliacaoDescricaoVaga,
    InformacaoDoAnuncio,
    InformacoesDoAnuncio,
)
from jobsync.vaga.domain.avaliador_descricao_vaga_port import AvaliadorDescricaoVagaPort

_PERGUNTAS = {
    "completude": PerguntaScore(
        instrucoes=(
            "Avalie a completude da descrição como anúncio de vaga, considerando cargo, "
            "responsabilidades, requisitos e informações essenciais."
        ),
        criterios=(
            "Muito insuficiente: não identifica o cargo nem descreve o trabalho.",
            "Insuficiente: omite a maioria das informações essenciais da vaga.",
            "Parcial: informa o cargo, mas deixa lacunas importantes em responsabilidades ou requisitos.",
            "Adequada: apresenta cargo, principais responsabilidades e requisitos necessários.",
            "Muito completa: apresenta cargo, responsabilidades, requisitos e contexto suficiente para candidatura.",
        ),
    ),
    "clareza": PerguntaScore(
        instrucoes=(
            "Avalie a clareza da descrição, considerando organização, linguagem objetiva, "
            "ambiguidades e contradições."
        ),
        criterios=(
            "Muito confusa: texto difícil de compreender, desorganizado ou contraditório.",
            "Confusa: várias ambiguidades dificultam entender o trabalho ou os requisitos.",
            "Parcialmente clara: sentido geral compreensível, mas com ambiguidades relevantes.",
            "Clara: informações organizadas e compreensíveis, com poucas ambiguidades.",
            "Muito clara: texto direto, bem organizado e sem ambiguidades relevantes.",
        ),
    ),
    "relevancia": PerguntaScore(
        instrucoes=(
            "Avalie se o conteúdo descreve uma vaga real e se as responsabilidades e requisitos "
            "são pertinentes ao cargo anunciado."
        ),
        criterios=(
            "Irrelevante: não descreve uma vaga ou não apresenta conteúdo relacionado ao cargo.",
            "Pouco relevante: a maior parte do conteúdo não corresponde ao cargo anunciado.",
            "Parcialmente relevante: mistura informações pertinentes e requisitos pouco relacionados.",
            "Relevante: responsabilidades e requisitos são majoritariamente pertinentes ao cargo.",
            "Muito relevante: todo o conteúdo é claramente pertinente ao trabalho e ao cargo anunciado.",
        ),
    ),
    "inclusao": PerguntaScore(
        instrucoes=(
            "Avalie se a linguagem é respeitosa e inclusiva e se evita exigências potencialmente "
            "discriminatórias ou excludentes sem relação necessária com o trabalho."
        ),
        criterios=(
            "Muito excludente: contém linguagem ou exigências claramente discriminatórias.",
            "Excludente: contém sinais fortes de preferência ou exclusão sem justificativa profissional.",
            "Mista: linguagem geralmente neutra, com alguns trechos potencialmente excludentes.",
            "Inclusiva: linguagem respeitosa e sem sinais relevantes de exclusão.",
            "Muito inclusiva: linguagem neutra, acessível e focada em requisitos relacionados ao trabalho.",
        ),
    ),
}


_PERGUNTAS["exigencias_proporcionais"] = PerguntaScore(
    instrucoes=(
        "Avalie se as exigências do anúncio são proporcionais ao cargo e ao nível, sem combinar papéis "
        "que uma pessoa dificilmente reúne nem pedir experiência irreal."
    ),
    criterios=(
        "Desproporcionais: exige experiência ou uma combinação de funções irreal para o cargo.",
        "Muito exigentes: várias exigências acima do que o cargo e o nível pedem.",
        "Exigentes: algumas exigências acima do esperado, mas plausíveis.",
        "Razoáveis: exigências compatíveis com o cargo e o nível, com pouco excesso.",
        "Proporcionais: exigências claramente compatíveis com o cargo e o nível anunciados.",
    ),
)
_PERGUNTAS["descricao_especifica"] = PerguntaScore(
    instrucoes=(
        "Avalie se a descrição é específica deste cargo ou se parece um texto de modelo, com "
        "responsabilidades e requisitos genéricos."
    ),
    criterios=(
        "Genérica: texto de modelo, sem informação específica do cargo ou do trabalho.",
        "Quase genérica: quase tudo poderia valer para qualquer vaga.",
        "Mista: parte específica do cargo, parte genérica.",
        "Específica: responsabilidades e requisitos próprios do cargo, com poucos trechos genéricos.",
        "Muito específica: descreve o trabalho, a stack e o contexto de forma concreta.",
    ),
)

_INFORMACOES = {
    "informa_senioridade": PerguntaNoul(
        instrucoes="O anúncio informa a senioridade da vaga (júnior, pleno, sênior ou anos de experiência)?",
        criterio_verdadeiro="O texto cita a senioridade ou o nível esperado do cargo.",
        criterio_falso="O texto não cita senioridade nem nível.",
    ),
    "informa_modalidade": PerguntaNoul(
        instrucoes="O anúncio informa a modalidade de trabalho (remoto, híbrido ou presencial)?",
        criterio_verdadeiro="O texto cita remoto, híbrido ou presencial.",
        criterio_falso="O texto não cita a modalidade de trabalho.",
    ),
    "informa_tipo_de_contrato": PerguntaNoul(
        instrucoes="O anúncio informa o tipo de contrato (CLT, PJ, temporário ou estágio)?",
        criterio_verdadeiro="O texto cita o tipo de contratação.",
        criterio_falso="O texto não cita o tipo de contratação.",
    ),
}
_LIMIAR_INFORMADA = 0.5


def _informacao(certeza: float) -> InformacaoDoAnuncio:
    return InformacaoDoAnuncio(informada=certeza >= _LIMIAR_INFORMADA, certeza=certeza)


class AvaliadorDescricaoVagaJevClient(AvaliadorDescricaoVagaPort):
    """Traduz respostas tipadas do Jev para o modelo de domínio de vaga."""

    def __init__(self, cliente_jev: ClienteJev | None = None) -> None:
        self._cliente_jev = cliente_jev or ClienteJev()

    def avaliar(self, descricao_vaga: str) -> AvaliacaoDescricaoVaga:
        respostas = self._cliente_jev.avaliar(
            estado=descricao_vaga,
            scores=_PERGUNTAS,
            nouls=_INFORMACOES,
        )
        scores = respostas.scores
        return AvaliacaoDescricaoVaga(
            completude=scores["completude"].normalizar(),
            clareza=scores["clareza"].normalizar(),
            relevancia=scores["relevancia"].normalizar(),
            inclusao=scores["inclusao"].normalizar(),
            exigencias_proporcionais=scores["exigencias_proporcionais"].normalizar(),
            descricao_especifica=scores["descricao_especifica"].normalizar(),
            informacoes=InformacoesDoAnuncio(
                senioridade=_informacao(respostas.nouls["informa_senioridade"]),
                modalidade=_informacao(respostas.nouls["informa_modalidade"]),
                tipo_de_contrato=_informacao(respostas.nouls["informa_tipo_de_contrato"]),
            ),
        )
