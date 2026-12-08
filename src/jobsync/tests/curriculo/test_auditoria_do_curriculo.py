from datetime import date

import pytest

from jobsync.curriculo.domain.auditoria_do_curriculo import AuditoriaDoCurriculo
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.pendencia_do_curriculo import CodigoDePendencia as Codigo
from jobsync.curriculo.domain.pendencia_do_curriculo import SeveridadeDaPendencia as Severidade
from jobsync.curriculo.domain.perfil_de_origem import IdiomaDoPerfil, PerfilDeOrigem
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.curriculo.domain.curriculo import SecaoCurriculo, TipoSecao
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico as Categoria,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
    VersaoExigida,
)

HOJE = date(2026, 5, 1)


def _requisito(nome, categoria=Categoria.TECNOLOGIA, importancia=ImportanciaRequisito.OBRIGATORIO, **campos):
    return RequisitoTecnico(
        nome=nome,
        categoria=categoria,
        tipo=TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=importancia,
        importancia_incerta=False,
        **campos,
    )


def _analise(*requisitos):
    return AnaliseVaga(requisitos=tuple(requisitos), ambiguidade=(), texto_original="Vaga de teste.")


def _adaptada(cargo="Engenheiro", empresa="Starian", periodo="Mar 2020 - Mar 2022", **campos):
    campos.setdefault("conquistas", ("Reduzi o tempo de resposta em 30%.",))
    return ExperienciaAdaptada(cargo=cargo, empresa=empresa, periodo=periodo, **campos)


def _rascunho(*experiencias):
    return RascunhoCurriculoAdaptado(
        nome_completo="Ana Souza",
        email="ana@ex.com",
        linkedin="",
        secoes=(SecaoCurriculo(TipoSecao.PERFIL, "Perfil", "Engenheira backend."),),
        experiencias=tuple(experiencias),
    )


def _origem(cargo="Engenheiro", empresa="Starian", periodo="Mar 2020 - Mar 2022", **campos):
    return ExperienciaParaAvaliacao(descricao="", cargo=cargo, empresa=empresa, periodo=periodo, **campos)


def _perfil(experiencias=(), tecnologias=(), idiomas=(), resumo="Engenheira backend com Java."):
    return PerfilDeOrigem(
        termos_pessoais=(),
        resumo_profissional=resumo,
        experiencias=tuple(experiencias),
        tecnologias=tuple(tecnologias),
        idiomas=tuple(idiomas),
    )


def _auditar(rascunho=None, perfil=None, analise=None):
    return AuditoriaDoCurriculo().auditar(
        rascunho or _rascunho(_adaptada()),
        perfil or _perfil(),
        analise or _analise(),
        HOJE,
    )


def _codigos(pendencias):
    return [p.codigo for p in pendencias]


class TestRequisitosObrigatorios:
    def test_obrigatorio_ausente_no_perfil_e_critico(self):
        pendencias = _auditar(perfil=_perfil(tecnologias=["Java"]), analise=_analise(_requisito("Kafka")))

        assert _codigos(pendencias) == [Codigo.OBRIGATORIO_SEM_EVIDENCIA]
        assert pendencias[0].severidade == Severidade.CRITICA
        assert "Kafka" in pendencias[0].mensagem

    def test_obrigatorio_presente_no_perfil_nao_gera_pendencia(self):
        pendencias = _auditar(perfil=_perfil(tecnologias=["Java", "Kafka"]), analise=_analise(_requisito("Kafka")))

        assert Codigo.OBRIGATORIO_SEM_EVIDENCIA not in _codigos(pendencias)

    def test_so_o_obrigatorio_conta(self):
        analise = _analise(_requisito("Kafka", importancia=ImportanciaRequisito.DESEJAVEL))

        assert Codigo.OBRIGATORIO_SEM_EVIDENCIA not in _codigos(_auditar(analise=analise))

    def test_grupo_de_alternativas_com_um_membro_presente_esta_atendido(self):
        analise = _analise(_requisito("Terraform", grupo="iac"), _requisito("CloudFormation", grupo="iac"))

        pendencias = _auditar(perfil=_perfil(tecnologias=["Terraform"]), analise=analise)

        assert Codigo.OBRIGATORIO_SEM_EVIDENCIA not in _codigos(pendencias)

    def test_grupo_sem_nenhum_membro_gera_uma_pendencia_que_lista_todos(self):
        analise = _analise(_requisito("Terraform", grupo="iac"), _requisito("CloudFormation", grupo="iac"))

        pendencias = _auditar(analise=analise)

        assert _codigos(pendencias) == [Codigo.OBRIGATORIO_SEM_EVIDENCIA]
        assert "Terraform" in pendencias[0].mensagem and "CloudFormation" in pendencias[0].mensagem

    def test_soft_skill_e_requisito_descritivo_nao_geram_pendencia_critica(self):
        analise = _analise(
            _requisito("comunicação", categoria=Categoria.SOFT_SKILL),
            _requisito("desenvolvimento assíncrono", descritivo=True),
        )

        assert _auditar(analise=analise) == ()


