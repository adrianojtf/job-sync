import pytest

from jobsync.shared_kernel.domain.anonimizador_de_texto import REMOVIDO, AnonimizadorDeTexto


def _anonimizar(texto, *termos):
    return AnonimizadorDeTexto(termos).anonimizar(texto)


class TestAnonimizadorDeTexto:
    def test_remove_email(self):
        assert _anonimizar("Contato: adriano.teixeira+vagas@gmail.com hoje") == f"Contato: {REMOVIDO} hoje"

    @pytest.mark.parametrize(
        "telefone",
        ["+55 (48) 99999-9999", "(48) 3333-4444", "48 99999 9999", "11987654321", "+1 415 555 0132", "48-99999-9999"],
    )
    def test_remove_telefones_em_formatos_comuns(self, telefone):
        assert _anonimizar(f"Telefone {telefone} fim") == f"Telefone {REMOVIDO} fim"

    @pytest.mark.parametrize(
        "url",
        [
            "https://www.linkedin.com/in/adriano-joao",
            "http://exemplo.com/vaga?id=1",
            "www.exemplo.com.br",
            "linkedin.com/in/adriano-joao-teixeira-filho",
            "github.com/adrianojtf",
        ],
    )
    def test_remove_links_e_perfis_sociais(self, url):
        assert _anonimizar(f"Perfil: {url} ok") == f"Perfil: {REMOVIDO} ok"

    @pytest.mark.parametrize(
        "texto",
        [
            "Processing 5,000 tickets per minute",
            "Generating 1 million phone number ranges",
            "Platform with more than 500,000 daily users",
            "Databases with more than 10 million records",
            "Jan 2020 - Dec 2022",
            "2020-2022",
            "2019 – 2021",
            "Java 17 and Spring Boot 3.2",
            "30% reduction in response time, 95% satisfaction",
            "Team of 10 people, 1,000 users",
            "Mar 2026 - Present",
        ],
    )
    def test_preserva_numeros_e_periodos_do_curriculo(self, texto):
        assert _anonimizar(texto) == texto

    def test_remove_o_nome_sem_diferenciar_caixa_nem_acento(self):
        resultado = _anonimizar("ADRIANO JOÃO TEIXEIRA FILHO atua com Java", "Adriano João Teixeira Filho")

        assert resultado == f"{REMOVIDO} atua com Java"

    def test_remove_cada_parte_do_nome_como_palavra_inteira(self):
        anonimizador = AnonimizadorDeTexto.para_nome("Adriano João Teixeira Filho")

        resultado = anonimizador.anonimizar("Fale com João Teixeira. Adrianopolis e a cidade.")

        assert "João" not in resultado
        assert "Teixeira" not in resultado
        assert "Adrianopolis" in resultado

    def test_ignora_particulas_e_partes_muito_curtas_do_nome(self):
        anonimizador = AnonimizadorDeTexto.para_nome("Maria de Souza da Silva")

        resultado = anonimizador.anonimizar("Trabalho de equipe da empresa com Maria Souza Silva")

        assert resultado == f"Trabalho de equipe da empresa com {REMOVIDO} {REMOVIDO} {REMOVIDO}"

    def test_aceita_termos_extras_como_email_e_linkedin_do_cabecalho(self):
        anonimizador = AnonimizadorDeTexto.para_nome("Ana Lima", "ana@exemplo.com", "linkedin.com/in/ana-lima")

        resultado = anonimizador.anonimizar("ana@exemplo.com | linkedin.com/in/ana-lima | Ana Lima")

        assert resultado == f"{REMOVIDO} | {REMOVIDO} | {REMOVIDO}"

    def test_texto_sem_dados_pessoais_nao_muda(self):
        texto = "Desenvolvi APIs REST em Java com Spring Boot e PostgreSQL."

        assert _anonimizar(texto, "Fulano de Tal") == texto

    def test_e_idempotente(self):
        anonimizador = AnonimizadorDeTexto.para_nome("Ana Lima")
        uma_vez = anonimizador.anonimizar("Ana Lima: ana@exemplo.com")

        assert anonimizador.anonimizar(uma_vez) == uma_vez

    def test_nome_vazio_nao_remove_nada(self):
        assert AnonimizadorDeTexto.para_nome("").anonimizar("Texto comum.") == "Texto comum."
