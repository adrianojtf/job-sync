import pytest

from jobsync.ats_score.domain.avaliacao_requisito import SituacaoRequisito as Situacao
from jobsync.ats_score.domain.casamento_lexico import CasadorLexico
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico as Categoria,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _requisito(nome, categoria=Categoria.TECNOLOGIA, **campos):
    return RequisitoTecnico(
        nome=nome,
        categoria=categoria,
        tipo=campos.pop("tipo", TipoRequisitoTecnico.EXPLICITO),
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        **campos,
    )


def _avaliar(requisitos, curriculo):
    return CasadorLexico().avaliar(tuple(requisitos), curriculo)


def _situacao(nome, curriculo, **campos):
    return _avaliar([_requisito(nome, **campos)], curriculo)[0].situacao


class TestCasadorLexico:
    def test_devolve_uma_avaliacao_por_requisito_na_mesma_ordem(self):
        requisitos = [_requisito("Java"), _requisito("Kafka")]

        avaliacoes = _avaliar(requisitos, "Languages: Java")

        assert [a.requisito for a in avaliacoes] == requisitos
        assert [a.situacao for a in avaliacoes] == [Situacao.APENAS_CITADO, Situacao.AUSENTE]

    def test_o_trecho_de_apoio_e_a_linha_do_curriculo_que_cita_o_termo(self):
        curriculo = "Perfil\nLanguages: Java, Python\nDatabases: MySQL"

        avaliacao = _avaliar([_requisito("Python")], curriculo)[0]

        assert avaliacao.trecho_de_apoio == "Languages: Java, Python"

    def test_sem_citacao_nao_ha_trecho_de_apoio(self):
        assert _avaliar([_requisito("Kafka")], "Java")[0].trecho_de_apoio is None

    @pytest.mark.parametrize(
        ("requisito", "curriculo"),
        [
            ("Java", "Experiência com JavaScript e TypeScript"),
            ("Git", "using digital platforms and digital telephony"),
            ("ORM", "scalable platforms with high-performance APIs"),
            ("Go", "ongoing work with Django"),
        ],
    )
    def test_termo_contido_em_outra_palavra_nao_conta(self, requisito, curriculo):
        assert _situacao(requisito, curriculo) == Situacao.AUSENTE

    @pytest.mark.parametrize(
        ("requisito", "curriculo"),
        [
            ("Golang", "Languages: Java, Go, Python"),
            ("Postgres", "Databases: MySQL, PostgreSQL"),
            ("REST APIs", "Web Development: RESTful APIs, JSF"),
            ("observabilidade", "Logging, monitoring and observability tools"),
            ("monitoring", "I configured and monitored OpenSIPS"),
            ("microsservicos", "scalable microservices"),
            ("distributed applications", "backend development and distributed systems"),
            ("orientação a objetos", "Programação orientada... orientação a objetos em Java"),
        ],
    )
    def test_sinonimos_e_traducoes_contam(self, requisito, curriculo):
        assert _situacao(requisito, curriculo) == Situacao.APENAS_CITADO

    @pytest.mark.parametrize(
        ("requisito", "curriculo"),
        [
            ("Spring Framework", "Frameworks: Hibernate, Spring Boot"),
            ("JVM", "Languages: Java, Go"),
            ("banco de dados relacional", "Databases: MySQL, PostgreSQL"),
            ("SQL", "Databases: MySQL"),
        ],
    )
    def test_tecnologia_mais_especifica_cobre_a_mais_geral(self, requisito, curriculo):
        assert _situacao(requisito, curriculo) == Situacao.APENAS_CITADO

    @pytest.mark.parametrize(
        ("requisito", "curriculo"),
        [
            ("DDD", "Clean Architecture and Hexagonal Architecture"),
            ("CI/CD", "DevOps: Docker, Maven, Sonar"),
            ("JPA", "Frameworks: Hibernate"),
            ("orientação a objetos", "Languages: Java"),
        ],
    )
    def test_experiencia_proxima_e_adjacente(self, requisito, curriculo):
        assert _situacao(requisito, curriculo) == Situacao.ADJACENTE

    def test_o_termo_exato_vence_o_adjacente(self):
        assert _situacao("DDD", "Domain-Driven Design e Clean Architecture") == Situacao.APENAS_CITADO

    def test_curriculo_vazio_deixa_tudo_ausente(self):
        assert _situacao("Java", "") == Situacao.AUSENTE

    @pytest.mark.parametrize(
        ("versao", "curriculo", "esperada"),
        [
            (VersaoExigida("11", ou_superior=True), "Java 17, Spring Boot", Situacao.APENAS_CITADO),
            (VersaoExigida("11", ou_superior=True), "Java 11", Situacao.APENAS_CITADO),
            (VersaoExigida("11", ou_superior=True), "Java 8", Situacao.PARCIAL),
            (VersaoExigida("11", ou_superior=True), "Languages: Java", Situacao.PARCIAL),
            (VersaoExigida("25"), "Java 25", Situacao.APENAS_CITADO),
            (VersaoExigida("25"), "Java 21", Situacao.PARCIAL),
            (VersaoExigida("25"), "Java", Situacao.PARCIAL),
        ],
    )
    def test_versao_da_vaga_contra_a_do_curriculo(self, versao, curriculo, esperada):
        assert _situacao("java", curriculo, versao=versao) == esperada

    def test_versao_ausente_do_curriculo_nao_salva_tecnologia_ausente(self):
        assert _situacao("java", "Languages: Python", versao=VersaoExigida("11")) == Situacao.AUSENTE

    def test_nome_que_traz_a_versao_e_tratado_como_a_tecnologia(self):
        situacao = _situacao("java 11", "Java 17", versao=VersaoExigida("11", ou_superior=True))

        assert situacao == Situacao.APENAS_CITADO

    def test_versao_com_mais_de_um_numero_compara_o_maior_a_maior(self):
        versao = VersaoExigida("3.2", ou_superior=True)

        assert _situacao("spring boot", "Spring Boot 3.4", versao=versao) == Situacao.APENAS_CITADO
        assert _situacao("spring boot", "Spring Boot 2.7", versao=versao) == Situacao.PARCIAL

    def test_um_membro_do_grupo_coberto_cobre_o_grupo_inteiro(self):
        requisitos = [
            _requisito("Terraform", grupo="iac"),
            _requisito("CloudFormation", grupo="iac"),
        ]

        avaliacoes = _avaliar(requisitos, "IaC: Terraform e Docker")

        assert [a.situacao for a in avaliacoes] == [Situacao.APENAS_CITADO, Situacao.APENAS_CITADO]
        assert [a.via_grupo for a in avaliacoes] == [False, True]
        assert avaliacoes[1].trecho_de_apoio == "IaC: Terraform e Docker"

    def test_grupo_sem_nenhum_membro_no_curriculo_fica_ausente(self):
        requisitos = [_requisito("Terraform", grupo="iac"), _requisito("CloudFormation", grupo="iac")]

        avaliacoes = _avaliar(requisitos, "Languages: Java")

        assert [a.situacao for a in avaliacoes] == [Situacao.AUSENTE, Situacao.AUSENTE]
        assert [a.via_grupo for a in avaliacoes] == [False, False]

    def test_o_grupo_leva_a_melhor_situacao_entre_os_membros(self):
        requisitos = [_requisito("DDD", grupo="g"), _requisito("Clean Code", grupo="g"), _requisito("TDD", grupo="g")]

        avaliacoes = _avaliar(requisitos, "Clean Architecture; TDD")

        assert {a.situacao for a in avaliacoes} == {Situacao.APENAS_CITADO}

    def test_grupo_aberto_aceita_um_irmao_da_mesma_familia_como_adjacente(self):
        requisitos = [
            _requisito("Express.js", grupo="framework-backend", grupo_aberto=True),
            _requisito("Fastify", grupo="framework-backend", grupo_aberto=True),
            _requisito("NestJS", grupo="framework-backend", grupo_aberto=True),
        ]

        avaliacoes = _avaliar(requisitos, "Frameworks: Hibernate, Spring Boot")

        assert {a.situacao for a in avaliacoes} == {Situacao.ADJACENTE}
        assert all(a.via_grupo for a in avaliacoes)

    def test_grupo_fechado_nao_aceita_irmao_da_familia(self):
        requisitos = [
            _requisito("Express.js", grupo="framework-backend"),
            _requisito("Fastify", grupo="framework-backend"),
        ]

        avaliacoes = _avaliar(requisitos, "Frameworks: Spring Boot")

        assert {a.situacao for a in avaliacoes} == {Situacao.AUSENTE}

    def test_requisitos_de_grupos_diferentes_nao_se_misturam(self):
        requisitos = [_requisito("Terraform", grupo="iac"), _requisito("Docker", grupo="container")]

        avaliacoes = _avaliar(requisitos, "Docker")

        assert [a.situacao for a in avaliacoes] == [Situacao.AUSENTE, Situacao.APENAS_CITADO]

    def test_requisito_descritivo_sem_citacao_fica_incerto(self):
        situacao = _situacao("desenvolvimento server-side assincrono", "Java backend", descritivo=True)

        assert situacao == Situacao.INCERTO

    def test_idioma_e_soft_skill_sem_citacao_ficam_incertos(self):
        assert _situacao("ingles avancado", "Java", categoria=Categoria.IDIOMA) == Situacao.INCERTO
        assert _situacao("comunicacao", "Java", categoria=Categoria.SOFT_SKILL) == Situacao.INCERTO

    def test_idioma_citado_no_curriculo_conta(self):
        assert _situacao("ingles", "Idiomas: Inglês avançado", categoria=Categoria.IDIOMA) == Situacao.APENAS_CITADO

    @pytest.mark.parametrize(
        ("requisito", "curriculo", "esperada"),
        [
            ("ensino superior", "Systems Analysis and Development - Associate Degree", Situacao.APENAS_CITADO),
            ("ensino superior", "Tecnólogo em Análise e Desenvolvimento de Sistemas", Situacao.APENAS_CITADO),
            ("higher education", "Associate Degree", Situacao.APENAS_CITADO),
            ("ensino superior", "Bacharelado em Ciência da Computação", Situacao.APENAS_CITADO),
            ("bachelor's degree", "Bachelor of Science in Computer Science", Situacao.APENAS_CITADO),
            ("bachelor's degree", "Master of Science", Situacao.APENAS_CITADO),
            ("bacharelado", "Systems Analysis and Development - Associate Degree", Situacao.PARCIAL),
            ("bachelor's degree", "Technical Degree in Telecommunications", Situacao.AUSENTE),
            ("ensino superior", "Telecommunications Technician - Technical Degree", Situacao.AUSENTE),
            ("ensino superior", "Linux and Java", Situacao.AUSENTE),
        ],
    )
    def test_nivel_de_ensino_da_vaga_contra_o_do_curriculo(self, requisito, curriculo, esperada):
        assert _situacao(requisito, curriculo, categoria=Categoria.FORMACAO) == esperada

    def test_o_termo_do_requisito_ignora_acentos_do_curriculo(self):
        assert _situacao("orientacao a objetos", "orientação a objetos") == Situacao.APENAS_CITADO


