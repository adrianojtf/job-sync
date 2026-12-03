import logging
import time
from collections.abc import Callable, Sequence

import pytest

from jobsync.curriculo.domain.avaliacao_coerencia import (
    AvaliacaoSecao,
    DimensaoCoerencia,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
)
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.avaliador_coerencia_port import AvaliadorCoerenciaPort
from jobsync.curriculo.domain.competencias import CategoriaCompetencia
from jobsync.curriculo.domain.curriculo import SecaoCurriculo, TipoSecao
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import (
    AvaliacaoCoerenciaIndisponivel,
    AvaliarCoerenciaCurriculoAdaptado,
    AvaliarCoerenciaInputDto,
    PerfilDeOrigemNaoEncontrado,
)
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.domain import ResultadoDimensaoAvaliacao
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorSequencial

TEXTO_SECRETO_DO_RASCUNHO = "Conquista confidencial XYZ-123"


class PerfilDeOrigemFake(PerfilDeOrigemPort):
    def __init__(self, perfil: PerfilDeOrigem | None) -> None:
        self.perfil = perfil
        self.consultas: list[str] = []

    def buscar(self, perfil_identificador: str) -> PerfilDeOrigem | None:
        self.consultas.append(perfil_identificador)
        return self.perfil


class AvaliadorFake(AvaliadorCoerenciaPort):
    def __init__(self, score: int = 80, erro: Exception | None = None) -> None:
        self.score = score
        self.erro = erro
        self.chamadas: list[dict] = []

    def avaliar(self, secao, base, descricao_vaga, termos_pessoais=()):
        if self.erro is not None:
            raise self.erro
        self.chamadas.append(
            {"secao": secao, "base": base, "vaga": descricao_vaga, "termos": termos_pessoais}
        )
        sem_correspondencia = secao.tipo is TipoSecaoAvaliada.EXPERIENCIA and not base.strip()
        dimensoes = {
            dimensao: ResultadoDimensaoAvaliacao(score=self.score, nivel="ok", confianca=0.9)
            for dimensao in secao.dimensoes
            if not (sem_correspondencia and dimensao is DimensaoCoerencia.FIDELIDADE_PERFIL)
        }
        return AvaliacaoSecao(
            tipo=secao.tipo,
            rotulo=secao.rotulo,
            dimensoes=dimensoes,
            sem_correspondencia_no_perfil=sem_correspondencia,
        )


class ExecutorEspiao:
    def __init__(self) -> None:
        self.lotes: list[int] = []

    def executar_todas(self, tarefas: Sequence[Callable]):
        self.lotes.append(len(tarefas))
        return tuple(tarefa() for tarefa in tarefas)


def _perfil() -> PerfilDeOrigem:
    return PerfilDeOrigem(
        termos_pessoais=("Maria Silva", "maria@exemplo.com"),
        resumo_profissional="Desenvolvedora backend.",
        experiencias=(
            ExperienciaParaAvaliacao(
                descricao="Plataforma de pagamentos",
                cargo="Dev Python",
                empresa="Acme",
                periodo="2020 - 2022",
            ),
            ExperienciaParaAvaliacao(
                descricao="Pipeline de dados", cargo="Analista", empresa="Beta", periodo="2023 - Atual"
            ),
        ),
        tecnologias=("Python", "SQL"),
    )


def _rascunho(**ajustes) -> RascunhoCurriculoAdaptado:
    campos = {
        "nome_completo": "Maria Silva",
        "email": "maria@exemplo.com",
        "linkedin": "linkedin.com/in/maria",
        "secoes": (SecaoCurriculo(TipoSecao.PERFIL, "Resumo", "Backend com Python."),),
        "experiencias": (
            ExperienciaAdaptada(
                cargo="Dev Python",
                empresa="Acme",
                periodo="2020 - 2022",
                conquistas=(TEXTO_SECRETO_DO_RASCUNHO,),
            ),
            ExperienciaAdaptada(
                cargo="Analista", empresa="Beta", periodo="2023 - Atual", conquistas=("Pipelines estáveis",)
            ),
        ),
        "competencias": (CategoriaCompetencia("Linguagens", ("Python", "SQL")),),
    }
    return RascunhoCurriculoAdaptado(**{**campos, **ajustes})


def _entrada(**ajustes) -> AvaliarCoerenciaInputDto:
    campos = {
        "perfil_identificador": "perfil-1",
        "descricao_vaga": "Vaga de backend com Python.",
        "idioma_alvo": "pt",
        "rascunho": _rascunho(),
    }
    return AvaliarCoerenciaInputDto(**{**campos, **ajustes})