class TestIdiomas:
    def _analise_ingles(self, minimo=NivelCefr.B2):
        return _analise(_requisito("Inglês", categoria=Categoria.IDIOMA, nivel_minimo=minimo))

    def test_nivel_do_perfil_abaixo_do_minimo_e_critico(self):
        perfil = _perfil(idiomas=[IdiomaDoPerfil("Inglês", "Intermediário", NivelCefr.B1)])

        pendencias = _auditar(perfil=perfil, analise=self._analise_ingles())

        assert _codigos(pendencias) == [Codigo.IDIOMA_ABAIXO_DO_NIVEL]
        assert pendencias[0].severidade == Severidade.CRITICA

    def test_perfil_sem_cefr_gera_atencao_e_nao_converte_o_nivel(self):
        perfil = _perfil(idiomas=[IdiomaDoPerfil("Inglês", "Intermediário")])

        pendencias = _auditar(perfil=perfil, analise=self._analise_ingles())

        assert _codigos(pendencias) == [Codigo.IDIOMA_SEM_NIVEL_CEFR]
        assert pendencias[0].severidade == Severidade.ATENCAO

    def test_nivel_igual_ou_acima_nao_gera_pendencia(self):
        perfil = _perfil(idiomas=[IdiomaDoPerfil("Inglês", "Avançado", NivelCefr.C1)])

        assert _auditar(perfil=perfil, analise=self._analise_ingles()) == ()

    def test_vaga_sem_nivel_minimo_nao_gera_pendencia_de_nivel(self):
        perfil = _perfil(idiomas=[IdiomaDoPerfil("Inglês", "Intermediário")])
        analise = _analise(_requisito("Inglês", categoria=Categoria.IDIOMA))

        assert _auditar(perfil=perfil, analise=analise) == ()

    def test_idioma_obrigatorio_ausente_do_perfil_e_critico(self):
        pendencias = _auditar(perfil=_perfil(), analise=self._analise_ingles())

        assert _codigos(pendencias) == [Codigo.OBRIGATORIO_SEM_EVIDENCIA]


class TestVersao:
    def test_versao_exigida_e_nao_citada_gera_atencao(self):
        analise = _analise(_requisito("Java", versao=VersaoExigida("17", ou_superior=True)))

        pendencias = _auditar(perfil=_perfil(tecnologias=["Java"]), analise=analise)

        assert _codigos(pendencias) == [Codigo.VERSAO_NAO_CONFIRMADA]
        assert pendencias[0].severidade == Severidade.ATENCAO

    def test_versao_citada_no_perfil_nao_gera_pendencia(self):
        analise = _analise(_requisito("Java", versao=VersaoExigida("17", ou_superior=True)))

        assert _auditar(perfil=_perfil(tecnologias=["Java 17"]), analise=analise) == ()


