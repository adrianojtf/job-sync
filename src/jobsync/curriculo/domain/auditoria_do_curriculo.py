"""Domain Service: auditoria do currículo adaptado (JOB-0053).

Aponta, sem IA e de forma determinística, o que o usuário precisa conferir antes do PDF: requisito
obrigatório sem evidência, nível de idioma, versão não citada, métrica repetida entre cargos,
responsabilidades clonadas, skill sem evidência, voz ou tempo misturados, conquista fraca, projeto
pessoal sem relação com a vaga e períodos sobrepostos. A auditoria nunca altera o rascunho.

Os limites abaixo são estimativas iniciais, a calibrar com currículos reais no padrão de
`tests/avaliacao_analises` (questões abertas 2 e 3 do PRD).
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from itertools import combinations

from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.ats_score.domain.casamento_lexico import CasadorLexico
from jobsync.curriculo.domain.avaliacao_coerencia import casar_experiencia
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.pendencia_do_curriculo import (
    CodigoDePendencia,
    PendenciaDoCurriculo,
    SeveridadeDaPendencia,
)
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.curriculo.domain.voz_verbal import Pessoa, Tempo, Voz, classificar
from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias, TipoDeCobertura
from jobsync.shared_kernel.domain.conquistas_parecidas import sao_parecidas
from jobsync.shared_kernel.domain.menciona_termo import contem_palavra, normalizar_para_comparacao
from jobsync.shared_kernel.domain.periodo import Periodo, PeriodoInvalido
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    RequisitoTecnico,
)

LIMITE_DE_RESPONSABILIDADES_CLONADAS = 0.5
"""Fração das responsabilidades do cargo menor que reaparece, quase igual, em outro cargo da empresa."""
TOLERANCIA_DE_SOBREPOSICAO_EM_MESES = 1
"""Um mês em comum é a passagem de um emprego para o outro; mais que isso é sobreposição."""

_CATEGORIAS_AUDITADAS = (
    CategoriaRequisitoTecnico.TECNOLOGIA,
    CategoriaRequisitoTecnico.FERRAMENTA,
    CategoriaRequisitoTecnico.BANCO_DE_DADOS,
    CategoriaRequisitoTecnico.METODOLOGIA,
    CategoriaRequisitoTecnico.IDIOMA,
)
_METRICA = re.compile(
    r"R\$\s?\d[\d.,]*|\d[\d.,]*\s?(?:%|x\b|mil\b|k\b|milh\w+|million|billion)|\d{1,3}(?:[.,]\d{3})+",
    re.IGNORECASE,
)
_RESULTADO = re.compile(
    r"redu|aument|melhor|econom|elev|ampli|cresc|acelera|elimin|diminu|"
    r"increas|decreas|improv|sav|cut|boost|accelerat|eliminat|expand|scal",
)
_FORTES = (TipoDeCobertura.EXATA, TipoDeCobertura.SINONIMO)

_MOTIVOS = {
    "IDIOMA_ABAIXO_DO_NIVEL": (
        CodigoDePendencia.IDIOMA_ABAIXO_DO_NIVEL,
        SeveridadeDaPendencia.CRITICA,
        "O nível de {nome} no seu perfil está abaixo do que a vaga exige.",
        "Confirme o nível real. O sistema não altera nem arredonda o nível que você informou.",
    ),
    "IDIOMA_SEM_NIVEL_CEFR": (
        CodigoDePendencia.IDIOMA_SEM_NIVEL_CEFR,
        SeveridadeDaPendencia.ATENCAO,
        "A vaga exige um nível CEFR de {nome} e o seu perfil não informa um.",
        "Informe o nível CEFR no perfil, se souber. O sistema não converte o nível textual em CEFR.",
    ),
    "VERSAO_NAO_CITADA": (
        CodigoDePendencia.VERSAO_NAO_CONFIRMADA,
        SeveridadeDaPendencia.ATENCAO,
        "A vaga pede a versão de {nome} e o seu perfil não a cita.",
        "Cite a versão só se você a usou. O sistema não a inclui sozinho.",
    ),
}


class AuditoriaDoCurriculo:
    def __init__(self, casador: CasadorLexico | None = None, catalogo: CatalogoDeEquivalencias | None = None) -> None:
        self._catalogo = catalogo or CatalogoDeEquivalencias()
        self._casador = casador or CasadorLexico(self._catalogo)

    def auditar(
        self,
        rascunho: RascunhoCurriculoAdaptado,
        perfil: PerfilDeOrigem,
        analise: AnaliseVaga,
        hoje: date,
    ) -> tuple[PendenciaDoCurriculo, ...]:
        """As pendências do rascunho, as críticas primeiro; a ordem de cada grupo segue a das regras."""
        experiencias = rascunho.experiencias or ()
        pendencias = [
            *self._da_vaga(perfil, analise),
            *self._metricas_repetidas(experiencias),
            *self._responsabilidades_clonadas(experiencias),
            *self._skills_sem_evidencia(experiencias, perfil),
            *self._voz_ou_tempo(experiencias),
            *self._metricas_fracas(experiencias),
            *self._projetos_pessoais(experiencias, perfil, analise),
            *self._periodos_sobrepostos(experiencias, perfil, hoje),
        ]
        return tuple(sorted(pendencias, key=lambda p: p.severidade != SeveridadeDaPendencia.CRITICA))

    def tecnologias_com_versao_nao_citada(self, perfil: PerfilDeOrigem, analise: AnaliseVaga) -> tuple[str, ...]:
        """As tecnologias cuja versão a vaga pede e o perfil não cita: o que o sistema pergunta ao usuário."""
        return tuple(
            avaliacao.requisito.nome
            for avaliacao in self._avaliacoes_da_vaga(perfil, analise)
            if avaliacao.motivo == "VERSAO_NAO_CITADA"
        )

    def _avaliacoes_da_vaga(self, perfil: PerfilDeOrigem, analise: AnaliseVaga) -> list[AvaliacaoRequisito]:
        requisitos = [
            r for r in analise.requisitos if r.categoria in _CATEGORIAS_AUDITADAS and not r.descritivo
        ]
        if not requisitos:
            return []
        texto = "\n".join([perfil.texto_base, *(idioma.como_texto for idioma in perfil.idiomas)])
        return list(self._casador.avaliar(requisitos, texto))

    def _da_vaga(self, perfil: PerfilDeOrigem, analise: AnaliseVaga) -> list[PendenciaDoCurriculo]:
        pendencias: list[PendenciaDoCurriculo] = []
        ausentes_por_grupo: dict[str, list[str]] = {}
        for avaliacao in self._avaliacoes_da_vaga(perfil, analise):
            requisito = avaliacao.requisito
            if avaliacao.motivo in _MOTIVOS:
                pendencias.append(self._pendencia_de_motivo(avaliacao))
            elif requisito.importancia == ImportanciaRequisito.OBRIGATORIO and self._sem_evidencia(avaliacao):
                if requisito.grupo:
                    ausentes_por_grupo.setdefault(requisito.grupo, []).append(requisito.nome)
                else:
                    pendencias.append(self._pendencia_sem_evidencia([requisito.nome]))
        pendencias.extend(self._pendencia_sem_evidencia(nomes) for nomes in ausentes_por_grupo.values())
        return pendencias

    @staticmethod
    def _sem_evidencia(avaliacao: AvaliacaoRequisito) -> bool:
        if avaliacao.situacao == SituacaoRequisito.AUSENTE:
            return True
        return (
            avaliacao.situacao == SituacaoRequisito.INCERTO
            and avaliacao.requisito.categoria == CategoriaRequisitoTecnico.IDIOMA
        )

    @staticmethod
    def _pendencia_de_motivo(avaliacao: AvaliacaoRequisito) -> PendenciaDoCurriculo:
        codigo, severidade, mensagem, acao = _MOTIVOS[avaliacao.motivo or ""]
        return PendenciaDoCurriculo(codigo, severidade, "Vaga", mensagem.format(nome=avaliacao.requisito.nome), acao)

    @staticmethod
    def _pendencia_sem_evidencia(nomes: Sequence[str]) -> PendenciaDoCurriculo:
        lista = " ou ".join(nomes)
        return PendenciaDoCurriculo(
            CodigoDePendencia.OBRIGATORIO_SEM_EVIDENCIA,
            SeveridadeDaPendencia.CRITICA,
            "Vaga",
            f"A vaga exige {lista} e o seu perfil não traz evidência.",
            "Se você tem essa experiência, inclua-a no perfil. Se não tem, o currículo segue sem ela.",
        )

    def _metricas_repetidas(self, experiencias: Sequence[ExperienciaAdaptada]) -> list[PendenciaDoCurriculo]:
        pendencias = []
        for (_, a), (_, b) in combinations(enumerate(experiencias), 2):
            if self._compartilham_metrica(a, b):
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.METRICA_REPETIDA,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"A mesma métrica aparece em {_rotulo(a)} e em {_rotulo(b)}.",
                        "Mantenha a métrica no cargo em que ela aconteceu e reescreva a outra, ou confirme que ela se repete.",
                    )
                )
        return pendencias

    @staticmethod
    def _compartilham_metrica(a: ExperienciaAdaptada, b: ExperienciaAdaptada) -> bool:
        metricas_a = {m for conquista in a.conquistas for m in _metricas_do_texto(conquista)}
        metricas_b = {m for conquista in b.conquistas for m in _metricas_do_texto(conquista)}
        if metricas_a & metricas_b:
            return True
        return any(sao_parecidas(x, y) for x in a.conquistas for y in b.conquistas)

    def _responsabilidades_clonadas(self, experiencias: Sequence[ExperienciaAdaptada]) -> list[PendenciaDoCurriculo]:
        pendencias = []
        for a, b in combinations(experiencias, 2):
            if normalizar_para_comparacao(a.empresa) != normalizar_para_comparacao(b.empresa):
                continue
            menor, maior = sorted((a, b), key=lambda e: len(e.responsabilidades))
            if not menor.responsabilidades:
                continue
            repetidas = sum(
                1 for item in menor.responsabilidades if any(sao_parecidas(item, outro) for outro in maior.responsabilidades)
            )
            if repetidas / len(menor.responsabilidades) >= LIMITE_DE_RESPONSABILIDADES_CLONADAS:
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.RESPONSABILIDADES_CLONADAS,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"Os cargos {_rotulo(a)} e {_rotulo(b)} têm responsabilidades quase idênticas.",
                        "Diferencie o escopo de cada cargo, ou junte os dois em um só.",
                    )
                )
        return pendencias

    def _skills_sem_evidencia(
        self, experiencias: Sequence[ExperienciaAdaptada], perfil: PerfilDeOrigem
    ) -> list[PendenciaDoCurriculo]:
        pendencias = []
        for experiencia in experiencias:
            origem = _origem_da_experiencia(experiencia, perfil)
            if origem is None:
                continue
            informadas = {normalizar_para_comparacao(skill) for skill in origem.skills_informadas}
            texto = normalizar_para_comparacao(_texto_da_experiencia(experiencia))
            sem_evidencia = [
                skill
                for skill in experiencia.skills
                if normalizar_para_comparacao(skill) not in informadas and not self._citada(skill, texto)
            ]
            if sem_evidencia:
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.SKILL_SEM_EVIDENCIA,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"Em {_rotulo(experiencia)}: {', '.join(sem_evidencia)} não foi informada por você nem aparece no texto do cargo.",
                        "Mantenha a skill só se você a usou nesse cargo.",
                    )
                )
        return pendencias

    def _citada(self, skill: str, texto_normalizado: str) -> bool:
        termos = {normalizar_para_comparacao(skill)}
        termos.update(termo for termo, tipo in self._catalogo.termos_que_satisfazem(skill) if tipo in _FORTES)
        return any(contem_palavra(texto_normalizado, termo) for termo in termos)

    @staticmethod
    def _voz_ou_tempo(experiencias: Sequence[ExperienciaAdaptada]) -> list[PendenciaDoCurriculo]:
        pendencias = []
        for experiencia in experiencias:
            alvo = _tempo_alvo(experiencia)
            classificadas = [
                c for frase in (*experiencia.responsabilidades, *experiencia.conquistas) if (c := classificar(frase))
            ]
            fora_da_voz = [c for c in classificadas if c.voz != Voz.ATIVA]
            ativas = [c for c in classificadas if c.voz == Voz.ATIVA]
            fora_do_tempo = [c for c in ativas if alvo is not None and c.tempo != alvo]
            pessoas = {c.pessoa for c in ativas if c.pessoa != Pessoa.INDEFINIDA}
            if fora_da_voz or fora_do_tempo or len(pessoas) > 1:
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.VOZ_OU_TEMPO_MISTURADOS,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"Em {_rotulo(experiencia)} há frases em voz, tempo ou pessoa diferentes das demais.",
                        "Escreva todas com verbo de ação, sem sujeito, no presente para o cargo atual e no passado para o encerrado.",
                    )
                )
        return pendencias

    @staticmethod
    def _metricas_fracas(experiencias: Sequence[ExperienciaAdaptada]) -> list[PendenciaDoCurriculo]:
        pendencias = []
        for experiencia in experiencias:
            fracas = [c for c in experiencia.conquistas if _conquista_fraca(c)]
            if fracas:
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.METRICA_FRACA,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"Em {_rotulo(experiencia)}, {len(fracas)} conquista(s) sem número ou resultado.",
                        "Acrescente o resultado só se você o conhece. O sistema não inventa métricas.",
                    )
                )
        return pendencias

    def projeto_pessoal_sem_relacao(
        self, experiencia: ExperienciaAdaptada, perfil: PerfilDeOrigem, analise: AnaliseVaga
    ) -> bool:
        """O projeto pessoal que não cita nenhum requisito da vaga: o que o orçamento comprime (RF24)."""
        origem = _origem_da_experiencia(experiencia, perfil)
        if origem is None or not origem.projeto_pessoal:
            return False
        relevantes = [r for r in analise.requisitos if r.importancia != ImportanciaRequisito.CONTEXTO]
        texto = normalizar_para_comparacao(" ".join([_texto_da_experiencia(experiencia), *experiencia.skills]))
        return not any(self._cita_requisito(requisito, texto) for requisito in relevantes)

    def _projetos_pessoais(
        self, experiencias: Sequence[ExperienciaAdaptada], perfil: PerfilDeOrigem, analise: AnaliseVaga
    ) -> list[PendenciaDoCurriculo]:
        return [
            PendenciaDoCurriculo(
                CodigoDePendencia.PROJETO_PESSOAL_EM_DESTAQUE,
                SeveridadeDaPendencia.ATENCAO,
                "Experiências",
                f"O projeto pessoal {_rotulo(experiencia)} não tem relação com a vaga.",
                "Considere removê-lo ou deixá-lo ao fim do currículo.",
            )
            for experiencia in experiencias
            if self.projeto_pessoal_sem_relacao(experiencia, perfil, analise)
        ]

    def _cita_requisito(self, requisito: RequisitoTecnico, texto_normalizado: str) -> bool:
        termos = [termo for termo, tipo in self._catalogo.termos_que_satisfazem(requisito.nome) if tipo in _FORTES]
        return any(contem_palavra(texto_normalizado, termo) for termo in termos)

    @staticmethod
    def _periodos_sobrepostos(
        experiencias: Sequence[ExperienciaAdaptada], perfil: PerfilDeOrigem, hoje: date
    ) -> list[PendenciaDoCurriculo]:
        empregos = []
        for experiencia in experiencias:
            origem = _origem_da_experiencia(experiencia, perfil)
            if origem is not None and origem.projeto_pessoal:
                continue
            intervalo = _intervalo_em_meses(experiencia.periodo, hoje)
            if intervalo is not None:
                empregos.append((experiencia, intervalo))
        pendencias = []
        for (a, (inicio_a, fim_a)), (b, (inicio_b, fim_b)) in combinations(empregos, 2):
            if min(fim_a, fim_b) - max(inicio_a, inicio_b) > TOLERANCIA_DE_SOBREPOSICAO_EM_MESES:
                pendencias.append(
                    PendenciaDoCurriculo(
                        CodigoDePendencia.PERIODOS_SOBREPOSTOS,
                        SeveridadeDaPendencia.ATENCAO,
                        "Experiências",
                        f"Os períodos de {_rotulo(a)} e de {_rotulo(b)} se sobrepõem.",
                        "Confira as datas. O sistema não as altera.",
                    )
                )
        return pendencias


def _rotulo(experiencia: ExperienciaAdaptada) -> str:
    return f"{experiencia.cargo} ({experiencia.empresa})"


def _metricas_do_texto(texto: str) -> set[str]:
    return {re.sub(r"\s", "", achado).casefold() for achado in _METRICA.findall(texto)}


def _conquista_fraca(conquista: str) -> bool:
    return not re.search(r"\d", conquista) and not _RESULTADO.search(normalizar_para_comparacao(conquista))


def _texto_da_experiencia(experiencia: ExperienciaAdaptada) -> str:
    return " ".join([experiencia.contexto, *experiencia.responsabilidades, *experiencia.conquistas])


def _origem_da_experiencia(
    experiencia: ExperienciaAdaptada, perfil: PerfilDeOrigem
) -> ExperienciaParaAvaliacao | None:
    return casar_experiencia(experiencia.empresa, experiencia.periodo, experiencia.cargo, perfil.experiencias)


def _tempo_alvo(experiencia: ExperienciaAdaptada) -> Tempo | None:
    try:
        periodo = Periodo.ler(experiencia.periodo)
    except PeriodoInvalido:
        return None
    return Tempo.PRESENTE if periodo.atual else Tempo.PASSADO


def _intervalo_em_meses(texto: str, hoje: date) -> tuple[int, int] | None:
    """O período como meses corridos, com o fim exclusivo; `None` se o texto não for um período válido."""
    try:
        periodo = Periodo.ler(texto)
    except PeriodoInvalido:
        return None
    ano_i, mes_i = periodo.inicio
    inicio = ano_i * 12 + (mes_i or 1) - 1
    if periodo.fim is None:
        return inicio, hoje.year * 12 + hoje.month
    ano_f, mes_f = periodo.fim
    return inicio, ano_f * 12 + (mes_f or 12)
