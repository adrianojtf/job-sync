from jobsync.ats_score.domain.selecionador_de_trechos import SelecionadorDeTrechos
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

CURRICULO = """\
Languages: Java, Go, Python
Developed a VoIP billing system measured at 5,000 tickets per minute using batch processing.
Improved backend performance with a 30% reduction in response time using Spring Boot.
Configured RabbitMQ queues for asynchronous processing of call records.
Collaborated with cross-functional teams to ensure seamless integration.
Linux server administration (CentOS/Ubuntu) and MySQL database management.
"""


def _requisito(nome, **campos):
    return RequisitoTecnico(
        nome,
        CategoriaRequisitoTecnico.HABILIDADE,
        TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA,
        **campos,
    )


class TestSelecionadorDeTrechos:
    def test_escolhe_as_linhas_que_falam_do_requisito(self):
        trechos = SelecionadorDeTrechos().selecionar(_requisito("asynchronous messaging"), CURRICULO)

        assert trechos[0] == "Configured RabbitMQ queues for asynchronous processing of call records."

    def test_usa_o_catalogo_para_achar_termos_equivalentes(self):
        trechos = SelecionadorDeTrechos().selecionar(_requisito("banco de dados relacional"), CURRICULO)

        assert any("MySQL" in trecho for trecho in trechos)

    def test_devolve_no_maximo_tres_trechos_por_padrao(self):
        trechos = SelecionadorDeTrechos().selecionar(_requisito("backend performance processing"), CURRICULO)

        assert 1 <= len(trechos) <= 3

    def test_o_primeiro_trecho_e_o_de_maior_pontuacao(self):
        trechos = SelecionadorDeTrechos().selecionar(_requisito("backend performance Spring Boot"), CURRICULO)

        assert trechos[0].startswith("Improved backend performance")

    def test_respeita_o_limite_de_caracteres(self):
        seletor = SelecionadorDeTrechos(maximo_de_trechos=5, maximo_de_caracteres=120)

        trechos = seletor.selecionar(_requisito("backend performance processing queues"), CURRICULO)

        assert sum(len(trecho) for trecho in trechos) <= 120

    def test_corta_linha_muito_longa(self):
        linha = "Spring Boot " + "x" * 2000

        trechos = SelecionadorDeTrechos().selecionar(_requisito("Spring Boot"), linha)

        assert len(trechos[0]) <= 300

    def test_sem_sobreposicao_devolve_as_primeiras_linhas_informativas(self):
        trechos = SelecionadorDeTrechos().selecionar(_requisito("desenvolvimento assincrono distribuido"), CURRICULO)

        assert trechos
        assert "Languages: Java, Go, Python" not in trechos
        assert trechos[0].startswith("Developed a VoIP billing system")

    def test_curriculo_vazio_nao_tem_trechos(self):
        assert SelecionadorDeTrechos().selecionar(_requisito("Kafka"), "  \n ") == ()

    def test_ignora_palavras_comuns_na_pontuacao(self):
        curriculo = "Worked with the team and the company for many years.\nBuilt Kafka consumers."

        trechos = SelecionadorDeTrechos().selecionar(_requisito("experience with the team"), curriculo)

        assert trechos[0] == "Worked with the team and the company for many years."
