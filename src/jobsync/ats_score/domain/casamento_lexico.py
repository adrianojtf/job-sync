"""Domain Service: casamento determinístico entre requisitos da vaga e o texto do currículo.

Palavra inteira (sem acento nem caixa), catálogo de equivalências, versão, grupos de alternativas e
nível de ensino. Não decide evidência de uso: um termo achado vale `APENAS_CITADO`; a evidência
por significado fica para a etapa seguinte.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace

from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias, TipoDeCobertura
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.shared_kernel.domain.menciona_termo import contem_palavra, normalizar_para_comparacao
from jobsync.vaga.domain.analise_vaga import CategoriaRequisitoTecnico, RequisitoTecnico, VersaoExigida

_TAMANHO_DO_TRECHO = 200
_ORDEM = (
    SituacaoRequisito.COBERTO_COM_EVIDENCIA,
    SituacaoRequisito.APENAS_CITADO,
    SituacaoRequisito.ADJACENTE,
    SituacaoRequisito.PARCIAL,
    SituacaoRequisito.INCERTO,
    SituacaoRequisito.AUSENTE,
)
_FORTES = (TipoDeCobertura.EXATA, TipoDeCobertura.SINONIMO)
_NAO_COMPARAVEIS_LEXICALMENTE = (CategoriaRequisitoTecnico.IDIOMA, CategoriaRequisitoTecnico.SOFT_SKILL)

_IDIOMAS = {
    "ingles": ("ingles", "english"),
    "espanhol": ("espanhol", "spanish", "castellano"),
    "portugues": ("portugues", "portuguese"),
    "frances": ("frances", "french"),
    "alemao": ("alemao", "german"),
}

_TECNICO, _TECNOLOGO, _BACHAREL, _POS, _MESTRE, _DOUTOR = 1, 2, 3, 4, 5, 6
_NIVEIS_DE_ENSINO = (
    (_DOUTOR, ("phd", "doutorado", "doctorate")),
    (_MESTRE, ("master of", "master's", "master degree", "mestrado", "msc")),
    (_POS, ("pos-graduacao", "especializacao", "mba", "postgraduate", "post-graduate")),
    (
        _BACHAREL,
        ("bachelor", "bacharelado", "bacharel", "graduacao", "undergraduate", "licenciatura", "bsc"),
    ),
    (_TECNOLOGO, ("associate degree", "tecnologo", "tecnologa", "associate")),
    (_TECNICO, ("technical degree", "curso tecnico", "ensino tecnico", "technician")),
)
_NIVEL_SUPERIOR_GENERICO = _TECNOLOGO


_NIVEL_CEFR = re.compile(r"(?<![A-Za-z0-9])([ABC][12])(?![A-Za-z0-9])", re.IGNORECASE)
_SEPARADORES_DE_IDIOMA = re.compile(r"[;|•\n]")
_TODAS_AS_VARIANTES = tuple(variante for nomes in _IDIOMAS.values() for variante in nomes)


def _rank(situacao: SituacaoRequisito) -> int:
    return _ORDEM.index(situacao)


def _versao_como_tupla(valor: str) -> tuple[int, ...]:
    return tuple(int(parte) for parte in re.findall(r"\d+", valor))


class CasadorLexico:
    def __init__(self, catalogo: CatalogoDeEquivalencias | None = None) -> None:
        self._catalogo = catalogo or CatalogoDeEquivalencias()

    def avaliar(
        self, requisitos: Sequence[RequisitoTecnico], texto_do_curriculo: str
    ) -> tuple[AvaliacaoRequisito, ...]:
        linhas = texto_do_curriculo.splitlines()
        normalizadas = [normalizar_para_comparacao(linha) for linha in linhas]
        avaliacoes = [self._avaliar_um(requisito, linhas, normalizadas) for requisito in requisitos]
        return tuple(self._resolver_grupos(avaliacoes, linhas, normalizadas))

    def _avaliar_um(
        self, requisito: RequisitoTecnico, linhas: list[str], normalizadas: list[str]
    ) -> AvaliacaoRequisito:
        if requisito.categoria == CategoriaRequisitoTecnico.FORMACAO:
            return self._avaliar_formacao(requisito, linhas, normalizadas)
        if requisito.categoria == CategoriaRequisitoTecnico.IDIOMA:
            return self._avaliar_idioma(requisito, linhas, normalizadas)

        nome = self._nome_base(requisito)
        achado = self._melhor_achado(self._catalogo.termos_que_satisfazem(nome), linhas, normalizadas)
        if achado is None:
            return AvaliacaoRequisito(requisito, self._situacao_sem_achado(requisito))
        termo, tipo, trecho = achado
        if tipo == TipoDeCobertura.ADJACENTE:
            return AvaliacaoRequisito(requisito, SituacaoRequisito.ADJACENTE, trecho)
        if requisito.versao is not None:
            situacao = self._situacao_da_versao(requisito.versao, termo, tipo, normalizadas)
            motivo = "VERSAO_NAO_CITADA" if situacao == SituacaoRequisito.PARCIAL and tipo in _FORTES else None
            return AvaliacaoRequisito(requisito, situacao, trecho, motivo=motivo)
        return AvaliacaoRequisito(requisito, SituacaoRequisito.APENAS_CITADO, trecho)

    @staticmethod
    def _situacao_sem_achado(requisito: RequisitoTecnico) -> SituacaoRequisito:
        if requisito.descritivo or requisito.categoria in _NAO_COMPARAVEIS_LEXICALMENTE:
            return SituacaoRequisito.INCERTO
        return SituacaoRequisito.AUSENTE

    @staticmethod
    def _nome_base(requisito: RequisitoTecnico) -> str:
        nome = normalizar_para_comparacao(requisito.nome)
        if requisito.versao is None:
            return nome
        sufixo = re.escape(normalizar_para_comparacao(requisito.versao.valor))
        return re.sub(rf"\s*v?{sufixo}\+?$", "", nome).strip() or nome

    @staticmethod
    def _melhor_achado(termos, linhas, normalizadas) -> tuple[str, TipoDeCobertura, str] | None:
        for termo, tipo in termos:
            for linha, normalizada in zip(linhas, normalizadas):
                if contem_palavra(normalizada, termo):
                    return termo, tipo, linha.strip()[:_TAMANHO_DO_TRECHO]
        return None

    @staticmethod
    def _situacao_da_versao(
        versao: VersaoExigida, termo: str, tipo: TipoDeCobertura, normalizadas: list[str]
    ) -> SituacaoRequisito:
        if tipo not in _FORTES:
            return SituacaoRequisito.PARCIAL
        exigida = _versao_como_tupla(versao.valor)
        padrao = re.compile(rf"(?<!\w){re.escape(termo)}\s*v?(\d+(?:\.\d+)*)")
        for linha in normalizadas:
            for achada in padrao.findall(linha):
                presente = _versao_como_tupla(achada)
                atende = presente >= exigida if versao.ou_superior else presente[: len(exigida)] == exigida
                if atende:
                    return SituacaoRequisito.APENAS_CITADO
        return SituacaoRequisito.PARCIAL

    def _avaliar_idioma(
        self, requisito: RequisitoTecnico, linhas: list[str], normalizadas: list[str]
    ) -> AvaliacaoRequisito:
        nome = normalizar_para_comparacao(requisito.nome)
        for nomes in _IDIOMAS.values():
            if any(contem_palavra(nome, variante) for variante in nomes):
                achado = self._melhor_achado([(v, TipoDeCobertura.EXATA) for v in nomes], linhas, normalizadas)
                if achado:
                    if requisito.nivel_minimo is not None:
                        return self._avaliar_nivel_do_idioma(requisito, nomes, linhas, achado[2])
                    return AvaliacaoRequisito(requisito, SituacaoRequisito.APENAS_CITADO, achado[2])
        return AvaliacaoRequisito(requisito, SituacaoRequisito.INCERTO)

    @staticmethod
    def _avaliar_nivel_do_idioma(
        requisito: RequisitoTecnico, variantes: tuple[str, ...], linhas: list[str], trecho: str
    ) -> AvaliacaoRequisito:
        """O nível vem do texto do currículo, ao lado do idioma; o sistema não converte "Avançado" em CEFR."""
        niveis = CasadorLexico._niveis_do_idioma(variantes, linhas)
        minimo = requisito.nivel_minimo
        if any(nivel >= minimo for nivel in niveis):
            return AvaliacaoRequisito(requisito, SituacaoRequisito.APENAS_CITADO, trecho)
        motivo = "IDIOMA_ABAIXO_DO_NIVEL" if niveis else "IDIOMA_SEM_NIVEL_CEFR"
        return AvaliacaoRequisito(requisito, SituacaoRequisito.INCERTO, trecho, motivo=motivo)

    @staticmethod
    def _niveis_do_idioma(variantes: tuple[str, ...], linhas: list[str]) -> list[NivelCefr]:
        outras = [v for v in _TODAS_AS_VARIANTES if v not in variantes]
        niveis: list[NivelCefr] = []
        for linha in linhas:
            for trecho in _SEPARADORES_DE_IDIOMA.split(normalizar_para_comparacao(linha)):
                inicio = min(
                    (m.start() for v in variantes if (m := re.search(rf"(?<!\w){re.escape(v)}(?!\w)", trecho))),
                    default=None,
                )
                if inicio is None:
                    continue
                recorte = trecho[inicio:]
                fim = min(
                    (m.start() for v in outras if (m := re.search(rf"(?<!\w){re.escape(v)}(?!\w)", recorte))),
                    default=len(recorte),
                )
                niveis.extend(NivelCefr.ler(achado) for achado in _NIVEL_CEFR.findall(recorte[:fim]))
        return niveis

    def _avaliar_formacao(
        self, requisito: RequisitoTecnico, linhas: list[str], normalizadas: list[str]
    ) -> AvaliacaoRequisito:
        exigido = self._nivel_exigido(normalizar_para_comparacao(requisito.nome))
        presente, trecho = self._nivel_presente(linhas, normalizadas)
        if presente >= _TECNOLOGO and presente >= exigido:
            return AvaliacaoRequisito(requisito, SituacaoRequisito.APENAS_CITADO, trecho)
        if presente >= _TECNOLOGO and presente == exigido - 1:
            return AvaliacaoRequisito(requisito, SituacaoRequisito.PARCIAL, trecho)
        return AvaliacaoRequisito(requisito, SituacaoRequisito.AUSENTE)

    @staticmethod
    def _nivel_exigido(nome: str) -> int:
        for nivel, termos in _NIVEIS_DE_ENSINO:
            if any(contem_palavra(nome, termo) for termo in termos):
                return max(nivel, _NIVEL_SUPERIOR_GENERICO)
        return _NIVEL_SUPERIOR_GENERICO

    @staticmethod
    def _nivel_presente(linhas: list[str], normalizadas: list[str]) -> tuple[int, str | None]:
        for nivel, termos in _NIVEIS_DE_ENSINO:
            for linha, normalizada in zip(linhas, normalizadas):
                if any(contem_palavra(normalizada, termo) for termo in termos):
                    return nivel, linha.strip()[:_TAMANHO_DO_TRECHO]
        return 0, None

    def _resolver_grupos(
        self, avaliacoes: list[AvaliacaoRequisito], linhas: list[str], normalizadas: list[str]
    ) -> list[AvaliacaoRequisito]:
        grupos: dict[str, list[int]] = {}
        for indice, avaliacao in enumerate(avaliacoes):
            if avaliacao.requisito.grupo:
                grupos.setdefault(avaliacao.requisito.grupo, []).append(indice)
        for indices in grupos.values():
            melhor = min((avaliacoes[i] for i in indices), key=lambda a: _rank(a.situacao))
            if melhor.situacao == SituacaoRequisito.AUSENTE:
                melhor = self._melhor_da_familia(avaliacoes, indices, linhas, normalizadas) or melhor
            if melhor.situacao == SituacaoRequisito.AUSENTE:
                continue
            for indice in indices:
                atual = avaliacoes[indice]
                if _rank(atual.situacao) > _rank(melhor.situacao):
                    avaliacoes[indice] = replace(
                        atual,
                        situacao=melhor.situacao,
                        trecho_de_apoio=melhor.trecho_de_apoio,
                        via_grupo=True,
                    )
        return avaliacoes

    def _melhor_da_familia(
        self, avaliacoes: list[AvaliacaoRequisito], indices: list[int], linhas: list[str], normalizadas: list[str]
    ) -> AvaliacaoRequisito | None:
        abertos = [avaliacoes[i] for i in indices if avaliacoes[i].requisito.grupo_aberto]
        for avaliacao in abertos:
            irmaos = self._catalogo.termos_da_mesma_familia(avaliacao.requisito.nome)
            achado = self._melhor_achado([(termo, TipoDeCobertura.EXATA) for termo in irmaos], linhas, normalizadas)
            if achado:
                return AvaliacaoRequisito(avaliacao.requisito, SituacaoRequisito.ADJACENTE, achado[2])
        return None