def _servico(
    avaliador: AvaliadorFake | None = None,
    perfil: PerfilDeOrigem | None = None,
    executor=None,
) -> tuple[AvaliarCoerenciaCurriculoAdaptado, AvaliadorFake, PerfilDeOrigemFake]:
    avaliador = avaliador or AvaliadorFake()
    perfis = PerfilDeOrigemFake(perfil if perfil is not None else _perfil())
    servico = AvaliarCoerenciaCurriculoAdaptado(
        avaliador=avaliador, perfis=perfis, executor=executor or ExecutorSequencial()
    )
    return servico, avaliador, perfis


class TestAvaliarCoerenciaCurriculoAdaptado:
    def test_avalia_resumo_cada_experiencia_competencias_e_o_rascunho_inteiro(self):
        servico, avaliador, _ = _servico()

        avaliacao = servico.executar(_entrada())

        assert [s.tipo for s in avaliacao.secoes] == [
            TipoSecaoAvaliada.RESUMO,
            TipoSecaoAvaliada.EXPERIENCIA,
            TipoSecaoAvaliada.EXPERIENCIA,
            TipoSecaoAvaliada.COMPETENCIAS,
            TipoSecaoAvaliada.RASCUNHO_INTEIRO,
        ]
        assert len(avaliador.chamadas) == 5

    def test_faz_n_mais_tres_chamadas_para_n_experiencias(self):
        experiencias = tuple(
            ExperienciaAdaptada(cargo=f"Cargo {i}", empresa=f"Empresa {i}", periodo="2020", conquistas=("x",))
            for i in range(4)
        )
        servico, avaliador, _ = _servico()

        servico.executar(_entrada(rascunho=_rascunho(experiencias=experiencias)))

        assert len(avaliador.chamadas) == 4 + 3

    def test_manda_todas_as_tarefas_ao_executor_de_uma_vez(self):
        executor = ExecutorEspiao()
        servico, _, _ = _servico(executor=executor)

        servico.executar(_entrada())

        assert executor.lotes == [5]

    def test_a_ordem_do_resultado_segue_a_das_secoes_mesmo_em_paralelo(self):
        class AvaliadorLentoNoInicio(AvaliadorFake):
            def avaliar(self, secao, base, descricao_vaga, termos_pessoais=()):
                if secao.tipo is TipoSecaoAvaliada.RESUMO:
                    time.sleep(0.05)
                return super().avaliar(secao, base, descricao_vaga, termos_pessoais)

        servico, _, _ = _servico(AvaliadorLentoNoInicio(), executor=ExecutorDeTarefasEmThreads(5))

        avaliacao = servico.executar(_entrada())

        assert avaliacao.secoes[0].tipo is TipoSecaoAvaliada.RESUMO
        assert avaliacao.secoes[-1].tipo is TipoSecaoAvaliada.RASCUNHO_INTEIRO

    def test_le_o_perfil_pelo_identificador_informado(self):
        servico, _, perfis = _servico()

        servico.executar(_entrada(perfil_identificador="perfil-42"))

        assert perfis.consultas == ["perfil-42"]

    def test_o_score_geral_e_a_media_dos_scores_das_secoes(self):
        servico, _, _ = _servico(AvaliadorFake(score=60))

        avaliacao = servico.executar(_entrada())

        assert avaliacao.score_geral == 60

    def test_cada_experiencia_usa_como_base_a_do_perfil_casada_por_empresa_e_periodo(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        experiencias = [c for c in avaliador.chamadas if c["secao"].tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert "Plataforma de pagamentos" in experiencias[0]["base"]
        assert "Pipeline de dados" in experiencias[1]["base"]

    def test_experiencia_sem_correspondencia_no_perfil_vai_com_base_vazia(self):
        experiencias = (
            ExperienciaAdaptada(cargo="Dev", empresa="Empresa Inventada", periodo="2010", conquistas=("x",)),
        )
        servico, avaliador, _ = _servico()

        avaliacao = servico.executar(_entrada(rascunho=_rascunho(experiencias=experiencias)))

        chamada = next(c for c in avaliador.chamadas if c["secao"].tipo is TipoSecaoAvaliada.EXPERIENCIA)
        experiencia = next(s for s in avaliacao.secoes if s.tipo is TipoSecaoAvaliada.EXPERIENCIA)
        assert chamada["base"] == ""
        assert experiencia.sem_correspondencia_no_perfil is True
        assert experiencia.sinalizada is True

    def test_resumo_e_competencias_usam_o_perfil_inteiro_como_base(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        por_tipo = {c["secao"].tipo: c for c in avaliador.chamadas if c["secao"].tipo is not TipoSecaoAvaliada.EXPERIENCIA}
        assert por_tipo[TipoSecaoAvaliada.RESUMO]["base"] == _perfil().texto_base
        assert por_tipo[TipoSecaoAvaliada.COMPETENCIAS]["base"] == _perfil().texto_base

    def test_o_rascunho_inteiro_nao_tem_base(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        assert avaliador.chamadas[-1]["secao"].tipo is TipoSecaoAvaliada.RASCUNHO_INTEIRO
        assert avaliador.chamadas[-1]["base"] == ""

    def test_o_texto_do_rascunho_inteiro_reune_as_secoes_sem_dados_de_contato(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        texto = avaliador.chamadas[-1]["secao"].texto
        assert "Backend com Python." in texto
        assert TEXTO_SECRETO_DO_RASCUNHO in texto
        assert "Python, SQL" in texto
        assert "linkedin.com/in/maria" not in texto
        assert "maria@exemplo.com" not in texto

    def test_o_texto_de_cada_secao_e_o_que_o_usuario_editou(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        por_tipo = {c["secao"].tipo: c["secao"].texto for c in avaliador.chamadas}
        assert por_tipo[TipoSecaoAvaliada.RESUMO] == "Backend com Python."
        assert por_tipo[TipoSecaoAvaliada.COMPETENCIAS] == "Linguagens: Python, SQL"
        experiencias = [c["secao"].texto for c in avaliador.chamadas if c["secao"].tipo is TipoSecaoAvaliada.EXPERIENCIA]
        assert TEXTO_SECRETO_DO_RASCUNHO in experiencias[0]

    def test_os_rotulos_identificam_a_secao_para_o_usuario(self):
        servico, _, _ = _servico()

        avaliacao = servico.executar(_entrada())

        assert [s.rotulo for s in avaliacao.secoes] == [
            "Resumo",
            "Experiência: Dev Python na Acme",
            "Experiência: Analista na Beta",
            "Competências",
            "Rascunho inteiro",
        ]

    def test_repassa_a_vaga_e_os_termos_pessoais_do_perfil_e_do_rascunho(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada())

        chamada = avaliador.chamadas[0]
        assert chamada["vaga"] == "Vaga de backend com Python."
        assert chamada["termos"] == ("Maria Silva", "maria@exemplo.com", "linkedin.com/in/maria")

    def test_os_termos_pessoais_nao_repetem_nem_trazem_vazios(self):
        servico, avaliador, _ = _servico()

        servico.executar(_entrada(rascunho=_rascunho(linkedin="")))

        assert avaliador.chamadas[0]["termos"] == ("Maria Silva", "maria@exemplo.com")

    def test_omite_o_resumo_quando_o_rascunho_nao_tem(self):
        servico, avaliador, _ = _servico()

        avaliacao = servico.executar(_entrada(rascunho=_rascunho(secoes=())))

        assert TipoSecaoAvaliada.RESUMO not in [s.tipo for s in avaliacao.secoes]
        assert len(avaliador.chamadas) == 4

    def test_omite_as_competencias_quando_o_rascunho_nao_tem(self):
        servico, _, _ = _servico()

        avaliacao = servico.executar(_entrada(rascunho=_rascunho(competencias=None)))

        assert TipoSecaoAvaliada.COMPETENCIAS not in [s.tipo for s in avaliacao.secoes]

    def test_usa_a_secao_de_tecnologias_em_texto_como_competencias(self):
        secoes = (
            SecaoCurriculo(TipoSecao.PERFIL, "Resumo", "Backend com Python."),
            SecaoCurriculo(TipoSecao.TECNOLOGIAS, "Tecnologias", "Python, Go"),
        )
        servico, avaliador, _ = _servico()

        servico.executar(_entrada(rascunho=_rascunho(secoes=secoes, competencias=None)))

        competencias = next(c for c in avaliador.chamadas if c["secao"].tipo is TipoSecaoAvaliada.COMPETENCIAS)
        assert competencias["secao"].texto == "Python, Go"

    def test_rascunho_sem_experiencias_estruturadas_nao_e_avaliado(self):
        rascunho = _rascunho(
            experiencias=None,
            secoes=(
                SecaoCurriculo(TipoSecao.PERFIL, "Resumo", "Resumo."),
                SecaoCurriculo(TipoSecao.EXPERIENCIAS, "Experiências", "Texto livre de PDF."),
            ),
            competencias=None,
        )
        servico, avaliador, _ = _servico()

        with pytest.raises(ValueError, match="experiências estruturadas"):
            servico.executar(_entrada(rascunho=rascunho))

        assert avaliador.chamadas == []

    def test_rascunho_com_lista_vazia_de_experiencias_avalia_as_outras_secoes(self):
        servico, avaliador, _ = _servico()

        avaliacao = servico.executar(_entrada(rascunho=_rascunho(experiencias=())))

        assert [s.tipo for s in avaliacao.secoes] == [
            TipoSecaoAvaliada.RESUMO,
            TipoSecaoAvaliada.COMPETENCIAS,
            TipoSecaoAvaliada.RASCUNHO_INTEIRO,
        ]
        assert len(avaliador.chamadas) == 3

    def test_perfil_inexistente_levanta_perfil_nao_encontrado(self):
        servico = AvaliarCoerenciaCurriculoAdaptado(
            avaliador=AvaliadorFake(), perfis=PerfilDeOrigemFake(None), executor=ExecutorSequencial()
        )

        with pytest.raises(PerfilDeOrigemNaoEncontrado):
            servico.executar(_entrada())

    def test_perfil_sem_conteudo_para_servir_de_base_e_erro_de_validacao(self):
        vazio = PerfilDeOrigem(
            termos_pessoais=("Maria",), resumo_profissional="", experiencias=(), tecnologias=()
        )
        servico, avaliador, _ = _servico(perfil=vazio)

        with pytest.raises(ValueError, match="perfil"):
            servico.executar(_entrada())

        assert avaliador.chamadas == []

    @pytest.mark.parametrize("identificador", ["", "   "])
    def test_identificador_do_perfil_em_branco_e_erro_de_validacao(self, identificador):
        servico, _, perfis = _servico()

        with pytest.raises(ValueError, match="perfil"):
            servico.executar(_entrada(perfil_identificador=identificador))

        assert perfis.consultas == []

    @pytest.mark.parametrize("vaga", ["", "  \n"])
    def test_vaga_em_branco_e_erro_de_validacao(self, vaga):
        servico, avaliador, _ = _servico()

        with pytest.raises(ValueError, match="vaga"):
            servico.executar(_entrada(descricao_vaga=vaga))

        assert avaliador.chamadas == []

    def test_idioma_nao_suportado_e_erro_de_validacao(self):
        servico, _, _ = _servico()

        with pytest.raises(ValueError, match="idioma"):
            servico.executar(_entrada(idioma_alvo="fr"))

    @pytest.mark.parametrize("erro", [RuntimeError("Falha ao consultar o Jev."), ValueError("Resposta inválida.")])
    def test_falha_do_avaliador_vira_indisponibilidade_sem_resultado_parcial(self, erro):
        servico, _, _ = _servico(AvaliadorFake(erro=erro))

        with pytest.raises(AvaliacaoCoerenciaIndisponivel) as capturado:
            servico.executar(_entrada())

        assert capturado.value.__cause__ is erro

    def test_falha_em_uma_so_secao_derruba_a_avaliacao_inteira(self):
        class AvaliadorQueFalhaNaTerceira(AvaliadorFake):
            def avaliar(self, secao, base, descricao_vaga, termos_pessoais=()):
                if len(self.chamadas) == 2:
                    raise RuntimeError("Falha ao consultar o Jev.")
                return super().avaliar(secao, base, descricao_vaga, termos_pessoais)

        servico, _, _ = _servico(AvaliadorQueFalhaNaTerceira())

        with pytest.raises(AvaliacaoCoerenciaIndisponivel):
            servico.executar(_entrada())

    def test_nao_registra_texto_do_curriculo_nos_logs(self, caplog):
        servico, _, _ = _servico()

        with caplog.at_level(logging.DEBUG):
            servico.executar(_entrada())

        assert TEXTO_SECRETO_DO_RASCUNHO not in caplog.text
        assert "Maria" not in caplog.text
        assert "maria@exemplo.com" not in caplog.text
        assert "Vaga de backend" not in caplog.text

    def test_mede_o_total_e_cada_secao(self, caplog):
        servico, _, _ = _servico()

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            servico.executar(_entrada())

        mensagens = [registro.getMessage() for registro in caplog.records]
        assert any("etapa=avaliar_coerencia_curriculo" in m and "secoes=5" in m for m in mensagens)
        por_secao = [m for m in mensagens if "etapa=avaliar_secao_coerencia" in m]
        assert len(por_secao) == 5
        assert any("tipo=experiencia" in m for m in por_secao)

    def test_registra_o_resumo_da_avaliacao_com_numeros(self, caplog):
        servico, _, _ = _servico(AvaliadorFake(score=50))

        with caplog.at_level(logging.INFO):
            servico.executar(_entrada())

        assert any(
            "secoes=5" in m and "score_geral=50" in m and "sinalizadas=5" in m and "status=ok" in m
            for m in (r.getMessage() for r in caplog.records)
        )

    def test_avisa_no_log_quando_o_provedor_esta_indisponivel(self, caplog):
        servico, _, _ = _servico(AvaliadorFake(erro=RuntimeError("Falha com texto Conquista confidencial")))

        with caplog.at_level(logging.WARNING), pytest.raises(AvaliacaoCoerenciaIndisponivel):
            servico.executar(_entrada())

        avisos = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert avisos
        assert "Conquista confidencial" not in caplog.text
        assert any("RuntimeError" in r.getMessage() for r in avisos)