class TestMetricaRepetida:
    def test_mesma_metrica_em_dois_cargos_gera_atencao(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", conquistas=("Reduzi o tempo de resposta em 40%.",)),
            _adaptada("Júnior", "Neoway", "2019 - 2021", conquistas=("Aumentei a cobertura de testes em 40%.",)),
        )

        pendencias = _auditar(rascunho=rascunho)

        assert Codigo.METRICA_REPETIDA in _codigos(pendencias)

    def test_conquista_parecida_em_dois_cargos_gera_atencao(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", conquistas=("Migrei o monólito para microsserviços na nuvem.",)),
            _adaptada("Júnior", "Neoway", "2019 - 2021", conquistas=("Migrei o monólito para microsserviços na nuvem.",)),
        )

        assert Codigo.METRICA_REPETIDA in _codigos(_auditar(rascunho=rascunho))

    def test_metricas_diferentes_nao_geram_pendencia(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", conquistas=("Reduzi o tempo de resposta em 40%.",)),
            _adaptada("Júnior", "Neoway", "2019 - 2021", conquistas=("Aumentei a cobertura de testes em 25%.",)),
        )

        assert Codigo.METRICA_REPETIDA not in _codigos(_auditar(rascunho=rascunho))

    def test_mesma_metrica_no_mesmo_cargo_nao_conta(self):
        rascunho = _rascunho(
            _adaptada(conquistas=("Reduzi o tempo de resposta em 40%.", "Reduzi o custo de nuvem em 40%.")),
        )

        assert Codigo.METRICA_REPETIDA not in _codigos(_auditar(rascunho=rascunho))


class TestResponsabilidadesClonadas:
    def test_cargos_da_mesma_empresa_com_responsabilidades_quase_iguais_geram_atencao(self):
        responsabilidades = ("Projetar APIs REST", "Revisar código da equipe", "Monitorar os serviços em produção")
        rascunho = _rascunho(
            _adaptada("Sênior", "Starian", "2024 - Atual", responsabilidades=responsabilidades),
            _adaptada("Pleno", "Starian", "2022 - 2024", responsabilidades=responsabilidades),
        )

        pendencias = _auditar(rascunho=rascunho)

        assert Codigo.RESPONSABILIDADES_CLONADAS in _codigos(pendencias)

    def test_responsabilidades_diferentes_nao_geram_pendencia(self):
        rascunho = _rascunho(
            _adaptada("Sênior", "Starian", "2024 - Atual", responsabilidades=("Liderar a arquitetura",)),
            _adaptada("Pleno", "Starian", "2022 - 2024", responsabilidades=("Implementar telas de cadastro",)),
        )

        assert Codigo.RESPONSABILIDADES_CLONADAS not in _codigos(_auditar(rascunho=rascunho))

    def test_empresas_diferentes_nao_contam(self):
        responsabilidades = ("Projetar APIs REST", "Revisar código da equipe")
        rascunho = _rascunho(
            _adaptada("Sênior", "Starian", "2024 - Atual", responsabilidades=responsabilidades),
            _adaptada("Pleno", "Neoway", "2022 - 2024", responsabilidades=responsabilidades),
        )

        assert Codigo.RESPONSABILIDADES_CLONADAS not in _codigos(_auditar(rascunho=rascunho))


class TestSkillSemEvidencia:
    def test_skill_que_nao_veio_do_usuario_e_nao_aparece_no_texto_gera_atencao(self):
        rascunho = _rascunho(_adaptada(skills=("Java", "Kafka")))
        perfil = _perfil([_origem(skills=("Java", "Kafka"), skills_informadas=("Java",))])

        pendencias = _auditar(rascunho=rascunho, perfil=perfil)

        assert _codigos(pendencias) == [Codigo.SKILL_SEM_EVIDENCIA]
        assert "Kafka" in pendencias[0].mensagem and "Java" not in pendencias[0].mensagem

    def test_skill_citada_no_texto_da_experiencia_tem_evidencia(self):
        rascunho = _rascunho(_adaptada(skills=("Kafka",), conquistas=("Reduzi a latência em 30% com Kafka.",)))
        perfil = _perfil([_origem(skills=("Kafka",))])

        assert Codigo.SKILL_SEM_EVIDENCIA not in _codigos(_auditar(rascunho=rascunho, perfil=perfil))

    def test_skill_informada_pelo_usuario_tem_evidencia(self):
        rascunho = _rascunho(_adaptada(skills=("Kafka",)))
        perfil = _perfil([_origem(skills=("Kafka",), skills_informadas=("Kafka",))])

        assert Codigo.SKILL_SEM_EVIDENCIA not in _codigos(_auditar(rascunho=rascunho, perfil=perfil))

    def test_sem_experiencia_correspondente_no_perfil_nao_aponta(self):
        rascunho = _rascunho(_adaptada(skills=("Kafka",)))

        assert Codigo.SKILL_SEM_EVIDENCIA not in _codigos(_auditar(rascunho=rascunho))


