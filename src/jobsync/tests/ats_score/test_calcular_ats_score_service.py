"""Testes do Domain Service CalcularAtsScore."""

from datetime import date

import pytest

from jobsync.curriculo import Curriculo, SecaoCurriculo, TipoSecao
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
    VersaoExigida,
)
from jobsync.ats_score.domain.avaliacao_requisito import SituacaoRequisito
from jobsync.ats_score.domain.calcular_ats_score_service import CalcularAtsScore
from jobsync.ats_score.domain.avaliador_de_evidencia_port import (
    AvaliadorDeEvidenciaPort,
    RespostaDeEvidencia,
)
from jobsync.ats_score.domain.calculador_de_nota import FaixaDaNota
from jobsync.vaga import ProfundidadeExigida


def _requisito(nome: str, tipo: TipoRequisitoTecnico = TipoRequisitoTecnico.EXPLICITO) -> RequisitoTecnico:
    return RequisitoTecnico(
        nome=nome,
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=tipo,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
    )


def _curriculo(conteudo_tecnologias: str) -> Curriculo:
    return Curriculo(
        nome_completo="Fulano de Tal",
        email="fulano@example.com",
        linkedin="linkedin.com/in/fulano",
        secoes=(
            SecaoCurriculo(tipo=TipoSecao.TECNOLOGIAS, titulo="Tecnologias", conteudo=conteudo_tecnologias),
        ),
    )


