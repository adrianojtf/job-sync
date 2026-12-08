import pytest

from jobsync.curriculo.domain.normalizador_de_competencias import NormalizadorDeCompetencias


def _normalizar(*itens: str) -> tuple[str, ...]:
    return NormalizadorDeCompetencias().normalizar(itens)


class TestNormalizadorDeCompetencias:
    @pytest.mark.parametrize(
        ("itens", "esperado"),
        [
            (("Postgres", "PostgreSQL"), ("PostgreSQL",)),
            (("postgresql", "POSTGRES"), ("PostgreSQL",)),
            (("Apache Kafka", "Kafka"), ("Kafka",)),
            (("APIs REST", "RESTful APIs", "REST APIs"), ("REST APIs",)),
            (("React", "React.js", "ReactJS", "React JS"), ("React",)),
            (("Golang", "Go"), ("Go",)),
            (("java", "JAVA", "Java"), ("Java",)),
        ],
    )
    def test_funde_sinonimos_na_forma_canonica_do_catalogo(self, itens, esperado):
        assert _normalizar(*itens) == esperado

    def test_sinonimo_isolado_assume_a_forma_canonica_do_catalogo(self):
        assert _normalizar("postgres", "spring boot", "ci/cd") == ("PostgreSQL", "Spring Boot", "CI/CD")

    def test_item_hierarquico_nao_e_fundido_com_o_generico(self):
        assert _normalizar("SQL", "PostgreSQL", "Spring Boot", "Spring Framework") == (
            "SQL",
            "PostgreSQL",
            "Spring Boot",
            "Spring Framework",
        )

    def test_alias_sem_grafia_oficial_mantem_a_grafia_do_usuario(self):
        assert _normalizar("Spring") == ("Spring",)

    def test_item_fora_do_catalogo_mantem_a_grafia_do_usuario(self):
        assert _normalizar("Flyway", "Resilience4j") == ("Flyway", "Resilience4j")

    def test_item_fora_do_catalogo_repetido_por_caixa_ou_acento_aparece_uma_vez(self):
        assert _normalizar("flyway", "Flyway", "FLYWAY") == ("Flyway",)
        assert _normalizar("Orquestração", "orquestracao") == ("Orquestração",)

    def test_preserva_a_ordem_da_primeira_ocorrencia(self):
        assert _normalizar("Python", "Postgres", "Docker", "PostgreSQL", "Java") == (
            "Python",
            "PostgreSQL",
            "Docker",
            "Java",
        )

    def test_espacos_extras_e_itens_em_branco_sao_ignorados(self):
        assert _normalizar("  Spring   Cloud ", "", "   ") == ("Spring Cloud",)

    @pytest.mark.parametrize(
        "item",
        [
            "Contas a Receber",
            "Suporte técnico de primeiro nível",
            "Atendimento ao cliente",
            "Liderança",
            "Trabalho em equipe",
            "Comunicação",
            "Problem solving",
        ],
    )
    def test_descarta_item_que_nao_e_tecnico(self, item):
        assert _normalizar("Java", item) == ("Java",)

    def test_comunicacao_entre_servicos_continua_sendo_item_tecnico(self):
        assert _normalizar("Comunicação entre serviços") == ("Comunicação entre serviços",)

    def test_analisar_informa_o_que_foi_descartado_e_quantos_foram_fundidos(self):
        resultado = NormalizadorDeCompetencias().analisar(
            ("Java", "Contas a Receber", "Postgres", "PostgreSQL", "Liderança")
        )

        assert resultado.itens == ("Java", "PostgreSQL")
        assert resultado.descartados == ("Contas a Receber", "Liderança")
        assert resultado.fundidos == 1

    def test_forma_canonica_de_um_sinonimo(self):
        assert NormalizadorDeCompetencias().forma_canonica("postgres") == "PostgreSQL"

    def test_mesmo_item_reconhece_sinonimos_e_variacoes_de_caixa(self):
        normalizador = NormalizadorDeCompetencias()

        assert normalizador.mesmo_item("Apache Kafka", "kafka")
        assert not normalizador.mesmo_item("Kafka", "RabbitMQ")

    def test_eh_tecnico_recusa_dominio_de_negocio_e_soft_skill(self):
        normalizador = NormalizadorDeCompetencias()

        assert normalizador.eh_tecnico("Kafka")
        assert not normalizador.eh_tecnico("Contas a Pagar")
