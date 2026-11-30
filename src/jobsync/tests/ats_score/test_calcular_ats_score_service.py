"""Testes do Domain Service CalcularAtsScore."""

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

    def test_sem_requisitos_explicitos_gera_nota_100(self):
        analise = AnaliseVaga(
            requisitos=(_requisito("Django", tipo=TipoRequisitoTecnico.IMPLICITO),),
            ambiguidade=(),
            texto_original="vaga",
        )
        curriculo = _curriculo("Python")

        resultado = CalcularAtsScore().executar(curriculo, analise)

        assert resultado.nota == 100
        assert resultado.requisitos_faltantes == ()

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
