import importlib.util
import json
import sys
from pathlib import Path

import pytest

from jobsync.curriculo.domain.avaliacao_coerencia import SecaoParaAvaliacao, TipoSecaoAvaliada
from jobsync.shared_kernel.domain import ResultadoDimensaoAvaliacao
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorSequencial

_CAMINHO = next(
    caminho
    for pai in Path(__file__).resolve().parents
    for caminho in pai.glob("sdd/specs/**/job-0052-*/spike/spike_coerencia_jev.py")
)
_especificacao = importlib.util.spec_from_file_location("spike_coerencia_jev", _CAMINHO)
spike = importlib.util.module_from_spec(_especificacao)
sys.modules["spike_coerencia_jev"] = spike
_especificacao.loader.exec_module(spike)


def _entrada(experiencias: int = 2) -> dict:
    def bloco(prefixo: str) -> dict:
        return {
            "resumo": f"{prefixo} resumo de Maria Silva, maria@exemplo.com",
            "experiencias": [
                {
                    "cargo": f"Cargo {indice}",
                    "empresa": f"Empresa {indice}",
                    "periodo": f"20{10 + indice} - 20{11 + indice}",
                    "texto": f"{prefixo} experiência {indice}",
                }
                for indice in range(experiencias)
            ],
            "competencias": f"{prefixo}: Python, SQL",
        }

    return {
        "vaga": "Vaga de backend Python",
        "termos_pessoais": ["Maria Silva"],
        "perfil": bloco("perfil"),
        "rascunho": bloco("rascunho"),
    }


class RespostaFake:
    def __init__(self, score: int, confianca: float = 0.9) -> None:
        self._resultado = ResultadoDimensaoAvaliacao(score=score, nivel="ok", confianca=confianca)

    def normalizar(self) -> ResultadoDimensaoAvaliacao:
        return self._resultado


class ClienteJevFake:
    def __init__(self, score: int = 80, erro: Exception | None = None) -> None:
        self.score = score
        self.erro = erro
        self.estados: list = []
        self.perguntas: list = []

    def avaliar_scores(self, estado, perguntas):
        if self.erro is not None:
            raise self.erro
        self.estados.append(estado)
        self.perguntas.append(tuple(perguntas))
        return {nome: RespostaFake(self.score) for nome in perguntas}


class RelogioFake:
    def __init__(self, passos: list[float]) -> None:
        self._valores = iter(passos)

    def __call__(self) -> float:
        return next(self._valores)


class TestPercentil:
    def test_usa_o_metodo_do_posto_mais_proximo(self):
        valores = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]

        assert spike.percentil(valores, 50) == 50
        assert spike.percentil(valores, 95) == 100

    def test_nao_depende_da_ordem_de_entrada(self):
        assert spike.percentil([30, 10, 20], 50) == 20

    def test_com_uma_amostra_todos_os_percentis_sao_ela(self):
        assert spike.percentil([7.5], 95) == 7.5

    def test_com_tres_amostras_o_p95_e_o_maior(self):
        assert spike.percentil([1, 2, 9], 95) == 9

    def test_sem_amostras_levanta_erro(self):
        with pytest.raises(ValueError, match="amostra"):
            spike.percentil([], 50)

    @pytest.mark.parametrize("percentual", [-1, 101])
    def test_percentual_fora_de_zero_a_cem_levanta_erro(self, percentual):
        with pytest.raises(ValueError, match="percentual"):
            spike.percentil([1, 2], percentual)


class TestResumir:
    def test_resume_p50_p95_maximo_e_quantidade(self):
        estatisticas = spike.resumir([4.0, 2.0, 10.0, 6.0])

        assert estatisticas.execucoes == 4
        assert estatisticas.p50 == 4.0
        assert estatisticas.p95 == 10.0
        assert estatisticas.maximo == 10.0


