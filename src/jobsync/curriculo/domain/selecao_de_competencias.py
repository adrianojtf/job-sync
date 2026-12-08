"""Serviço de domínio: o que entra na seção Competências e o corte pelo teto (JOB-0044).

A decisão é do domínio, não da IA: entra o que o candidato tem (itens do perfil), o que as suas
experiências citam e as tecnologias equivalentes aplicadas (JOB-0037). A tecnologia ou ferramenta
da vaga sem evidência vira lacuna. Requisitos que não são tecnologia nem ferramenta (habilidades,
metodologias, domínios) nunca entram. A IA só agrupa e ordena o que é permitido.
"""
from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from jobsync.curriculo.domain.competencias import CategoriaCompetencia
from jobsync.curriculo.domain.equivalencia_tecnologia import EquivalenciaTecnologia, menciona_tecnologia
from jobsync.curriculo.domain.normalizador_de_competencias import NormalizadorDeCompetencias
from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias, TipoDeCobertura
from jobsync.vaga import CategoriaRequisitoTecnico, RequisitoTecnico
from jobsync.vaga.domain.analise_vaga import ImportanciaRequisito

TETO_DE_COMPETENCIAS = 45

_CATEGORIAS_CONSIDERADAS = (
    CategoriaRequisitoTecnico.TECNOLOGIA,
    CategoriaRequisitoTecnico.FERRAMENTA,
    CategoriaRequisitoTecnico.BANCO_DE_DADOS,
)


_ORDEM_DE_IMPORTANCIA = {
    ImportanciaRequisito.OBRIGATORIO: 0,
    ImportanciaRequisito.ESPERADO: 1,
    ImportanciaRequisito.DESEJAVEL: 2,
}


@dataclass(frozen=True)
class ResultadoDaSelecao:
    permitidos: tuple[str, ...]
    """Itens que podem aparecer em Competências, na ordem do candidato."""
    lacunas: tuple[str, ...]
    """Tecnologias e ferramentas da vaga sem evidência, na ordem em que a vaga as cita."""
    relevantes: tuple[str, ...] = ()
    """Os permitidos que a vaga pede; sobrevivem ao corte pelo teto."""
    descartados: tuple[str, ...] = ()
    """Itens do candidato que não são técnicos e ficaram de fora, para a revisão."""


def _chave(texto: str) -> str:
    return texto.strip().casefold()


_COBERTURAS_QUE_COMPROVAM = (TipoDeCobertura.EXATA, TipoDeCobertura.SINONIMO, TipoDeCobertura.HIERARQUIA)


