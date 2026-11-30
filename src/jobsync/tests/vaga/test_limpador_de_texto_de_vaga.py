from jobsync.vaga.domain.limpador_de_texto_de_vaga import LimpadorDeTextoDeVaga


class TestLimpadorDeTextoDeVaga:
    def test_troca_link_em_markdown_pelo_texto_do_link(self):
        texto = "The Company:\n\n[Varonis](https://www.linkedin.com/safety/go/?url=abc&urlhash=5dKe) (Nasdaq: VRNS) secures data."

        limpo = LimpadorDeTextoDeVaga().limpar(texto)

        assert "Varonis (Nasdaq: VRNS) secures data." in limpo
        assert "linkedin.com" not in limpo

    def test_remove_url_solta(self):
        limpo = LimpadorDeTextoDeVaga().limpar("Veja mais em https://exemplo.com/vaga?id=1 hoje.")

        assert "https" not in limpo
        assert "Veja mais em" in limpo
        assert "hoje." in limpo

    def test_remove_bullets_vazios(self):
        texto = "REQUIREMENTS\n\n* \n* Bachelor's degree\n* \n\n* Advanced English."

        limpo = LimpadorDeTextoDeVaga().limpar(texto)

        assert limpo.splitlines() == ["REQUIREMENTS", "", "* Bachelor's degree", "", "* Advanced English."]

    def test_remove_emojis_e_seletores_de_variacao(self):
        limpo = LimpadorDeTextoDeVaga().limpar("⛽ Nosso propósito 🤖 é simples. ✨ Venha! 🦷🚀")

        assert limpo == "Nosso propósito é simples. Venha!"

    def test_preserva_nomes_de_tecnologia_acentos_e_simbolos(self):
        texto = "Experiência com Node.js, C#, CI/CD e Spring Boot (5+ anos) — requisito obrigatório."

        assert LimpadorDeTextoDeVaga().limpar(texto) == texto

    def test_reduz_linhas_em_branco_consecutivas(self):
        limpo = LimpadorDeTextoDeVaga().limpar("A\n\n\n\n\nB")

        assert limpo == "A\n\nB"

    def test_texto_vazio_continua_vazio(self):
        assert LimpadorDeTextoDeVaga().limpar("   \n ") == ""