class TestMontarSecoes:
    def test_monta_resumo_experiencias_competencias_e_rascunho_inteiro(self):
        secoes = spike.montar_secoes(_entrada(experiencias=3), experiencias=3)

        assert [s.secao.tipo for s in secoes] == [
            TipoSecaoAvaliada.RESUMO,
            TipoSecaoAvaliada.EXPERIENCIA,
            TipoSecaoAvaliada.EXPERIENCIA,
            TipoSecaoAvaliada.EXPERIENCIA,
            TipoSecaoAvaliada.COMPETENCIAS,
            TipoSecaoAvaliada.RASCUNHO_INTEIRO,
        ]

    def test_a_base_de_cada_experiencia_e_a_do_perfil_na_mesma_posicao(self):
        secoes = spike.montar_secoes(_entrada(experiencias=2), experiencias=2)

        experiencias = [s for s in secoes if s.secao.tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert "perfil experiência 1" in experiencias[1].base
        assert "rascunho experiência 1" in experiencias[1].secao.texto

    def test_repete_as_experiencias_para_chegar_a_quantidade_pedida(self):
        secoes = spike.montar_secoes(_entrada(experiencias=2), experiencias=6)

        experiencias = [s for s in secoes if s.secao.tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert len(experiencias) == 6
        assert "rascunho experiência 0" in experiencias[2].secao.texto

    def test_usa_so_as_primeiras_quando_pedem_menos_do_que_ha(self):
        secoes = spike.montar_secoes(_entrada(experiencias=4), experiencias=2)

        experiencias = [s for s in secoes if s.secao.tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert len(experiencias) == 2

    def test_o_rascunho_inteiro_reune_todas_as_secoes_do_rascunho(self):
        secoes = spike.montar_secoes(_entrada(experiencias=2), experiencias=2)

        inteiro = secoes[-1].secao.texto
        assert "rascunho resumo" in inteiro
        assert "rascunho experiência 1" in inteiro
        assert "rascunho: Python, SQL" in inteiro

    def test_o_rascunho_inteiro_nao_tem_base(self):
        secoes = spike.montar_secoes(_entrada(), experiencias=2)

        assert secoes[-1].base == ""

    def test_afirmacao_inventada_entra_so_na_primeira_experiencia(self):
        secoes = spike.montar_secoes(_entrada(experiencias=2), experiencias=2, inventar_afirmacao=True)

        experiencias = [s for s in secoes if s.secao.tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert spike.AFIRMACAO_INVENTADA in experiencias[0].secao.texto
        assert spike.AFIRMACAO_INVENTADA not in experiencias[1].secao.texto

    def test_sem_experiencias_no_rascunho_levanta_erro(self):
        entrada = _entrada()
        entrada["rascunho"]["experiencias"] = []

        with pytest.raises(ValueError, match="experiência"):
            spike.montar_secoes(entrada, experiencias=3)


class TestAvaliarSecao:
    def _secao(self, tipo: TipoSecaoAvaliada = TipoSecaoAvaliada.EXPERIENCIA):
        return spike.SecaoMedida(
            secao=SecaoParaAvaliacao(tipo=tipo, rotulo="Seção", texto="Texto de Maria Silva"),
            base="Base de maria@exemplo.com",
        )

    def test_pergunta_so_as_dimensoes_do_tipo_da_secao(self):
        cliente = ClienteJevFake()

        spike.avaliar_secao(cliente, self._secao(TipoSecaoAvaliada.EXPERIENCIA), "vaga", ("Maria Silva",))

        assert set(cliente.perguntas[0]) == {
            "fidelidade_perfil",
            "plausibilidade_conquistas",
            "aderencia_vaga",
        }

    def test_devolve_o_score_de_cada_dimensao(self):
        cliente = ClienteJevFake(score=73)

        chamada = spike.avaliar_secao(
            cliente, self._secao(TipoSecaoAvaliada.RESUMO), "vaga", ("Maria Silva",)
        )

        assert chamada.tipo is TipoSecaoAvaliada.RESUMO
        assert chamada.scores == {"fidelidade_perfil": 73, "aderencia_vaga": 73}

    def test_mede_o_tempo_da_chamada(self):
        chamada = spike.avaliar_secao(
            ClienteJevFake(),
            self._secao(),
            "vaga",
            ("Maria Silva",),
            relogio=RelogioFake([10.0, 12.5]),
        )

        assert chamada.tempo_s == 2.5

    def test_anonimiza_o_texto_e_a_base_enviados(self):
        cliente = ClienteJevFake()

        spike.avaliar_secao(cliente, self._secao(), "vaga", ("Maria Silva",))

        enviado = json.dumps(cliente.estados[0], ensure_ascii=False)
        assert "Maria Silva" not in enviado
        assert "maria@exemplo.com" not in enviado

    def test_sem_base_nao_envia_o_campo_da_base(self):
        cliente = ClienteJevFake()
        medida = spike.SecaoMedida(
            secao=SecaoParaAvaliacao(
                tipo=TipoSecaoAvaliada.RASCUNHO_INTEIRO, rotulo="Rascunho inteiro", texto="Texto"
            ),
            base="",
        )

        spike.avaliar_secao(cliente, medida, "vaga", ("Maria Silva",))

        assert "base_do_perfil" not in cliente.estados[0]

    def test_propaga_a_falha_do_cliente(self):
        with pytest.raises(RuntimeError):
            spike.avaliar_secao(
                ClienteJevFake(erro=RuntimeError("Falha")), self._secao(), "vaga", ("Maria Silva",)
            )


class TestExecutarAvaliacao:
    def test_avalia_todas_as_secoes_e_mede_o_total(self):
        cliente = ClienteJevFake()
        secoes = spike.montar_secoes(_entrada(experiencias=2), experiencias=2)
        passos = [0.0] + [valor for _ in secoes for valor in (0.0, 1.0)] + [7.0]

        execucao = spike.executar_avaliacao(
            cliente,
            ExecutorSequencial(),
            secoes,
            "vaga",
            ("Maria Silva",),
            relogio=RelogioFake(passos),
        )

        assert len(execucao.chamadas) == 5
        assert execucao.total_s == 7.0
        assert [c.tipo for c in execucao.chamadas][-1] is TipoSecaoAvaliada.RASCUNHO_INTEIRO


class TestMedir:
    def test_repete_a_avaliacao_pelo_numero_de_execucoes(self):
        cliente = ClienteJevFake()

        execucoes = spike.medir(
            cliente, ExecutorSequencial(), _entrada(experiencias=2), experiencias=2, execucoes=3
        )

        assert len(execucoes) == 3
        assert len(cliente.estados) == 3 * 5


class TestTabelas:
    def _execucao(self, total_s: float, tempos: tuple[float, ...], score: int):
        chamadas = tuple(
            spike.ChamadaMedida(
                tipo=TipoSecaoAvaliada.EXPERIENCIA, tempo_s=tempo, scores={"aderencia_vaga": score}
            )
            for tempo in tempos
        )
        return spike.Execucao(total_s=total_s, chamadas=chamadas)

    def test_a_tabela_de_latencia_mostra_p50_e_p95_por_quantidade_de_experiencias(self):
        resultados = {
            3: [self._execucao(8.0, (2.0, 3.0), 80), self._execucao(10.0, (2.0, 4.0), 80)],
            6: [self._execucao(14.0, (3.0, 5.0), 80), self._execucao(16.0, (3.0, 6.0), 80)],
        }

        tabela = spike.tabela_de_latencia(resultados, meta_p95_s=15.0)

        assert "| 3 |" in tabela
        assert "| 6 |" in tabela
        assert "dentro da meta" in tabela
        assert "acima da meta" in tabela

    def test_a_tabela_de_scores_compara_o_rascunho_fiel_com_o_inventado(self):
        fiel = self._execucao(5.0, (1.0,), 90)
        inventado = self._execucao(5.0, (1.0,), 20)

        tabela = spike.tabela_de_scores(fiel, inventado)

        assert "aderencia_vaga" in tabela
        assert "90" in tabela
        assert "20" in tabela

    def test_a_tabela_de_scores_nunca_traz_texto_do_curriculo(self):
        fiel = self._execucao(5.0, (1.0,), 90)

        tabela = spike.tabela_de_scores(fiel, fiel)

        assert "Maria" not in tabela


class TestPrincipal:
    def test_sem_chave_do_jev_avisa_que_a_execucao_esta_pendente(self, tmp_path, capsys):
        arquivo = tmp_path / "entrada.json"
        arquivo.write_text(json.dumps(_entrada()), encoding="utf-8")

        codigo = spike.principal([str(arquivo)], ambiente={})

        assert codigo == 0
        assert spike.PENDENTE in capsys.readouterr().out

    def test_sem_chave_nao_chama_o_jev(self, tmp_path):
        arquivo = tmp_path / "entrada.json"
        arquivo.write_text(json.dumps(_entrada()), encoding="utf-8")
        chamadas = []

        spike.principal([str(arquivo)], ambiente={}, criar_cliente=lambda: chamadas.append(1))

        assert chamadas == []

    def test_com_chave_imprime_latencia_e_scores_sem_texto_do_curriculo(self, tmp_path, capsys):
        arquivo = tmp_path / "entrada.json"
        arquivo.write_text(json.dumps(_entrada(experiencias=2)), encoding="utf-8")

        codigo = spike.principal(
            [str(arquivo), "--execucoes", "2", "--experiencias", "2", "3"],
            ambiente={"TYPESAFE_API_KEY": "chave-de-teste"},
            criar_cliente=ClienteJevFake,
            executor=ExecutorSequencial(),
        )

        saida = capsys.readouterr().out
        assert codigo == 0
        assert "p95" in saida
        assert "fidelidade_perfil" in saida
        assert "rascunho experiência" not in saida
        assert "Maria Silva" not in saida
