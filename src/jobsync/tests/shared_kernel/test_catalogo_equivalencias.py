from jobsync.shared_kernel.domain.catalogo_equivalencias import (
    CatalogoDeEquivalencias,
    TipoDeCobertura,
)


def _termos(requisito: str) -> dict[str, TipoDeCobertura]:
    return dict(CatalogoDeEquivalencias().termos_que_satisfazem(requisito))


class TestCatalogoDeEquivalencias:
    def test_o_proprio_termo_e_exato(self):
        assert _termos("java")["java"] == TipoDeCobertura.EXATA

    def test_golang_e_go_sao_sinonimos(self):
        assert _termos("golang")["go"] == TipoDeCobertura.SINONIMO
        assert _termos("go")["golang"] == TipoDeCobertura.SINONIMO

    def test_postgres_e_postgresql_sao_sinonimos(self):
        assert _termos("postgres")["postgresql"] == TipoDeCobertura.SINONIMO

    def test_restful_apis_cobre_rest_apis(self):
        termos = _termos("rest apis")

        assert termos["restful apis"] == TipoDeCobertura.SINONIMO
        assert "apis rest" in termos

    def test_termos_em_portugues_e_ingles_sao_equivalentes(self):
        assert _termos("observabilidade")["observability"] == TipoDeCobertura.SINONIMO
        assert _termos("monitoring")["monitored"] == TipoDeCobertura.SINONIMO
        assert _termos("microsservicos")["microservices"] == TipoDeCobertura.SINONIMO
        assert _termos("distributed applications")["distributed systems"] == TipoDeCobertura.SINONIMO

    def test_tecnologia_mais_especifica_cobre_a_mais_geral(self):
        assert _termos("spring framework")["spring boot"] == TipoDeCobertura.HIERARQUIA
        assert _termos("jvm")["java"] == TipoDeCobertura.HIERARQUIA

    def test_exemplos_de_uma_categoria_cobrem_o_requisito_da_categoria(self):
        termos = _termos("banco de dados relacional")

        assert termos["postgresql"] == TipoDeCobertura.HIERARQUIA
        assert termos["mysql"] == TipoDeCobertura.HIERARQUIA

    def test_sql_e_coberto_por_bancos_sql(self):
        assert _termos("sql")["mysql"] == TipoDeCobertura.HIERARQUIA

    def test_experiencia_proxima_e_adjacente(self):
        assert _termos("ddd")["clean architecture"] == TipoDeCobertura.ADJACENTE
        assert _termos("ci/cd")["docker"] == TipoDeCobertura.ADJACENTE
        assert _termos("jpa")["hibernate"] == TipoDeCobertura.ADJACENTE
        assert _termos("orientacao a objetos")["java"] == TipoDeCobertura.ADJACENTE

    def test_termo_desconhecido_so_tem_a_si_mesmo(self):
        assert _termos("tecnologia-inventada") == {"tecnologia-inventada": TipoDeCobertura.EXATA}

    def test_ignora_caixa_e_acento_na_consulta(self):
        assert _termos("Orientação a Objetos")["java"] == TipoDeCobertura.ADJACENTE

    def test_categoria_do_termo_lista_os_pares_da_mesma_familia(self):
        categoria = CatalogoDeEquivalencias().termos_da_mesma_familia("fastapi")

        assert "spring boot" in categoria
        assert "fastapi" not in categoria


class TestEntradaDoTermo:
    def test_acha_a_entrada_pelo_nome_canonico_ou_por_um_alias_sem_diferenciar_caixa(self):
        catalogo = CatalogoDeEquivalencias()

        assert catalogo.entrada_do_termo("Postgres").canonico == "postgresql"
        assert catalogo.entrada_do_termo("POSTGRESQL").canonico == "postgresql"

    def test_termo_fora_do_catalogo_nao_tem_entrada(self):
        assert CatalogoDeEquivalencias().entrada_do_termo("Flyway") is None

    def test_a_entrada_traz_a_grafia_de_exibicao(self):
        catalogo = CatalogoDeEquivalencias()

        assert catalogo.entrada_do_termo("postgres").exibicao == "PostgreSQL"
        assert catalogo.entrada_do_termo("golang").exibicao == "Go"
        assert catalogo.entrada_do_termo("ci cd").exibicao == "CI/CD"

    def test_apache_kafka_e_sinonimo_de_kafka(self):
        assert _termos("apache kafka")["kafka"] == TipoDeCobertura.SINONIMO

    def test_variacoes_de_react_sao_sinonimos(self):
        termos = _termos("react")

        assert termos["react.js"] == TipoDeCobertura.SINONIMO
        assert termos["reactjs"] == TipoDeCobertura.SINONIMO
        assert termos["react js"] == TipoDeCobertura.SINONIMO
