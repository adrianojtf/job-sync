import pytest

from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _requisito(**campos):
    return RequisitoTecnico(
        nome=campos.pop("nome", "Java"),
        categoria=campos.pop("categoria", CategoriaRequisitoTecnico.TECNOLOGIA),
        tipo=campos.pop("tipo", TipoRequisitoTecnico.EXPLICITO),
        origem=campos.pop("origem", OrigemRequisitoTecnico.DESCRICAO_VAGA),
        **campos,
    )


class TestRequisitoTecnico:
    def test_os_campos_novos_tem_valores_padrao_que_nao_eliminam_o_candidato(self):
        requisito = _requisito()

        assert requisito.importancia == ImportanciaRequisito.ESPERADO
        assert requisito.importancia_incerta is True
        assert requisito.profundidade is None
        assert requisito.anos_minimos is None
        assert requisito.versao is None
        assert requisito.grupo is None
        assert requisito.grupo_aberto is False
        assert requisito.trecho_origem is None
        assert requisito.barreira is False
        assert requisito.descritivo is False

    def test_aceita_os_campos_novos(self):
        requisito = _requisito(
            importancia=ImportanciaRequisito.OBRIGATORIO,
            importancia_incerta=False,
            profundidade=ProfundidadeExigida.SOLIDO,
            anos_minimos=5,
            versao=VersaoExigida("11", ou_superior=True),
            grupo="linguagem",
            grupo_aberto=True,
            trecho_origem="5 anos de Java 11 ou superior",
            barreira=True,
            descritivo=True,
        )

        assert requisito.versao.valor == "11"
        assert requisito.versao.ou_superior is True
        assert requisito.grupo == "linguagem"
        assert requisito.anos_minimos == 5

    def test_rejeita_anos_negativos(self):
        with pytest.raises(ValueError, match="anos"):
            _requisito(anos_minimos=-1)

    def test_rejeita_grupo_vazio(self):
        with pytest.raises(ValueError, match="grupo"):
            _requisito(grupo="  ")

    def test_as_categorias_novas_existem(self):
        nomes = {categoria.name for categoria in CategoriaRequisitoTecnico}

        assert {"BANCO_DE_DADOS", "IDIOMA", "FORMACAO", "CERTIFICACAO", "SOFT_SKILL", "SETOR"} <= nomes


class TestVersaoExigida:
    def test_rejeita_versao_vazia(self):
        with pytest.raises(ValueError, match="versão"):
            VersaoExigida(" ")

    def test_por_padrao_a_versao_e_exata(self):
        assert VersaoExigida("25").ou_superior is False


class TestAnaliseVaga:
    def test_a_senioridade_e_opcional(self):
        sem = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="texto")
        com = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="texto", senioridade=Senioridade.PLENO)

        assert sem.senioridade is None
        assert com.senioridade == Senioridade.PLENO
