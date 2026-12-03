import importlib.util
import sys
from pathlib import Path

import pytest

from jobsync.vaga import AnaliseVaga, CategoriaRequisitoTecnico, OrigemRequisitoTecnico, RequisitoTecnico, TipoRequisitoTecnico

_CAMINHO = next(
    caminho
    for pai in Path(__file__).resolve().parents
    for caminho in pai.glob("sdd/specs/**/job-0051-*/spike/spike_analise_vaga.py")
)
_especificacao = importlib.util.spec_from_file_location("spike_analise_vaga", _CAMINHO)
spike = importlib.util.module_from_spec(_especificacao)
sys.modules["spike_analise_vaga"] = spike
_especificacao.loader.exec_module(spike)


def _analise(*nomes: str) -> AnaliseVaga:
    requisitos = tuple(
        RequisitoTecnico(
            nome=nome,
            categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
            tipo=TipoRequisitoTecnico.EXPLICITO,
            origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        )
        for nome in nomes
    )
    return AnaliseVaga(requisitos=requisitos, ambiguidade=(), texto_original="vaga")


class AnalisadorFake:
    def __init__(self, nomes: tuple[str, ...], erro: Exception | None = None):
        self.nomes = nomes
        self.erro = erro
        self.chamadas = 0

    def analisar(self, descricao_vaga: str) -> AnaliseVaga:
        self.chamadas += 1
        if self.erro is not None:
            raise self.erro
        return _analise(*self.nomes)


class RelogioFake:
    def __init__(self, passos: list[float]):
        self._valores = iter(passos)

    def __call__(self) -> float:
        return next(self._valores)


class TestSpikeAnaliseVaga:
    def test_mede_cada_execucao_e_guarda_a_mediana(self):
        analisador = AnalisadorFake(("Python",))
        variante = spike.Variante("a_linha_de_base", "base", lambda: analisador)
        relogio = RelogioFake([0, 10, 10, 40, 40, 45])

        medicao = spike.medir(variante, "vaga.txt", "texto", execucoes=3, relogio=relogio)

        assert analisador.chamadas == 3
        assert medicao.tempos_s == [10, 30, 5]
        assert medicao.mediana_s == 10
        assert medicao.requisitos == ("Python",)

    def test_falha_de_uma_variante_e_registrada_sem_interromper(self):
        variante = spike.Variante("b", "b", lambda: AnalisadorFake((), erro=RuntimeError("x")))

        medicao = spike.medir(variante, "vaga.txt", "texto", execucoes=2)

        assert medicao.falha == "RuntimeError"
        assert medicao.mediana_s is None

    def test_falha_ao_criar_o_analisador_tambem_e_registrada(self):
        def criar():
            raise ValueError("modelo não aceita o parâmetro")

        medicao = spike.medir(spike.Variante("b", "b", criar), "vaga.txt", "texto", execucoes=1)

        assert medicao.falha == "ValueError"

    def test_diferenca_mostra_o_que_a_variante_perdeu_e_acrescentou(self):
        perdidos, acrescentados = spike.diferenca_de_requisitos(["Python", "Docker"], ["python", "Kafka"])

        assert perdidos == ("Docker",)
        assert acrescentados == ("Kafka",)

    def test_executar_roda_todas_as_variantes_em_todas_as_vagas(self):
        variantes = [
            spike.Variante("a_linha_de_base", "a", lambda: AnalisadorFake(("Python",))),
            spike.Variante("c_prompt_enxuto", "c", lambda: AnalisadorFake(("Python", "Go"))),
        ]

        medicoes = spike.executar(variantes, {"v1": "t1", "v2": "t2"}, execucoes=1)

        assert [(m.vaga, m.variante) for m in medicoes] == [
            ("v1", "a_linha_de_base"), ("v1", "c_prompt_enxuto"), ("v2", "a_linha_de_base"), ("v2", "c_prompt_enxuto"),
        ]

    def test_tabela_compara_com_a_linha_de_base(self):
        variantes = [
            spike.Variante("a_linha_de_base", "a", lambda: AnalisadorFake(("Python", "Docker"))),
            spike.Variante("c_prompt_enxuto", "c", lambda: AnalisadorFake(("Python", "Go"))),
            spike.Variante("d_outro_modelo", "d", lambda: AnalisadorFake((), erro=RuntimeError("x"))),
        ]
        medicoes = spike.executar(variantes, {"v1": "t1"}, execucoes=1)

        tabela = spike.tabela_em_markdown(medicoes)

        assert "| v1 | c_prompt_enxuto |" in tabela
        assert "| Docker | Go |" in tabela
        assert "| v1 | d_outro_modelo | falhou: RuntimeError |" in tabela

    def test_prompt_enxuto_troca_o_prompt_de_sistema(self):
        recebidos = []

        class Cliente:
            def solicitar_json(self, prompt_sistema, prompt_usuario):
                recebidos.append(prompt_sistema)
                return {}

        spike.ClienteComPromptEnxuto(Cliente()).solicitar_json("longo", "usuario")

        assert recebidos == [spike.PROMPT_ENXUTO]

    def test_parametros_extras_chegam_ao_sdk(self):
        recebidos = {}

        class Responses:
            def create(self, **argumentos):
                recebidos.update(argumentos)

        class Sdk:
            responses = Responses()

        spike.SdkComParametros(Sdk(), {"reasoning": {"effort": "low"}}).responses.create(model="m")

        assert recebidos == {"model": "m", "reasoning": {"effort": "low"}}

    def test_sem_chave_nao_chama_a_ia_e_marca_como_pendente(self, capsys):
        codigo = spike.principal(["vaga.txt"], ambiente={})

        assert codigo == 0
        assert spike.PENDENTE in capsys.readouterr().out
