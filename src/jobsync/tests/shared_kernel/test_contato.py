import pytest

from jobsync.shared_kernel.domain.contato import ContatoDoCandidato


class TestContatoDoCandidato:
    def test_sem_dados_nao_tem_localizacao_nem_link(self):
        contato = ContatoDoCandidato()

        assert contato.localizacao == ""
        assert contato.linkedin_href == ""
        assert contato.linkedin_exibicao == ""
        assert contato.aviso_do_linkedin is None

    @pytest.mark.parametrize(
        ("cidade", "uf", "esperado"),
        [
            ("São Paulo", "SP", "São Paulo, SP"),
            ("Curitiba", "", "Curitiba"),
            ("", "PR", "PR"),
            ("  Recife  ", " pe ", "Recife, PE"),
        ],
    )
    def test_localizacao_junta_cidade_e_uf(self, cidade, uf, esperado):
        contato = ContatoDoCandidato(cidade=cidade, uf=uf)

        assert contato.localizacao == esperado

    def test_telefone_e_guardado_sem_espacos_nas_pontas(self):
        contato = ContatoDoCandidato(telefone="  +55 11 99999-0000 ")

        assert contato.telefone == "+55 11 99999-0000"

    @pytest.mark.parametrize(
        ("linkedin", "href"),
        [
            ("linkedin.com/in/adriano", "https://linkedin.com/in/adriano"),
            ("https://linkedin.com/in/adriano", "https://linkedin.com/in/adriano"),
            ("http://www.linkedin.com/in/adriano/", "http://www.linkedin.com/in/adriano/"),
            ("https://br.linkedin.com/in/adriano", "https://br.linkedin.com/in/adriano"),
        ],
    )
    def test_linkedin_valido_vira_href_com_protocolo(self, linkedin, href):
        contato = ContatoDoCandidato(linkedin=linkedin)

        assert contato.linkedin_href == href
        assert contato.aviso_do_linkedin is None

    def test_linkedin_ascii_e_exibido_como_o_usuario_digitou(self):
        contato = ContatoDoCandidato(linkedin=" linkedin.com/in/adriano ")

        assert contato.linkedin_exibicao == "linkedin.com/in/adriano"

    def test_slug_com_acento_e_codificado_no_href_e_gera_aviso(self):
        contato = ContatoDoCandidato(linkedin="linkedin.com/in/joão-silva")

        assert contato.linkedin_href == "https://linkedin.com/in/jo%C3%A3o-silva"
        assert contato.linkedin_exibicao == "linkedin.com/in/jo%C3%A3o-silva"
        assert "ASCII" in contato.aviso_do_linkedin

    def test_slug_ja_codificado_nao_e_codificado_de_novo(self):
        contato = ContatoDoCandidato(linkedin="https://linkedin.com/in/jo%C3%A3o-silva")

        assert contato.linkedin_href == "https://linkedin.com/in/jo%C3%A3o-silva"

    @pytest.mark.parametrize(
        "linkedin",
        ["adriano", "https://exemplo.com/in/adriano", "https://linkedin.com", "https://naolinkedin.com/in/a", "ftp://linkedin.com/in/a"],
    )
    def test_link_que_nao_e_do_linkedin_nao_vira_href_e_gera_aviso(self, linkedin):
        contato = ContatoDoCandidato(linkedin=linkedin)

        assert contato.linkedin_href == ""
        assert contato.aviso_do_linkedin is not None
