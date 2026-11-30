import pytest

from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico as Categoria,
    ImportanciaRequisito as Importancia,
    ProfundidadeExigida as Profundidade,
    TipoRequisitoTecnico as Tipo,
)
from jobsync.vaga.domain.classificador_de_importancia_port import ClassificacaoDeImportancia
from jobsync.vaga.domain.definir_importancia_do_requisito import (
    DefinirImportanciaDoRequisito,
    SecaoDoAnuncio as Secao,
    SinaisDeImportancia,
    TermoDeNivel as Termo,
)


def _sinais(**campos):
    return SinaisDeImportancia(
        categoria=campos.pop("categoria", Categoria.TECNOLOGIA),
        tipo=campos.pop("tipo", Tipo.EXPLICITO),
        **campos,
    )


def _definir(sinais, classificacao=None):
    return DefinirImportanciaDoRequisito().definir(sinais, classificacao)


class TestDefinirImportanciaDoRequisito:
    @pytest.mark.parametrize(
        ("secao", "esperada"),
        [
            (Secao.REQUISITOS, Importancia.OBRIGATORIO),
            (Secao.DESEJAVEL, Importancia.DESEJAVEL),
            (Secao.RESPONSABILIDADES, Importancia.CONTEXTO),
            (Secao.EMPRESA, Importancia.CONTEXTO),
        ],
    )
    def test_a_secao_declarada_define_a_importancia(self, secao, esperada):
        definida = _definir(_sinais(secao=secao))

        assert definida.importancia == esperada
        assert definida.incerta is False

    @pytest.mark.parametrize("termo", [Termo.NOCOES, Termo.BASICO, Termo.PREFERABLY])
    def test_termo_de_nivel_baixo_rebaixa_um_degrau_o_obrigatorio(self, termo):
        definida = _definir(_sinais(secao=Secao.REQUISITOS, termo_de_nivel=termo))

        assert definida.importancia == Importancia.ESPERADO

    @pytest.mark.parametrize("termo", [Termo.FAMILIARIDADE, Termo.SOLIDO, Termo.AVANCADO])
    def test_termo_de_nivel_alto_ou_neutro_nao_rebaixa(self, termo):
        definida = _definir(_sinais(secao=Secao.REQUISITOS, termo_de_nivel=termo))

        assert definida.importancia == Importancia.OBRIGATORIO

    def test_diferencial_dentro_da_lista_de_requisitos_vira_desejavel(self):
        definida = _definir(_sinais(secao=Secao.REQUISITOS, termo_de_nivel=Termo.DIFERENCIAL))

        assert definida.importancia == Importancia.DESEJAVEL

    def test_o_termo_de_nivel_baixo_nao_rebaixa_alem_do_desejavel(self):
        definida = _definir(_sinais(secao=Secao.DESEJAVEL, termo_de_nivel=Termo.NOCOES))

        assert definida.importancia == Importancia.DESEJAVEL

    @pytest.mark.parametrize(
        ("termo", "esperada"),
        [
            (Termo.NOCOES, Profundidade.NOCOES),
            (Termo.BASICO, Profundidade.BASICO),
            (Termo.SOLIDO, Profundidade.SOLIDO),
            (Termo.AVANCADO, Profundidade.AVANCADO),
            (Termo.FAMILIARIDADE, None),
            (None, None),
        ],
    )
    def test_o_termo_de_nivel_define_a_profundidade_exigida(self, termo, esperada):
        definida = _definir(_sinais(secao=Secao.REQUISITOS, termo_de_nivel=termo))

        assert definida.profundidade == esperada

    def test_item_em_responsabilidades_e_em_diferenciais_sobe_para_esperado(self):
        definida = _definir(_sinais(secao=Secao.DESEJAVEL, ocorre_em_secoes_distintas=True))

        assert definida.importancia == Importancia.ESPERADO

    def test_soft_skill_em_requisitos_e_esperada(self):
        definida = _definir(_sinais(categoria=Categoria.SOFT_SKILL, secao=Secao.REQUISITOS))

        assert definida.importancia == Importancia.ESPERADO

    def test_soft_skill_declarada_obrigatoria_e_obrigatoria(self):
        definida = _definir(
            _sinais(categoria=Categoria.SOFT_SKILL, secao=Secao.REQUISITOS, declarado_obrigatorio=True)
        )

        assert definida.importancia == Importancia.OBRIGATORIO

    def test_soft_skill_em_diferenciais_continua_desejavel(self):
        definida = _definir(_sinais(categoria=Categoria.SOFT_SKILL, secao=Secao.DESEJAVEL))

        assert definida.importancia == Importancia.DESEJAVEL

    def test_idioma_declarado_obrigatorio_e_barreira(self):
        definida = _definir(
            _sinais(categoria=Categoria.IDIOMA, secao=Secao.REQUISITOS, declarado_obrigatorio=True)
        )

        assert definida.importancia == Importancia.OBRIGATORIO
        assert definida.barreira is True

    def test_idioma_em_requisitos_sem_declaracao_expressa_nao_e_barreira(self):
        definida = _definir(_sinais(categoria=Categoria.IDIOMA, secao=Secao.REQUISITOS))

        assert definida.importancia == Importancia.OBRIGATORIO
        assert definida.barreira is False

    def test_experiencia_no_setor_obrigatoria_e_barreira_de_dominio(self):
        definida = _definir(_sinais(categoria=Categoria.SETOR, secao=Secao.REQUISITOS))

        assert definida.importancia == Importancia.OBRIGATORIO
        assert definida.barreira is True

    def test_setor_desejavel_nao_e_barreira(self):
        definida = _definir(_sinais(categoria=Categoria.SETOR, secao=Secao.DESEJAVEL))

        assert definida.barreira is False

    def test_idioma_implicito_e_esperado(self):
        definida = _definir(_sinais(categoria=Categoria.IDIOMA, tipo=Tipo.IMPLICITO, secao=Secao.SEM_SECAO))

        assert definida.importancia == Importancia.ESPERADO
        assert definida.barreira is False

    def test_sem_secao_e_sem_classificacao_assume_esperado_e_incerto(self):
        definida = _definir(_sinais(secao=Secao.SEM_SECAO))

        assert definida.importancia == Importancia.ESPERADO
        assert definida.incerta is True

    def test_sem_secao_usa_a_classificacao_confiante(self):
        classificacao = ClassificacaoDeImportancia(Importancia.OBRIGATORIO, 0.9)

        definida = _definir(_sinais(secao=Secao.SEM_SECAO), classificacao)

        assert definida.importancia == Importancia.OBRIGATORIO
        assert definida.incerta is False

    def test_sem_secao_ignora_a_classificacao_pouco_confiante(self):
        classificacao = ClassificacaoDeImportancia(Importancia.OBRIGATORIO, 0.4)

        definida = _definir(_sinais(secao=Secao.SEM_SECAO), classificacao)

        assert definida.importancia == Importancia.ESPERADO
        assert definida.incerta is True

    def test_a_classificacao_tambem_sofre_o_rebaixamento_do_termo_de_nivel(self):
        classificacao = ClassificacaoDeImportancia(Importancia.OBRIGATORIO, 0.9)

        definida = _definir(_sinais(secao=Secao.SEM_SECAO, termo_de_nivel=Termo.NOCOES), classificacao)

        assert definida.importancia == Importancia.ESPERADO

    def test_a_secao_declarada_prevalece_sobre_a_classificacao(self):
        classificacao = ClassificacaoDeImportancia(Importancia.OBRIGATORIO, 0.99)

        definida = _definir(_sinais(secao=Secao.DESEJAVEL), classificacao)

        assert definida.importancia == Importancia.DESEJAVEL
