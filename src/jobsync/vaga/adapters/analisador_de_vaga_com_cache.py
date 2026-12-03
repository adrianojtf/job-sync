"""Decorator que guarda em memória a análise de uma descrição de vaga.

Evita pagar duas vezes pela análise da mesma vaga (adaptação, ATS e reavaliações) e faz uma única
chamada ao analisador quando várias solicitações da mesma vaga chegam juntas. O cache vale por
processo. Nenhum texto da vaga vai para o log.
"""
from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict
from collections.abc import Callable

from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa
from jobsync.vaga.domain.analise_vaga import AnaliseVaga
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort

VALIDADE_PADRAO_S = 1200
MAXIMO_PADRAO_DE_VAGAS = 128


class _AnaliseEmAndamento:
    """Chamada em curso: quem pede a mesma vaga espera o resultado do primeiro."""

    def __init__(self) -> None:
        self._concluida = threading.Event()
        self._analise: AnaliseVaga | None = None
        self._erro: BaseException | None = None

    def concluir(self, analise: AnaliseVaga) -> None:
        self._analise = analise
        self._concluida.set()

    def falhar(self, erro: BaseException) -> None:
        self._erro = erro
        self._concluida.set()

    def aguardar(self) -> AnaliseVaga:
        self._concluida.wait()
        if self._erro is not None:
            raise self._erro
        assert self._analise is not None
        return self._analise


class AnalisadorDeVagaComCache(JobDescriptionAnalyzerPort):
    def __init__(
        self,
        delegado: JobDescriptionAnalyzerPort,
        validade_s: float = VALIDADE_PADRAO_S,
        maximo: int = MAXIMO_PADRAO_DE_VAGAS,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        self._delegado = delegado
        self._validade_s = validade_s
        self._maximo = maximo
        self._relogio = relogio
        self._trava = threading.Lock()
        self._guardadas: OrderedDict[str, tuple[float, AnaliseVaga]] = OrderedDict()
        self._em_andamento: dict[str, _AnaliseEmAndamento] = {}

    def analisar(self, descricao_vaga: str) -> AnaliseVaga:
        chave = hashlib.sha256(descricao_vaga.strip().encode("utf-8")).hexdigest()
        with self._trava:
            guardada = self._obter_valida(chave)
            em_andamento = self._em_andamento.get(chave)
            if guardada is None and em_andamento is None:
                em_andamento = _AnaliseEmAndamento()
                self._em_andamento[chave] = em_andamento
                situacao = "miss"
            else:
                situacao = "hit" if guardada is not None else "espera"

        with medir_etapa("cache_analise_vaga", cache=situacao):
            if guardada is not None:
                return guardada
            if situacao == "espera":
                return em_andamento.aguardar()
            return self._analisar_e_guardar(chave, descricao_vaga, em_andamento)

    def _analisar_e_guardar(self, chave: str, descricao_vaga: str, em_andamento: _AnaliseEmAndamento) -> AnaliseVaga:
        try:
            analise = self._delegado.analisar(descricao_vaga)
        except BaseException as erro:
            with self._trava:
                del self._em_andamento[chave]
            em_andamento.falhar(erro)
            raise
        with self._trava:
            self._guardar(chave, analise)
            del self._em_andamento[chave]
        em_andamento.concluir(analise)
        return analise

    def _obter_valida(self, chave: str) -> AnaliseVaga | None:
        entrada = self._guardadas.get(chave)
        if entrada is None:
            return None
        expira_em, analise = entrada
        if self._relogio() > expira_em:
            del self._guardadas[chave]
            return None
        return analise

    def _guardar(self, chave: str, analise: AnaliseVaga) -> None:
        self._guardadas.pop(chave, None)
        self._guardadas[chave] = (self._relogio() + self._validade_s, analise)
        while len(self._guardadas) > self._maximo:
            self._guardadas.popitem(last=False)