class TestCalcularAtsScore:
    def test_cobertura_total_gera_nota_100_sem_faltantes(self):
        analise = AnaliseVaga(
            requisitos=(_requisito("Python"), _requisito("Docker")),
            ambiguidade=(),
            texto_original="vaga",
        )
        curriculo = _curriculo("Python, Docker, AWS")

        resultado = CalcularAtsScore().executar(curriculo, analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

    def test_cobertura_parcial_gera_nota_proporcional_e_faltantes_corretos(self):
        docker = _requisito("Docker")
        analise = AnaliseVaga(
            requisitos=(_requisito("Python"), docker),
            ambiguidade=(),
            texto_original="vaga",
        )
        curriculo = _curriculo("Python e AWS")

        resultado = CalcularAtsScore().executar(curriculo, analise)

        assert resultado.nota == 50
        assert resultado.requisitos_faltantes == (docker,)

    def test_sem_requisitos_explicitos_a_analise_e_inconclusiva_e_sem_nota(self):
        analise = AnaliseVaga(
            requisitos=(_requisito("Django", tipo=TipoRequisitoTecnico.IMPLICITO),),
            ambiguidade=(),
            texto_original="vaga",
        )
        curriculo = _curriculo("Python")

        resultado = CalcularAtsScore().executar(curriculo, analise)

        assert resultado.inconclusiva is True
        assert resultado.nota is None
        assert resultado.requisitos_faltantes == ()

    def test_sem_nenhum_requisito_a_analise_e_inconclusiva(self):
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Python"), analise)

        assert resultado.inconclusiva is True
        assert resultado.nota is None

    def test_comparacao_de_nomes_e_case_insensitive(self):
        analise = AnaliseVaga(
            requisitos=(_requisito("Python"),),
            ambiguidade=(),
            texto_original="vaga",
        )
        curriculo = _curriculo("python e django")

        resultado = CalcularAtsScore().executar(curriculo, analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

    def test_palavra_contida_em_outra_nao_cobre_o_requisito(self):
        analise = AnaliseVaga(requisitos=(_requisito("Java"),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("JavaScript e TypeScript"), analise)

        assert resultado.nota == 0
        assert [r.nome for r in resultado.requisitos_faltantes] == ["Java"]

    def test_sinonimo_cobre_o_requisito(self):
        analise = AnaliseVaga(requisitos=(_requisito("REST APIs"),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("RESTful APIs"), analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

    def test_grupo_de_alternativas_pesa_uma_vez_e_um_membro_basta(self):
        analise = AnaliseVaga(
            requisitos=(
                _requisito("Java"),
                RequisitoTecnico(
                    "Terraform", CategoriaRequisitoTecnico.FERRAMENTA, TipoRequisitoTecnico.EXPLICITO,
                    OrigemRequisitoTecnico.DESCRICAO_VAGA, grupo="iac",
                ),
                RequisitoTecnico(
                    "CloudFormation", CategoriaRequisitoTecnico.FERRAMENTA, TipoRequisitoTecnico.EXPLICITO,
                    OrigemRequisitoTecnico.DESCRICAO_VAGA, grupo="iac",
                ),
            ),
            ambiguidade=(),
            texto_original="vaga",
        )

        resultado = CalcularAtsScore().executar(_curriculo("Java, Terraform"), analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

    def test_grupo_sem_membro_no_curriculo_conta_como_uma_ausencia_so(self):
        grupo = dict(grupo="iac")
        analise = AnaliseVaga(
            requisitos=(
                _requisito("Java"),
                RequisitoTecnico("Terraform", CategoriaRequisitoTecnico.FERRAMENTA, TipoRequisitoTecnico.EXPLICITO, OrigemRequisitoTecnico.DESCRICAO_VAGA, **grupo),
                RequisitoTecnico("CloudFormation", CategoriaRequisitoTecnico.FERRAMENTA, TipoRequisitoTecnico.EXPLICITO, OrigemRequisitoTecnico.DESCRICAO_VAGA, **grupo),
            ),
            ambiguidade=(),
            texto_original="vaga",
        )

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.nota == 50

    def test_experiencia_adjacente_vale_parte_do_requisito(self):
        analise = AnaliseVaga(requisitos=(_requisito("DDD"),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Clean Architecture"), analise)

        assert resultado.nota == 70
        assert resultado.requisitos_faltantes == ()

    def test_versao_nao_especificada_vale_parte_do_requisito(self):
        requisito = RequisitoTecnico(
            "java", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, versao=VersaoExigida("25"),
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java 21"), analise)

        assert resultado.nota == 50
        assert resultado.requisitos_faltantes == ()

    def test_idioma_e_soft_skill_ficam_fora_da_nota(self):
        analise = AnaliseVaga(
            requisitos=(
                _requisito("Java"),
                RequisitoTecnico("ingles", CategoriaRequisitoTecnico.IDIOMA, TipoRequisitoTecnico.EXPLICITO, OrigemRequisitoTecnico.DESCRICAO_VAGA),
                RequisitoTecnico("comunicacao", CategoriaRequisitoTecnico.SOFT_SKILL, TipoRequisitoTecnico.EXPLICITO, OrigemRequisitoTecnico.DESCRICAO_VAGA),
            ),
            ambiguidade=(),
            texto_original="vaga",
        )

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

    def test_requisito_de_contexto_nao_entra_na_nota(self):
        contexto = RequisitoTecnico(
            "kafka", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, importancia=ImportanciaRequisito.CONTEXTO,
        )
        analise = AnaliseVaga(requisitos=(_requisito("Java"), contexto), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.nota == 100

    def test_o_resultado_traz_a_situacao_de_cada_requisito(self):
        analise = AnaliseVaga(
            requisitos=(_requisito("Java"), _requisito("Kafka")), ambiguidade=(), texto_original="vaga"
        )

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert [(a.requisito.nome, a.situacao) for a in resultado.avaliacoes] == [
            ("Java", SituacaoRequisito.APENAS_CITADO),
            ("Kafka", SituacaoRequisito.AUSENTE),
        ]

    def test_o_curriculo_inteiro_entra_na_comparacao_nao_so_uma_secao(self):
        curriculo = Curriculo(
            nome_completo="Fulano", email="f@e.com", linkedin="",
            secoes=(
                SecaoCurriculo(tipo=TipoSecao.TECNOLOGIAS, titulo="Tecnologias", conteudo="Python"),
                SecaoCurriculo(tipo=TipoSecao.PERFIL, titulo="Perfil", conteudo="Backend com Kafka"),
            ),
        )
        analise = AnaliseVaga(requisitos=(_requisito("Kafka"),), ambiguidade=(), texto_original="vaga")

        assert CalcularAtsScore().executar(curriculo, analise).nota == 100

    def test_o_resultado_traz_a_faixa_da_nota(self):
        analise = AnaliseVaga(requisitos=(_requisito("Java"),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.faixa == FaixaDaNota.ALTA

    def test_obrigatorio_ausente_limita_a_nota_pela_importancia(self):
        obrigatorios = tuple(
            RequisitoTecnico(
                nome, CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
                OrigemRequisitoTecnico.DESCRICAO_VAGA, importancia=ImportanciaRequisito.OBRIGATORIO,
                importancia_incerta=False,
            )
            for nome in ("Java", "Spring Boot", "Postgres", "Kafka")
        )
        analise = AnaliseVaga(requisitos=obrigatorios, ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java, Spring Boot, PostgreSQL"), analise)

        assert resultado.nota == 69
        assert [r.nome for r in resultado.requisitos_faltantes] == ["Kafka"]

    def test_anos_de_experiencia_abaixo_do_exigido_dao_cobertura_parcial(self):
        requisito = RequisitoTecnico(
            "java", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, anos_minimos=8,
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")
        curriculo = _curriculo("Java\nAcme Jan 2020 - Dec 2024\nSoftware Engineer")

        resultado = CalcularAtsScore(hoje=lambda: date(2026, 11, 30)).executar(curriculo, analise)

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.PARCIAL
        assert resultado.anos_calculados == 4.9
        assert resultado.requisitos_faltantes == ()

    def test_anos_suficientes_mantem_a_cobertura(self):
        requisito = RequisitoTecnico(
            "java", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, anos_minimos=5,
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")
        curriculo = _curriculo("Java\nAcme Jan 2018 - Dec 2024\nSoftware Engineer")

        resultado = CalcularAtsScore(hoje=lambda: date(2026, 11, 30)).executar(curriculo, analise)

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.APENAS_CITADO
        assert resultado.nota == 100

    def test_sem_periodos_no_curriculo_os_anos_nao_alteram_a_cobertura_e_geram_alerta(self):
        requisito = RequisitoTecnico(
            "java", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, anos_minimos=5,
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.APENAS_CITADO
        assert resultado.anos_calculados is None
        assert [a.tipo for a in resultado.alertas] == ["ANOS_NAO_CALCULAVEIS"]

    def test_idioma_implicito_nao_comprovado_vira_alerta(self):
        ingles = RequisitoTecnico(
            "ingles", CategoriaRequisitoTecnico.IDIOMA, TipoRequisitoTecnico.IMPLICITO,
            OrigemRequisitoTecnico.INTERPRETACAO,
        )
        analise = AnaliseVaga(requisitos=(_requisito("Java"), ingles), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo("Java"), analise)

        assert resultado.nota == 100
        assert [(a.tipo, a.requisito) for a in resultado.alertas] == [("IDIOMA_NAO_COMPROVADO", "ingles")]


class AvaliadorDeEvidenciaFake(AvaliadorDeEvidenciaPort):
    def __init__(self, comprova=0.9, nivel_de_uso=3, erro=None):
        self.comprova = comprova
        self.nivel_de_uso = nivel_de_uso
        self.erro = erro
        self.pedidos = None

    def avaliar(self, pedidos):
        self.pedidos = tuple(pedidos)
        if self.erro is not None:
            raise self.erro
        return tuple(RespostaDeEvidencia(p.indice, self.comprova, self.nivel_de_uso) for p in pedidos)


def _descritivo(nome="desenvolvimento assincrono de mensagens", **campos):
    return RequisitoTecnico(
        nome, CategoriaRequisitoTecnico.HABILIDADE, TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA, descritivo=True, **campos,
    )


def _curriculo_com(conteudo, nome="Fulano de Tal"):
    return Curriculo(
        nome_completo=nome, email="fulano@example.com", linkedin="linkedin.com/in/fulano",
        secoes=(SecaoCurriculo(tipo=TipoSecao.EXPERIENCIAS, titulo="Experiências", conteudo=conteudo),),
    )


CONTEUDO = "Configurei filas RabbitMQ para processamento assincrono de registros de chamadas."


class TestCalcularAtsScoreComEvidencia:
    def test_requisito_descritivo_com_evidencia_forte_fica_coberto_com_o_trecho_de_apoio(self):
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake(comprova=0.9)

        resultado = CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(_curriculo_com(CONTEUDO), analise)

        avaliacao = resultado.avaliacoes[0]
        assert avaliacao.situacao == SituacaoRequisito.COBERTO_COM_EVIDENCIA
        assert avaliacao.trecho_de_apoio == CONTEUDO
        assert resultado.nota == 100

    def test_resposta_intermediaria_fica_incerta_para_confirmar(self):
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore(avaliador_de_evidencia=AvaliadorDeEvidenciaFake(comprova=0.5)).executar(
            _curriculo_com(CONTEUDO), analise
        )

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.INCERTO
        assert resultado.avaliacoes[0].trecho_de_apoio is None
        assert resultado.requisitos_faltantes == ()

    def test_resposta_negativa_deixa_o_requisito_ausente(self):
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore(avaliador_de_evidencia=AvaliadorDeEvidenciaFake(comprova=0.1)).executar(
            _curriculo_com(CONTEUDO), analise
        )

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.AUSENTE
        assert [r.nome for r in resultado.requisitos_faltantes] == ["desenvolvimento assincrono de mensagens"]

    @pytest.mark.parametrize(
        ("nivel", "esperada"),
        [(3, SituacaoRequisito.COBERTO_COM_EVIDENCIA), (2, SituacaoRequisito.COBERTO_COM_EVIDENCIA), (1, SituacaoRequisito.PARCIAL), (0, SituacaoRequisito.PARCIAL)],
    )
    def test_profundidade_solida_exige_uso_comprovado_alem_da_citacao(self, nivel, esperada):
        requisito = RequisitoTecnico(
            "Kafka", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, profundidade=ProfundidadeExigida.SOLIDO,
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake(comprova=0.9, nivel_de_uso=nivel)

        resultado = CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(
            _curriculo_com("Skills: Kafka\nUsei Kafka em producao."), analise
        )

        assert resultado.avaliacoes[0].situacao == esperada

    def test_profundidade_de_nocoes_dispensa_a_consulta(self):
        requisito = RequisitoTecnico(
            "Kafka", CategoriaRequisitoTecnico.TECNOLOGIA, TipoRequisitoTecnico.EXPLICITO,
            OrigemRequisitoTecnico.DESCRICAO_VAGA, profundidade=ProfundidadeExigida.NOCOES,
        )
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake()

        resultado = CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(_curriculo_com("Skills: Kafka"), analise)

        assert avaliador.pedidos is None
        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.APENAS_CITADO

    def test_requisito_nominal_ja_coberto_nao_consulta_o_avaliador(self):
        analise = AnaliseVaga(requisitos=(_requisito("Java"),), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake()

        CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(_curriculo("Java"), analise)

        assert avaliador.pedidos is None

    def test_os_trechos_enviados_nao_levam_dados_pessoais(self):
        conteudo = (
            "Contato: joao.silva@exemplo.com (48) 99999-9999 linkedin.com/in/joao-silva\n"
            "Joao da Silva configurou filas RabbitMQ para processamento assincrono de mensagens."
        )
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake()

        CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(
            _curriculo_com(conteudo, nome="Joao da Silva"), analise
        )

        enviado = " ".join(trecho for pedido in avaliador.pedidos for trecho in pedido.trechos)
        assert "joao.silva@exemplo.com" not in enviado
        assert "99999-9999" not in enviado
        assert "linkedin.com" not in enviado
        assert "Joao" not in enviado and "Silva" not in enviado
        assert "RabbitMQ" in enviado

    def test_o_trecho_de_apoio_mostrado_ao_usuario_e_o_original(self):
        conteudo = "Joao da Silva configurou filas RabbitMQ para processamento assincrono de mensagens."
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore(avaliador_de_evidencia=AvaliadorDeEvidenciaFake()).executar(
            _curriculo_com(conteudo, nome="Joao da Silva"), analise
        )

        assert resultado.avaliacoes[0].trecho_de_apoio == conteudo

    def test_sem_avaliador_o_descritivo_continua_incerto_e_ha_aviso_de_analise_parcial(self):
        analise = AnaliseVaga(requisitos=(_requisito("Java"), _descritivo()), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore().executar(_curriculo_com("Java\n" + CONTEUDO), analise)

        assert resultado.avaliacoes[1].situacao == SituacaoRequisito.INCERTO
        assert [a.tipo for a in resultado.alertas] == ["EVIDENCIA_INDISPONIVEL"]

    @pytest.mark.parametrize("erro", [RuntimeError("jev fora"), ValueError("resposta inválida")])
    def test_falha_do_avaliador_mantem_a_situacao_lexical_e_avisa(self, erro):
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")

        resultado = CalcularAtsScore(avaliador_de_evidencia=AvaliadorDeEvidenciaFake(erro=erro)).executar(
            _curriculo_com(CONTEUDO), analise
        )

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.INCERTO
        assert [a.tipo for a in resultado.alertas] == ["EVIDENCIA_INDISPONIVEL"]

    def test_sem_trecho_relevante_no_curriculo_nao_consulta_nem_cobre(self):
        analise = AnaliseVaga(requisitos=(_descritivo(),), ambiguidade=(), texto_original="vaga")
        avaliador = AvaliadorDeEvidenciaFake()

        resultado = CalcularAtsScore(avaliador_de_evidencia=avaliador).executar(_curriculo_com("Java"), analise)

        assert avaliador.pedidos is None
        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.INCERTO

    def test_anos_insuficientes_rebaixam_ate_o_requisito_coberto_por_evidencia(self):
        requisito = _descritivo(anos_minimos=8)
        analise = AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="vaga")
        conteudo = CONTEUDO + "\nAcme Jan 2022 - Dec 2024\nSoftware Engineer"

        resultado = CalcularAtsScore(
            avaliador_de_evidencia=AvaliadorDeEvidenciaFake(), hoje=lambda: date(2026, 11, 30)
        ).executar(_curriculo_com(conteudo), analise)

        assert resultado.avaliacoes[0].situacao == SituacaoRequisito.PARCIAL
