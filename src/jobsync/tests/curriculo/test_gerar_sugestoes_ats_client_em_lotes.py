import logging
import threading

import pytest

from jobsync.ats_score import ResultadoAtsScore
from jobsync.curriculo import Curriculo, SecaoCurriculo, TipoSecao
from jobsync.curriculo.adapters.gerar_sugestoes_ats_client import GerarSugestoesAtsClient
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorSequencial
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

_PREFIXO_DOS_REQUISITOS = "Requisitos da vaga não encontrados no currículo: "


class ClienteOpenAIPorLote:
    """Responde, para cada requisito do prompt, um ajuste (ou uma lacuna, se o nome começa com `Lacuna`)."""

    def __init__(self):
        self._trava = threading.Lock()
        self.prompts: list[str] = []
        self.erro_no_lote_com: str | None = None
        self.erro: Exception | None = None
        self.resposta_vazia_no_lote_com: str | None = None
        self.achados_extras: list[dict] = []
        self.barreira: threading.Barrier | None = None

    def solicitar_json(self, prompt_sistema: str, prompt_usuario: str) -> dict:
        if self.barreira is not None:
            self.barreira.wait()
        with self._trava:
            self.prompts.append(prompt_usuario)
        nomes = self.requisitos_do_prompt(prompt_usuario)
        if self.erro_no_lote_com in nomes:
            raise self.erro
        if self.resposta_vazia_no_lote_com in nomes:
            return {"ajustes_de_redacao": [], "lacunas": [], "achados": []}
        ajustes = [f"{nome}: ajuste" for nome in nomes if not nome.startswith("Lacuna")]
        lacunas = [f"{nome}: lacuna" for nome in nomes if nome.startswith("Lacuna")]
        achados = [
            {"requisito": nome, "lacuna_real": nome.startswith("Lacuna"), "destino": "skill", "experiencia": 1}
            for nome in nomes
        ]
        return {"ajustes_de_redacao": ajustes, "lacunas": lacunas, "achados": achados + self.achados_extras}

    @staticmethod
    def requisitos_do_prompt(prompt: str) -> list[str]:
        linha = next(l for l in prompt.splitlines() if l.startswith(_PREFIXO_DOS_REQUISITOS))
        return linha.removeprefix(_PREFIXO_DOS_REQUISITOS).split(", ")


def _curriculo() -> Curriculo:
    return Curriculo(
        nome_completo="Fulano de Tal",
        email="fulano@example.com",
        linkedin="linkedin.com/in/fulano",
        secoes=(SecaoCurriculo(TipoSecao.PERFIL, "Perfil", "Fulano trabalha com Python."),),
    )


def _requisito(nome: str, grupo: str | None = None) -> RequisitoTecnico:
    return RequisitoTecnico(
        nome=nome,
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        grupo=grupo,
    )


def _nomes(quantidade: int) -> list[str]:
    return [f"Req{i:02d}" for i in range(1, quantidade + 1)]


def _gerar(gerador: GerarSugestoesAtsClient, requisitos: list[RequisitoTecnico], experiencias=("Dev - Acme", "QA - Beta")):
    analise = AnaliseVaga(requisitos=tuple(requisitos), ambiguidade=(), texto_original="Vaga de backend.")
    resultado_ats = ResultadoAtsScore(nota=40, requisitos_faltantes=tuple(requisitos))
    return gerador.gerar_separadas(_curriculo(), analise, resultado_ats, experiencias)


def _gerador(cliente, *, tamanho_lote=7, limiar_lotes=8, executor=None) -> GerarSugestoesAtsClient:
    return GerarSugestoesAtsClient(
        cliente_openai=cliente,
        executor=executor or ExecutorDeTarefasEmThreads(maximo_de_chamadas=6),
        tamanho_lote=tamanho_lote,
        limiar_lotes=limiar_lotes,
    )