class TestVozOuTempoMisturados:
    def test_misturar_desenvolvi_desenvolveu_e_desenvolve_em_cargo_encerrado_gera_atencao(self):
        rascunho = _rascunho(
            _adaptada(
                periodo="2020 - 2022",
                conquistas=(),
                responsabilidades=("Desenvolvi APIs REST", "Desenvolveu testes de integração", "Desenvolve telas"),
            )
        )

        pendencias = _auditar(rascunho=rascunho)

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS in _codigos(pendencias)

    def test_presente_em_cargo_encerrado_e_apontado_mesmo_sem_mistura_de_pessoa(self):
        rascunho = _rascunho(_adaptada(periodo="2020 - 2022", conquistas=(), responsabilidades=("Desenvolve APIs REST",)))

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS in _codigos(_auditar(rascunho=rascunho))

    def test_passado_em_cargo_atual_e_apontado(self):
        rascunho = _rascunho(_adaptada(periodo="2022 - Atual", conquistas=(), responsabilidades=("Desenvolvi APIs REST",)))

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS in _codigos(_auditar(rascunho=rascunho))

    def test_passado_uniforme_em_cargo_encerrado_nao_gera_pendencia(self):
        rascunho = _rascunho(
            _adaptada(
                periodo="2020 - 2022",
                conquistas=("Reduzi o tempo de resposta em 30%.",),
                responsabilidades=("Desenvolvi APIs REST", "Implementei testes de integração"),
            )
        )

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS not in _codigos(_auditar(rascunho=rascunho))

    def test_presente_uniforme_em_cargo_atual_nao_gera_pendencia(self):
        rascunho = _rascunho(
            _adaptada(
                periodo="2022 - Atual",
                conquistas=(),
                responsabilidades=("Desenvolvo APIs REST", "Implemento testes de integração"),
            )
        )

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS not in _codigos(_auditar(rascunho=rascunho))

    def test_voz_passiva_e_sujeito_explicito_sao_apontados(self):
        rascunho = _rascunho(
            _adaptada(periodo="2020 - 2022", conquistas=(), responsabilidades=("Foi desenvolvida a integração", "Eu liderei a equipe"))
        )

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS in _codigos(_auditar(rascunho=rascunho))

    def test_frase_sem_verbo_conhecido_e_ignorada(self):
        rascunho = _rascunho(_adaptada(periodo="2020 - 2022", conquistas=(), responsabilidades=("Plataforma de contas a receber",)))

        assert Codigo.VOZ_OU_TEMPO_MISTURADOS not in _codigos(_auditar(rascunho=rascunho))


class TestMetricaFraca:
    def test_conquista_sem_numero_nem_resultado_gera_atencao(self):
        rascunho = _rascunho(_adaptada(conquistas=("Participei do desenvolvimento do sistema.",)))

        pendencias = _auditar(rascunho=rascunho)

        assert Codigo.METRICA_FRACA in _codigos(pendencias)

    @pytest.mark.parametrize(
        "conquista",
        ["Reduzi o tempo de resposta em 30%.", "Atendi 1.000 usuários.", "Aumentei a satisfação dos clientes."],
    )
    def test_conquista_com_numero_ou_resultado_nao_gera_pendencia(self, conquista):
        rascunho = _rascunho(_adaptada(periodo="2020 - 2022", conquistas=(conquista,)))

        assert Codigo.METRICA_FRACA not in _codigos(_auditar(rascunho=rascunho))


