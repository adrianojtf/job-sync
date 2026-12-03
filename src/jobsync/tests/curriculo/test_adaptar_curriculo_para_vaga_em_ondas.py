import logging
import threading
import time

import pytest

from jobsync.curriculo import ContextoVaga, SecaoCurriculo, TipoSecao
from jobsync.curriculo.domain.extrator_curriculo_port import ExtratorCurriculoPort
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga import (
    AdaptarCurriculoParaVaga,
    AdaptarCurriculoParaVagaInputDto,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga.dtos import StatusAvaliacaoAutomatica
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorSequencial
from jobsync.tests.curriculo.test_adaptar_curriculo_para_vaga_service import (
    AjustadorExperienciaFake,
    AjustadorTextoFake,
    AvaliadorDescricaoVagaFake,
    AvaliadorExperienciaFake,
    ExtratorFake,
    IdentificadorEquivalenciasFake,
    JobDescriptionAnalyzerFake,
    _avaliacao_experiencia,
    _avaliacao_vaga,
    _curriculo_exemplo,
    _experiencias_exemplo,
    _input_estruturado,
)
from jobsync.vaga import AnaliseVaga

_BARREIRA_S = 5


def _analise() -> AnaliseVaga:
    return AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")


def _input_pdf() -> AdaptarCurriculoParaVagaInputDto:
    return AdaptarCurriculoParaVagaInputDto(
        pdf_curriculo=b"pdf",
        descricao_vaga="vaga",
        idioma_alvo="pt",
        cargo_alvo="Cargo",
        empresa_alvo="Empresa",
    )


def _executor_em_threads() -> ExecutorDeTarefasEmThreads:
    return ExecutorDeTarefasEmThreads(maximo_de_chamadas=8)


class RegistroDeEventos:
    def __init__(self):
        self._trava = threading.Lock()
        self.eventos: list[str] = []

    def registrar(self, evento: str) -> None:
        with self._trava:
            self.eventos.append(evento)


class AjustadorTextoNaBarreira(AjustadorTextoFake):
    def __init__(self, barreira: threading.Barrier | None = None, registro: RegistroDeEventos | None = None):
        super().__init__()
        self._barreira = barreira
        self._registro = registro

    def ajustar_secao(self, secao, contexto, ajustes=(), itens_permitidos=None):
        if self._registro is not None:
            self._registro.registrar("ajustar_secao")
        if self._barreira is not None:
            self._barreira.wait()
        return super().ajustar_secao(secao, contexto, ajustes, itens_permitidos)


class AjustadorExperienciaNaBarreira(AjustadorExperienciaFake):
    def __init__(
        self,
        barreira: threading.Barrier | None = None,
        registro: RegistroDeEventos | None = None,
        atrasos_s: dict[str, float] | None = None,
        falhar_em: str | None = None,
    ):
        super().__init__()
        self._barreira = barreira
        self._registro = registro
        self._atrasos_s = atrasos_s or {}
        self._falhar_em = falhar_em
        self.erro = RuntimeError("falha ao ajustar a experiência")

    def ajustar(self, experiencia, contexto, diretrizes):
        if self._registro is not None:
            self._registro.registrar("ajustar_experiencia")
        if self._barreira is not None:
            self._barreira.wait()
        time.sleep(self._atrasos_s.get(experiencia.empresa, 0.0))
        if experiencia.empresa == self._falhar_em:
            raise self.erro
        return super().ajustar(experiencia, contexto, diretrizes)


class AvaliadorExperienciaPorEmpresa(AvaliadorExperienciaFake):
    def __init__(self, barreira: threading.Barrier | None = None, falhar_em: str | None = None):
        super().__init__(_avaliacao_experiencia())
        self._barreira = barreira
        self._falhar_em = falhar_em

    def avaliar(self, experiencia, descricao_vaga):
        if self._barreira is not None:
            self._barreira.wait()
        if experiencia.empresa == self._falhar_em:
            raise RuntimeError("Jev indisponível")
        return super().avaliar(experiencia, descricao_vaga)


class AvaliadorDescricaoNaBarreira(AvaliadorDescricaoVagaFake):
    def __init__(self, barreira: threading.Barrier):
        super().__init__(_avaliacao_vaga())
        self._barreira = barreira

    def avaliar(self, descricao_vaga):
        self._barreira.wait()
        return super().avaliar(descricao_vaga)


class ExtratorNaBarreira(ExtratorFake):
    def __init__(self, barreira: threading.Barrier):
        super().__init__(_curriculo_exemplo())
        self._barreira = barreira

    def extrair(self, conteudo_pdf):
        self._barreira.wait()
        return super().extrair(conteudo_pdf)


class AnalisadorNaBarreira(JobDescriptionAnalyzerFake):
    def __init__(self, barreira: threading.Barrier, registro: RegistroDeEventos | None = None):
        super().__init__(_analise())
        self._barreira = barreira
        self._registro = registro

    def analisar(self, descricao_vaga):
        self._barreira.wait()
        analise = super().analisar(descricao_vaga)
        if self._registro is not None:
            self._registro.registrar("analisar_vaga_concluida")
        return analise


class IdentificadorRegistrando(IdentificadorEquivalenciasFake):
    def __init__(self, registro: RegistroDeEventos):
        super().__init__(())
        self._registro = registro

    def identificar(self, experiencias, contexto: ContextoVaga):
        self._registro.registrar("identificar_equivalencias")
        return super().identificar(experiencias, contexto)


def _barreira(partes: int) -> threading.Barrier:
    return threading.Barrier(partes, timeout=_BARREIRA_S)


def _montar(executor=None, **portas) -> AdaptarCurriculoParaVaga:
    padrao = {
        "extrator": ExtratorFake(_curriculo_exemplo()),
        "analisador_vaga": JobDescriptionAnalyzerFake(_analise()),
        "ajustador_texto": AjustadorTextoFake(),
        "avaliador_descricao_vaga": AvaliadorDescricaoVagaFake(_avaliacao_vaga()),
        "ajustador_experiencia": AjustadorExperienciaFake(),
        "avaliador_experiencia": AvaliadorExperienciaFake(_avaliacao_experiencia()),
        "identificador_equivalencias": IdentificadorEquivalenciasFake(()),
    }
    padrao.update(portas)
    return AdaptarCurriculoParaVaga(**padrao, executor=executor)


class TestAdaptarCurriculoParaVagaEmOndas:
    def test_sem_executor_informado_tudo_roda_na_thread_chamadora(self):
        threads: list[threading.Thread] = []

        class AjustadorTextoRegistrandoThread(AjustadorTextoFake):
            def ajustar_secao(self, secao, contexto, ajustes=(), itens_permitidos=None):
                threads.append(threading.current_thread())
                return super().ajustar_secao(secao, contexto, ajustes, itens_permitidos)

        caso_de_uso = _montar(ajustador_texto=AjustadorTextoRegistrandoThread())

        caso_de_uso.executar(_input_estruturado())

        assert threads and all(thread is threading.current_thread() for thread in threads)

    @pytest.mark.parametrize("entrada", [_input_estruturado, _input_pdf], ids=["estruturado", "pdf"])
    def test_o_resultado_em_threads_e_igual_ao_do_executor_sequencial(self, entrada):
        sequencial = _montar(ExecutorSequencial()).executar(entrada())

        em_threads = _montar(_executor_em_threads()).executar(entrada())

        assert em_threads == sequencial

    def test_secoes_de_texto_e_experiencias_rodam_ao_mesmo_tempo(self):
        barreira = _barreira(3 + 2)
        caso_de_uso = _montar(
            _executor_em_threads(),
            ajustador_texto=AjustadorTextoNaBarreira(barreira),
            ajustador_experiencia=AjustadorExperienciaNaBarreira(barreira),
        )

        resultado = caso_de_uso.executar(_input_estruturado())

        assert len(resultado.rascunho.experiencias) == 2
        assert len(resultado.rascunho.secoes) == 2

    def test_com_o_executor_sequencial_a_mesma_barreira_nao_e_atendida(self):
        barreira = threading.Barrier(3 + 2, timeout=0.2)
        caso_de_uso = _montar(
            ExecutorSequencial(),
            ajustador_texto=AjustadorTextoNaBarreira(barreira),
        )

        with pytest.raises(threading.BrokenBarrierError):
            caso_de_uso.executar(_input_estruturado())

    def test_avaliacao_da_vaga_extracao_e_analise_rodam_ao_mesmo_tempo(self):
        barreira = _barreira(3)
        caso_de_uso = _montar(
            _executor_em_threads(),
            extrator=ExtratorNaBarreira(barreira),
            analisador_vaga=AnalisadorNaBarreira(barreira),
            avaliador_descricao_vaga=AvaliadorDescricaoNaBarreira(barreira),
        )

        resultado = caso_de_uso.executar(_input_pdf())

        assert resultado.status_avaliacao_vaga == StatusAvaliacaoAutomatica.AVALIADA
        assert resultado.rascunho.nome_completo == "Adriano João Teixeira Filho"

    def test_avaliacoes_das_experiencias_rodam_ao_mesmo_tempo(self):
        caso_de_uso = _montar(
            _executor_em_threads(),
            avaliador_experiencia=AvaliadorExperienciaPorEmpresa(barreira=_barreira(2)),
        )

        resultado = caso_de_uso.executar(_input_estruturado())

        assert [item.status for item in resultado.avaliacoes_experiencias] == [StatusAvaliacaoAutomatica.AVALIADA] * 2

    def test_a_analise_vem_antes_das_equivalencias_e_estas_antes_dos_ajustes(self):
        registro = RegistroDeEventos()
        caso_de_uso = _montar(
            _executor_em_threads(),
            analisador_vaga=AnalisadorNaBarreira(_barreira(1), registro),
            identificador_equivalencias=IdentificadorRegistrando(registro),
            ajustador_texto=AjustadorTextoNaBarreira(registro=registro),
            ajustador_experiencia=AjustadorExperienciaNaBarreira(registro=registro),
        )

        caso_de_uso.executar(_input_estruturado())

        eventos = registro.eventos
        assert eventos[0] == "analisar_vaga_concluida"
        assert eventos[1] == "identificar_equivalencias"
        assert len(eventos) == 2 + 3 + 2
        assert set(eventos[2:]) == {"ajustar_secao", "ajustar_experiencia"}

    def test_a_ordem_das_experiencias_e_das_secoes_nao_depende_de_quem_termina_primeiro(self):
        ajustador_experiencia = AjustadorExperienciaNaBarreira(atrasos_s={"Starian": 0.15, "TechCorp": 0.0})
        caso_de_uso = _montar(_executor_em_threads(), ajustador_experiencia=ajustador_experiencia)

        resultado = caso_de_uso.executar(_input_estruturado())

        assert [experiencia.empresa for experiencia in resultado.rascunho.experiencias] == ["Starian", "TechCorp"]
        assert [item.experiencia.empresa for item in resultado.avaliacoes_experiencias] == ["Starian", "TechCorp"]
        assert [secao.tipo for secao in resultado.rascunho.secoes] == [TipoSecao.PERFIL, TipoSecao.FORMACAO]

    def test_falha_ao_ajustar_uma_experiencia_interrompe_com_o_mesmo_erro(self):
        ajustador_experiencia = AjustadorExperienciaNaBarreira(falhar_em="TechCorp")
        caso_de_uso = _montar(_executor_em_threads(), ajustador_experiencia=ajustador_experiencia)

        with pytest.raises(RuntimeError) as erro:
            caso_de_uso.executar(_input_estruturado())

        assert erro.value is ajustador_experiencia.erro

    def test_falha_ao_ajustar_uma_secao_interrompe_com_o_mesmo_erro(self):
        class AjustadorTextoQueFalha(AjustadorTextoFake):
            def ajustar_secao(self, secao, contexto, ajustes=(), itens_permitidos=None):
                if secao.tipo == TipoSecao.FORMACAO:
                    raise ValueError("resposta inválida")
                return super().ajustar_secao(secao, contexto, ajustes, itens_permitidos)

        caso_de_uso = _montar(_executor_em_threads(), ajustador_texto=AjustadorTextoQueFalha())

        with pytest.raises(ValueError, match="resposta inválida"):
            caso_de_uso.executar(_input_estruturado())

    def test_falha_da_analise_da_vaga_interrompe_com_o_mesmo_erro(self):
        class AnalisadorQueFalha(JobDescriptionAnalyzerFake):
            def analisar(self, descricao_vaga):
                raise RuntimeError("OpenAI fora do ar")

        caso_de_uso = _montar(_executor_em_threads(), analisador_vaga=AnalisadorQueFalha(_analise()))

        with pytest.raises(RuntimeError, match="OpenAI fora do ar"):
            caso_de_uso.executar(_input_pdf())

    def test_falha_da_avaliacao_de_uma_experiencia_so_marca_essa_como_indisponivel(self):
        caso_de_uso = _montar(
            _executor_em_threads(),
            avaliador_experiencia=AvaliadorExperienciaPorEmpresa(falhar_em="TechCorp"),
        )

        resultado = caso_de_uso.executar(_input_estruturado())

        assert [item.status for item in resultado.avaliacoes_experiencias] == [
            StatusAvaliacaoAutomatica.AVALIADA,
            StatusAvaliacaoAutomatica.INDISPONIVEL,
        ]
        assert resultado.avaliacoes_experiencias[1].avaliacao is None
        assert len(resultado.rascunho.experiencias) == 2

    def test_falha_da_avaliacao_da_vaga_segue_sem_derrubar_o_rascunho(self):
        caso_de_uso = _montar(
            _executor_em_threads(),
            avaliador_descricao_vaga=AvaliadorDescricaoVagaFake(_avaliacao_vaga(), erro=RuntimeError("Jev fora")),
        )

        resultado = caso_de_uso.executar(_input_pdf())

        assert resultado.avaliacao_vaga is None
        assert resultado.status_avaliacao_vaga == StatusAvaliacaoAutomatica.INDISPONIVEL
        assert len(resultado.rascunho.secoes) == 3

    def test_a_extracao_so_roda_no_fluxo_de_pdf(self):
        extrator = ExtratorFake(_curriculo_exemplo())
        caso_de_uso = _montar(_executor_em_threads(), extrator=extrator)

        caso_de_uso.executar(_input_estruturado())
        assert extrator.recebeu_pdf is None
        caso_de_uso.executar(_input_pdf())

        assert extrator.recebeu_pdf == b"pdf"

    def test_falha_da_identificacao_de_equivalencias_segue_com_plano_vazio(self):
        caso_de_uso = _montar(
            _executor_em_threads(),
            identificador_equivalencias=IdentificadorEquivalenciasFake(erro=RuntimeError("fora")),
        )

        resultado = caso_de_uso.executar(_input_estruturado())

        assert len(resultado.rascunho.experiencias) == 2

    def test_mantem_as_etapas_de_medicao_em_threads(self, caplog):
        caso_de_uso = _montar(_executor_em_threads())

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            caso_de_uso.executar(_input_estruturado())

        mensagens = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
        etapas = {mensagem.split()[0] for mensagem in mensagens}
        assert {
            "etapa=avaliar_descricao_vaga",
            "etapa=analisar_vaga",
            "etapa=identificar_equivalencias",
            "etapa=ajustar_secao",
            "etapa=ajustar_experiencia",
            "etapa=avaliar_experiencia",
            "etapa=adaptar_curriculo",
        } <= etapas
        assert mensagens[-1].startswith("etapa=adaptar_curriculo")