class SelecaoDeCompetencias:
    def __init__(self, catalogo: CatalogoDeEquivalencias | None = None) -> None:
        self._catalogo = catalogo or CatalogoDeEquivalencias()
        self._normalizador = NormalizadorDeCompetencias(self._catalogo)

    def _menciona(self, texto: str, requisito: str) -> bool:
        """O texto cita o requisito ou um termo que o comprova (sinônimo ou membro); adjacente não comprova."""
        return any(
            menciona_tecnologia(texto, termo)
            for termo, cobertura in self._catalogo.termos_que_satisfazem(requisito)
            if cobertura in _COBERTURAS_QUE_COMPROVAM
        )

    def selecionar(
        self,
        itens_do_candidato: Sequence[str],
        textos_das_experiencias: Sequence[str],
        requisitos_da_vaga: Sequence[RequisitoTecnico],
        equivalencias: Sequence[EquivalenciaTecnologia],
    ) -> ResultadoDaSelecao:
        normalizacao = self._normalizador.analisar(itens_do_candidato)
        itens = normalizacao.itens
        permitidos: dict[str, str] = {_chave(item): item for item in itens}

        nomes_da_vaga = self._nomes_considerados(requisitos_da_vaga)
        for nome in nomes_da_vaga:
            if any(self._menciona(texto, nome) for texto in textos_das_experiencias):
                permitidos.setdefault(_chave(nome), nome)
        for equivalencia in equivalencias:
            permitidos.setdefault(_chave(equivalencia.alvo), equivalencia.alvo)

        lacunas = tuple(
            nome
            for nome in nomes_da_vaga
            if _chave(nome) not in permitidos
            and not any(self._menciona(item, nome) for item in itens)
        )
        lista = self._normalizador.normalizar(tuple(permitidos.values()))
        relevantes = tuple(
            item
            for nome in nomes_da_vaga
            for item in lista
            if menciona_tecnologia(item, nome) or menciona_tecnologia(nome, item)
        )
        relevantes = tuple(dict.fromkeys(relevantes))
        return ResultadoDaSelecao(
            permitidos=lista, lacunas=lacunas, relevantes=relevantes, descartados=normalizacao.descartados
        )

    @staticmethod
    def _nomes_considerados(requisitos: Sequence[RequisitoTecnico]) -> tuple[str, ...]:
        nomes: dict[str, str] = {}
        considerados = sorted(
            (r for r in requisitos if r.importancia in _ORDEM_DE_IMPORTANCIA),
            key=lambda requisito: _ORDEM_DE_IMPORTANCIA[requisito.importancia],
        )
        for requisito in considerados:
            if requisito.categoria in _CATEGORIAS_CONSIDERADAS:
                nomes.setdefault(_chave(requisito.nome), requisito.nome.strip())
        return tuple(nomes.values())


def restringir_aos_permitidos(
    categorias: Sequence[CategoriaCompetencia],
    permitidos: Collection[str],
    normalizador: NormalizadorDeCompetencias | None = None,
) -> tuple[CategoriaCompetencia, ...]:
    """Descarta o que a IA acrescentou fora do conjunto permitido; categoria sem item some.

    Cada tag assume a forma canônica e o item que se repete entre categorias fica só na primeira.
    """
    normalizador = normalizador or NormalizadorDeCompetencias()
    chaves = {_chave(normalizador.forma_canonica(item)) for item in permitidos if normalizador.eh_tecnico(item)}
    vistas: set[str] = set()
    resultado = []
    for categoria in categorias:
        restantes = []
        for tag in categoria.tags:
            canonica = normalizador.forma_canonica(tag)
            if _chave(canonica) in chaves and normalizador.eh_tecnico(canonica) and _chave(canonica) not in vistas:
                vistas.add(_chave(canonica))
                restantes.append(canonica)
        if restantes:
            resultado.append(CategoriaCompetencia(categoria.nome, tuple(restantes)))
    return tuple(resultado)


def limitar_ao_teto(
    categorias: Sequence[CategoriaCompetencia],
    relevantes: Collection[str],
    teto: int = TETO_DE_COMPETENCIAS,
) -> tuple[CategoriaCompetencia, ...]:
    """Corta a lista ao teto: sai primeiro, do fim para o começo, o que a vaga não pede."""
    chaves_relevantes = {_chave(nome) for nome in relevantes}
    posicoes = [
        (indice_categoria, indice_tag)
        for indice_categoria, categoria in enumerate(categorias)
        for indice_tag in range(len(categoria.tags))
    ]
    excesso = len(posicoes) - teto
    removidas: set[tuple[int, int]] = set()
    if excesso > 0:
        for relevante in (False, True):
            for posicao in reversed(posicoes):
                if len(removidas) >= excesso:
                    break
                tag = categorias[posicao[0]].tags[posicao[1]]
                if posicao not in removidas and (_chave(tag) in chaves_relevantes) == relevante:
                    removidas.add(posicao)
    resultado = []
    for indice_categoria, categoria in enumerate(categorias):
        restantes = tuple(
            tag for indice_tag, tag in enumerate(categoria.tags) if (indice_categoria, indice_tag) not in removidas
        )
        if restantes:
            resultado.append(CategoriaCompetencia(categoria.nome, restantes))
    return tuple(resultado)