class TestGerarSugestoesAtsClientEmLotes:
    @pytest.mark.parametrize("quantidade", [1, 7, 8])
    def test_ate_o_limiar_faz_uma_unica_chamada(self, quantidade):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(quantidade)])

        assert len(cliente.prompts) == 1

    def test_acima_do_limiar_divide_em_lotes_de_ate_7_requisitos(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(9)])

        lotes = sorted(cliente.requisitos_do_prompt(prompt) for prompt in cliente.prompts)
        assert lotes == [_nomes(9)[:7], _nomes(9)[7:]]

    def test_21_requisitos_viram_3_lotes_de_7(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(21)])

        assert sorted(len(cliente.requisitos_do_prompt(prompt)) for prompt in cliente.prompts) == [7, 7, 7]

    def test_cada_requisito_vai_para_um_unico_lote(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(21)])

        enviados = [nome for prompt in cliente.prompts for nome in cliente.requisitos_do_prompt(prompt)]
        assert sorted(enviados) == _nomes(21)

    def test_alternativas_do_mesmo_grupo_ficam_no_mesmo_lote(self):
        cliente = ClienteOpenAIPorLote()
        requisitos = [
            *[_requisito(nome) for nome in _nomes(6)],
            _requisito("Terraform", grupo="iac"),
            _requisito("Req07"),
            _requisito("CloudFormation", grupo="iac"),
            _requisito("Req08"),
        ]

        _gerar(_gerador(cliente), requisitos)

        lotes = [cliente.requisitos_do_prompt(prompt) for prompt in cliente.prompts]
        assert len(lotes) == 2
        com_terraform = next(lote for lote in lotes if "Terraform" in lote)
        assert "CloudFormation" in com_terraform
        assert sorted(nome for lote in lotes for nome in lote) == sorted(r.nome for r in requisitos)

    def test_grupo_maior_que_o_lote_fica_inteiro_num_lote_proprio(self):
        cliente = ClienteOpenAIPorLote()
        grupo = [_requisito(f"Alt{i}", grupo="bancos") for i in range(9)]

        _gerar(_gerador(cliente, tamanho_lote=7), [*grupo, _requisito("Req01")])

        lotes = [cliente.requisitos_do_prompt(prompt) for prompt in cliente.prompts]
        assert sorted(len(lote) for lote in lotes) == [1, 9]

    def test_reune_ajustes_lacunas_e_achados_na_ordem_dos_lotes(self):
        cliente = ClienteOpenAIPorLote()
        nomes = ["Req01", "Lacuna02", *_nomes(9)[2:]]
        executor = ExecutorSequencial()

        sugestoes = _gerar(_gerador(cliente, executor=executor), [_requisito(nome) for nome in nomes])

        assert sugestoes.ajustes_de_redacao == tuple(f"{nome}: ajuste" for nome in nomes if nome != "Lacuna02")
        assert sugestoes.lacunas == ("Lacuna02: lacuna",)
        assert [achado.requisito for achado in sugestoes.achados] == nomes

    def test_cada_requisito_aparece_uma_vez_no_resultado_reunido(self):
        cliente = ClienteOpenAIPorLote()
        cliente.achados_extras = [{"requisito": "Req01", "lacuna_real": False, "destino": "skill"}]
        nomes = _nomes(21)

        sugestoes = _gerar(_gerador(cliente), [_requisito(nome) for nome in nomes])

        assert sorted(achado.requisito for achado in sugestoes.achados) == nomes
        assert len(sugestoes.ajustes_de_redacao) == 21

    def test_cada_lote_reenvia_o_curriculo_a_vaga_e_as_experiencias_numeradas(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(9)])

        assert len(cliente.prompts) == 2
        for prompt in cliente.prompts:
            assert "Python" in prompt
            assert "Vaga de backend." in prompt
            assert "0: Dev - Acme" in prompt
            assert "1: QA - Beta" in prompt

    def test_cada_lote_anonimiza_o_candidato(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(9)])

        for prompt in cliente.prompts:
            assert "Fulano" not in prompt
            assert "fulano@example.com" not in prompt

    def test_tamanho_de_lote_zero_desliga_os_lotes(self):
        cliente = ClienteOpenAIPorLote()

        sugestoes = _gerar(_gerador(cliente, tamanho_lote=0), [_requisito(nome) for nome in _nomes(21)])

        assert len(cliente.prompts) == 1
        assert cliente.requisitos_do_prompt(cliente.prompts[0]) == _nomes(21)
        assert len(sugestoes.achados) == 21

    def test_sem_configuracao_o_comportamento_e_o_de_uma_chamada_unica(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(GerarSugestoesAtsClient(cliente_openai=cliente), [_requisito(nome) for nome in _nomes(21)])

        assert len(cliente.prompts) == 1

    def test_o_limiar_e_configuravel(self):
        cliente = ClienteOpenAIPorLote()

        _gerar(_gerador(cliente, tamanho_lote=3, limiar_lotes=4), [_requisito(nome) for nome in _nomes(5)])

        assert sorted(len(cliente.requisitos_do_prompt(prompt)) for prompt in cliente.prompts) == [2, 3]

    def test_a_falha_de_um_lote_falha_o_conjunto_com_o_mesmo_erro(self):
        cliente = ClienteOpenAIPorLote()
        cliente.erro_no_lote_com = "Req09"
        cliente.erro = RuntimeError("Falha ao solicitar resposta à API OpenAI.")

        with pytest.raises(RuntimeError) as erro:
            _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(9)])

        assert erro.value is cliente.erro

    def test_lote_sem_nenhuma_sugestao_falha_o_conjunto_como_a_chamada_unica(self):
        cliente = ClienteOpenAIPorLote()
        cliente.resposta_vazia_no_lote_com = "Req09"

        with pytest.raises(ValueError, match="sugestões"):
            _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(9)])

    def test_os_lotes_rodam_ao_mesmo_tempo(self):
        cliente = ClienteOpenAIPorLote()
        cliente.barreira = threading.Barrier(3, timeout=5)

        sugestoes = _gerar(_gerador(cliente), [_requisito(nome) for nome in _nomes(21)])

        assert len(sugestoes.ajustes_de_redacao) == 21

    def test_com_o_executor_sequencial_o_resultado_e_o_mesmo(self):
        requisitos = [_requisito(nome) for nome in _nomes(21)]

        em_threads = _gerar(_gerador(ClienteOpenAIPorLote()), requisitos)
        sequencial = _gerar(_gerador(ClienteOpenAIPorLote(), executor=ExecutorSequencial()), requisitos)

        assert em_threads == sequencial

    def test_registra_cada_lote_no_logger_de_medicao_sem_o_texto_da_vaga_nem_os_requisitos(self, caplog):
        cliente = ClienteOpenAIPorLote()

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            _gerar(_gerador(cliente, executor=ExecutorSequencial()), [_requisito(nome) for nome in _nomes(21)])

        linhas = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao" and "gerar_sugestoes_ats" in r.getMessage()]
        assert [linha for linha in linhas if "lote=1/3" in linha and "requisitos=7" in linha]
        assert [linha for linha in linhas if "lote=2/3" in linha]
        assert [linha for linha in linhas if "lote=3/3" in linha]
        assert all("Req" not in linha and "backend" not in linha for linha in linhas)

    @pytest.mark.parametrize("tamanho_lote", [-1, 1.5, "7", True])
    def test_tamanho_de_lote_invalido_gera_erro_claro(self, tamanho_lote):
        with pytest.raises(ValueError, match="lote"):
            GerarSugestoesAtsClient(cliente_openai=ClienteOpenAIPorLote(), tamanho_lote=tamanho_lote)

    @pytest.mark.parametrize("limiar", [0, -1, 2.5, "8", True])
    def test_limiar_invalido_gera_erro_claro(self, limiar):
        with pytest.raises(ValueError, match="limiar"):
            GerarSugestoesAtsClient(cliente_openai=ClienteOpenAIPorLote(), limiar_lotes=limiar)