class TestProjetoPessoalEmDestaque:
    def test_projeto_pessoal_sem_relacao_com_a_vaga_gera_atencao(self):
        rascunho = _rascunho(
            _adaptada("Autor", "Projeto Horta", "2023 - 2024", conquistas=("Criei um app de jardinagem em Flutter.",)),
        )
        perfil = _perfil([_origem("Autor", "Projeto Horta", "2023 - 2024", projeto_pessoal=True)])

        pendencias = _auditar(rascunho=rascunho, perfil=perfil, analise=_analise(_requisito("Java")))

        assert Codigo.PROJETO_PESSOAL_EM_DESTAQUE in _codigos(pendencias)

    def test_projeto_pessoal_ligado_a_vaga_nao_gera_pendencia(self):
        rascunho = _rascunho(
            _adaptada("Autor", "Projeto Horta", "2023 - 2024", conquistas=("Criei uma API em Java para o app.",)),
        )
        perfil = _perfil([_origem("Autor", "Projeto Horta", "2023 - 2024", projeto_pessoal=True)])

        pendencias = _auditar(rascunho=rascunho, perfil=perfil, analise=_analise(_requisito("Java")))

        assert Codigo.PROJETO_PESSOAL_EM_DESTAQUE not in _codigos(pendencias)

    def test_emprego_nunca_e_projeto_pessoal(self):
        rascunho = _rascunho(_adaptada(conquistas=("Criei um app de jardinagem em Flutter.",)))

        assert Codigo.PROJETO_PESSOAL_EM_DESTAQUE not in _codigos(_auditar(rascunho=rascunho))


class TestPeriodosSobrepostos:
    def test_empregos_com_periodos_que_se_sobrepoem_geram_atencao(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", "Jan 2022 - Dez 2023"),
            _adaptada("Júnior", "Neoway", "Jun 2021 - Mar 2023"),
        )

        assert Codigo.PERIODOS_SOBREPOSTOS in _codigos(_auditar(rascunho=rascunho))

    def test_periodos_em_sequencia_nao_geram_pendencia(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", "Abr 2023 - Atual"),
            _adaptada("Júnior", "Neoway", "Jun 2021 - Mar 2023"),
        )

        assert Codigo.PERIODOS_SOBREPOSTOS not in _codigos(_auditar(rascunho=rascunho))

    def test_cargo_atual_vai_ate_hoje(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", "Jan 2022 - Atual"),
            _adaptada("Júnior", "Neoway", "Jun 2025 - Dez 2025"),
        )

        assert Codigo.PERIODOS_SOBREPOSTOS in _codigos(_auditar(rascunho=rascunho))

    def test_projeto_pessoal_pode_sobrepor_um_emprego(self):
        rascunho = _rascunho(
            _adaptada("Pleno", "Starian", "Jan 2022 - Atual"),
            _adaptada("Autor", "Projeto Horta", "Jun 2023 - Dez 2023"),
        )
        perfil = _perfil([_origem("Autor", "Projeto Horta", "Jun 2023 - Dez 2023", projeto_pessoal=True)])

        assert Codigo.PERIODOS_SOBREPOSTOS not in _codigos(_auditar(rascunho=rascunho, perfil=perfil))

    def test_periodo_invalido_e_ignorado(self):
        rascunho = _rascunho(_adaptada("Pleno", "Starian", "algum dia"), _adaptada("Júnior", "Neoway", "2020 - 2021"))

        assert Codigo.PERIODOS_SOBREPOSTOS not in _codigos(_auditar(rascunho=rascunho))


class TestAuditoriaSemExperienciasEstruturadas:
    def test_rascunho_de_pdf_so_confere_as_regras_da_vaga(self):
        rascunho = RascunhoCurriculoAdaptado(
            nome_completo="Ana Souza",
            email="ana@ex.com",
            linkedin="",
            secoes=(SecaoCurriculo(TipoSecao.PERFIL, "Perfil", "Engenheira backend."),),
        )

        pendencias = _auditar(rascunho=rascunho, analise=_analise(_requisito("Kafka")))

        assert _codigos(pendencias) == [Codigo.OBRIGATORIO_SEM_EVIDENCIA]

    def test_a_ordem_das_pendencias_e_criticas_primeiro(self):
        rascunho = _rascunho(_adaptada(conquistas=("Participei do desenvolvimento do sistema.",)))

        pendencias = _auditar(rascunho=rascunho, analise=_analise(_requisito("Kafka")))

        assert [p.severidade for p in pendencias] == [Severidade.CRITICA, Severidade.ATENCAO]
