"""Domain Service: escolhe os trechos do currículo que mais falam de um requisito."""
from __future__ import annotations

import re

from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias, TipoDeCobertura
from jobsync.shared_kernel.domain.menciona_termo import contem_palavra, normalizar_para_comparacao
from jobsync.vaga.domain.analise_vaga import RequisitoTecnico

_TAMANHO_DO_TRECHO = 300
_LETRAS_DO_RADICAL = 5
_MINIMO_DE_LETRAS_DA_PALAVRA = 4
_MINIMO_DE_PALAVRAS_DA_LINHA_INFORMATIVA = 5
_PALAVRAS_COMUNS = frozenset(
    {
        "with", "from", "that", "this", "have", "your", "into", "para", "como", "uma", "dos", "das", "nos",
        "nas", "que", "por", "mais", "sobre", "experience", "experiencia", "knowledge", "conhecimento",
        "ability", "capacidade", "strong", "solid", "years", "anos", "work", "working", "using", "usando",
    }
)
_PALAVRA = re.compile(r"[^\W_]+")


def _radicais(texto: str) -> set[str]:
    palavras = _PALAVRA.findall(normalizar_para_comparacao(texto))
    return {
        palavra[:_LETRAS_DO_RADICAL]
        for palavra in palavras
        if len(palavra) >= _MINIMO_DE_LETRAS_DA_PALAVRA and palavra not in _PALAVRAS_COMUNS
    }


class SelecionadorDeTrechos:
    """Pontua cada linha pelo termo do requisito (e equivalentes do catálogo) e pelas palavras em comum.

    Sem nenhuma sobreposição, devolve as primeiras linhas informativas, para o avaliador julgar por
    significado, por exemplo quando vaga e currículo estão em idiomas diferentes.
    """

    def __init__(
        self,
        catalogo: CatalogoDeEquivalencias | None = None,
        maximo_de_trechos: int = 3,
        maximo_de_caracteres: int = 1200,
    ) -> None:
        self._catalogo = catalogo or CatalogoDeEquivalencias()
        self._maximo_de_trechos = maximo_de_trechos
        self._maximo_de_caracteres = maximo_de_caracteres

    def selecionar(self, requisito: RequisitoTecnico, texto_do_curriculo: str) -> tuple[str, ...]:
        linhas = [linha.strip() for linha in texto_do_curriculo.splitlines() if linha.strip()]
        if not linhas:
            return ()
        termos = self._catalogo.termos_que_satisfazem(requisito.nome)
        radicais_do_requisito = _radicais(requisito.nome)
        pontuadas = [
            (self._pontuar(normalizar_para_comparacao(linha), termos, radicais_do_requisito, linha), indice, linha)
            for indice, linha in enumerate(linhas)
        ]
        relevantes = sorted((p for p in pontuadas if p[0] > 0), key=lambda p: (-p[0], p[1]))
        escolhidas = [linha for _, _, linha in relevantes] or self._linhas_informativas(linhas)
        return self._limitar(escolhidas)

    @staticmethod
    def _pontuar(normalizada: str, termos, radicais_do_requisito: set[str], original: str) -> int:
        pontos = 0
        for termo, tipo in termos:
            if contem_palavra(normalizada, termo):
                pontos += 1 if tipo == TipoDeCobertura.ADJACENTE else 3
        return pontos + len(radicais_do_requisito & _radicais(original))

    @staticmethod
    def _linhas_informativas(linhas: list[str]) -> list[str]:
        return [
            linha for linha in linhas if len(linha.split()) >= _MINIMO_DE_PALAVRAS_DA_LINHA_INFORMATIVA
        ]

    def _limitar(self, linhas: list[str]) -> tuple[str, ...]:
        trechos: list[str] = []
        usados = 0
        for linha in linhas[: self._maximo_de_trechos]:
            restante = self._maximo_de_caracteres - usados
            if restante <= 0:
                break
            trecho = linha[: min(_TAMANHO_DO_TRECHO, restante)]
            trechos.append(trecho)
            usados += len(trecho)
        return tuple(trechos)
