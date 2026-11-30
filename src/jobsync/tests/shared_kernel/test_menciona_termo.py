import pytest

from jobsync.shared_kernel.domain.menciona_termo import (
    menciona_termo,
    menciona_tecnologia,
    normalizar_para_comparacao,
)


class TestNormalizarParaComparacao:
    def test_ignora_caixa_acentos_e_espacos_nas_pontas(self):
        assert normalizar_para_comparacao("  Orientação a Objetos ") == "orientacao a objetos"


class TestMencionaTecnologia:
    def test_java_nao_casa_com_javascript(self):
        assert menciona_tecnologia("Experiência com JavaScript", "Java") is False

    def test_casa_como_palavra_inteira_sem_diferenciar_maiusculas(self):
        assert menciona_tecnologia("trabalho com java e spring", "Java") is True

    def test_aceita_nomes_com_simbolos(self):
        assert menciona_tecnologia("Node.js, C# e .NET", "C#") is True
        assert menciona_tecnologia("Node.js, C# e .NET", "Node.js") is True


class TestMencionaTermo:
    @pytest.mark.parametrize(
        ("texto", "termo"),
        [
            ("Git", "git"),
            ("Experiência em orientação a objetos", "orientacao a objetos"),
            ("Python, Go e Java", "go"),
            ("RESTful APIs", "restful apis"),
        ],
    )
    def test_casa_palavra_inteira_ignorando_acentos_e_caixa(self, texto, termo):
        assert menciona_termo(texto, termo) is True

    @pytest.mark.parametrize(
        ("texto", "termo"),
        [
            ("using digital platforms", "git"),
            ("scalable platforms for the sector", "orm"),
            ("JavaScript e TypeScript", "java"),
            ("Django e outros", "go"),
            ("ongoing work", "go"),
        ],
    )
    def test_nao_casa_termo_contido_em_outra_palavra(self, texto, termo):
        assert menciona_termo(texto, termo) is False

    def test_termo_vazio_nunca_casa(self):
        assert menciona_termo("qualquer texto", "  ") is False