class TestNivelDeIdioma:
    def _avaliar_idioma(self, curriculo, minimo=NivelCefr.B2):
        return _avaliar([_requisito("Inglês", categoria=Categoria.IDIOMA, nivel_minimo=minimo)], curriculo)[0]

    def test_intermediario_sem_cefr_nao_cobre_o_nivel_exigido(self):
        avaliacao = self._avaliar_idioma("Idiomas: Inglês — Intermediário")

        assert avaliacao.situacao == Situacao.INCERTO
        assert avaliacao.motivo == "IDIOMA_SEM_NIVEL_CEFR"

    def test_nivel_cefr_abaixo_do_minimo_nao_cobre(self):
        avaliacao = self._avaliar_idioma("Idiomas: Inglês — Intermediário (B1)")

        assert avaliacao.situacao == Situacao.INCERTO
        assert avaliacao.motivo == "IDIOMA_ABAIXO_DO_NIVEL"

    @pytest.mark.parametrize("nivel", ["B2", "C1", "C2"])
    def test_nivel_cefr_igual_ou_acima_do_minimo_cobre(self, nivel):
        avaliacao = self._avaliar_idioma(f"Idiomas: Inglês — Avançado ({nivel})")

        assert avaliacao.situacao == Situacao.APENAS_CITADO
        assert avaliacao.motivo is None

    def test_idioma_sem_nivel_exigido_continua_apenas_citado(self):
        avaliacao = _avaliar([_requisito("Inglês", categoria=Categoria.IDIOMA)], "Idiomas: Inglês — Intermediário")[0]

        assert avaliacao.situacao == Situacao.APENAS_CITADO
        assert avaliacao.motivo is None

    def test_idioma_nao_citado_continua_incerto_sem_motivo_de_nivel(self):
        avaliacao = self._avaliar_idioma("Java")

        assert avaliacao.situacao == Situacao.INCERTO
        assert avaliacao.motivo is None

    def test_nivel_de_outro_idioma_na_mesma_linha_nao_conta(self):
        avaliacao = self._avaliar_idioma("Inglês — Intermediário; Espanhol C1")

        assert avaliacao.motivo == "IDIOMA_SEM_NIVEL_CEFR"


class TestVersaoNaoCitada:
    def test_versao_exigida_sem_a_versao_no_curriculo_gera_motivo(self):
        avaliacao = _avaliar([_requisito("Java 17", versao=VersaoExigida("17", False))], "Languages: Java")[0]

        assert avaliacao.situacao == Situacao.PARCIAL
        assert avaliacao.motivo == "VERSAO_NAO_CITADA"

    def test_versao_citada_e_atendida_nao_gera_motivo(self):
        avaliacao = _avaliar([_requisito("Java 17", versao=VersaoExigida("17", False))], "Languages: Java 17")[0]

        assert avaliacao.situacao == Situacao.APENAS_CITADO
        assert avaliacao.motivo is None
