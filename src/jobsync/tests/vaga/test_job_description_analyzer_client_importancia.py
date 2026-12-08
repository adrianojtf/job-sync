import pytest

from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga.adapters import JobDescriptionAnalyzerClient
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    ProfundidadeExigida,
    Senioridade,
    TipoRequisitoTecnico,
)
from jobsync.vaga.domain.classificador_de_importancia_port import ClassificacaoDeImportancia


class ClienteOpenAIFake:
    def __init__(self, resposta):
        self.resposta = resposta
        self.prompt_usuario = None
        self.prompt_sistema = None

    def solicitar_json(self, prompt_sistema, prompt_usuario):
        self.prompt_sistema = prompt_sistema
        self.prompt_usuario = prompt_usuario
        return self.resposta


class ClassificadorFake:
    def __init__(self, resultado=None, erro=None):
        self.resultado = resultado or {}
        self.erro = erro
        self.chamadas = []

    def classificar(self, descricao_vaga, pedidos):
        self.chamadas.append((descricao_vaga, pedidos))
        if self.erro is not None:
            raise self.erro
        return self.resultado


def _requisito(nome, **campos):
    base = {"nome": nome, "categoria": "tecnologia", "tipo": "explicito", "origem": "descricao_vaga"}
    base.update(campos)
    return base


def _analisar(requisitos, classificador=None, descricao="Vaga de teste com requisitos.", **extras):
    cliente = ClienteOpenAIFake({"requisitos": requisitos, "ambiguidade": [], **extras})
    analisador = JobDescriptionAnalyzerClient(cliente_openai=cliente, classificador=classificador)
    return analisador.analisar(descricao), cliente


class TestJobDescriptionAnalyzerClient:
    def test_le_os_campos_novos_do_requisito(self):
        analise, _ = _analisar(
            [
                _requisito(
                    "Java",
                    trecho="5 anos de Java 11 ou superior",
                    secao_declarada="requisitos",
                    termo_de_nivel="solido",
                    anos_minimos=5,
                    versao={"valor": "11", "ou_superior": True},
                    grupo="linguagem",
                    grupo_aberto=False,
                )
            ]
        )

        requisito = analise.requisitos[0]

        assert requisito.importancia == ImportanciaRequisito.OBRIGATORIO
        assert requisito.importancia_incerta is False
        assert requisito.profundidade == ProfundidadeExigida.SOLIDO
        assert requisito.anos_minimos == 5
        assert requisito.versao.valor == "11"
        assert requisito.versao.ou_superior is True
        assert requisito.grupo == "linguagem"
        assert requisito.trecho_origem == "5 anos de Java 11 ou superior"

    def test_resposta_antiga_sem_os_campos_novos_continua_valida(self):
        analise, _ = _analisar([_requisito("Python")])

        requisito = analise.requisitos[0]

        assert requisito.importancia == ImportanciaRequisito.ESPERADO
        assert requisito.importancia_incerta is True
        assert requisito.profundidade is None

    def test_extrai_a_senioridade_da_vaga(self):
        analise, _ = _analisar([_requisito("Java")], senioridade="senior")

        assert analise.senioridade == Senioridade.SENIOR

    @pytest.mark.parametrize("valor", [None, "", "desconhecida"])
    def test_senioridade_ausente_ou_desconhecida_fica_vazia(self, valor):
        analise, _ = _analisar([_requisito("Java")], senioridade=valor)

        assert analise.senioridade is None

    def test_categorias_novas_sao_reconhecidas(self):
        analise, _ = _analisar(
            [
                _requisito("Inglês fluente", categoria="idioma"),
                _requisito("Bacharelado", categoria="formacao"),
                _requisito("Comunicação", categoria="soft skill"),
                _requisito("Fintech", categoria="setor"),
            ]
        )

        categorias = [requisito.categoria for requisito in analise.requisitos]

        assert categorias == [
            CategoriaRequisitoTecnico.IDIOMA,
            CategoriaRequisitoTecnico.FORMACAO,
            CategoriaRequisitoTecnico.SOFT_SKILL,
            CategoriaRequisitoTecnico.SETOR,
        ]

    def test_idioma_declarado_obrigatorio_vira_barreira(self):
        analise, _ = _analisar(
            [_requisito("Espanhol", categoria="idioma", secao_declarada="requisitos", declarado_obrigatorio=True)]
        )

        assert analise.requisitos[0].barreira is True

    def test_marca_o_requisito_descritivo_e_o_grupo_aberto(self):
        analise, _ = _analisar(
            [_requisito("Desenvolvimento server-side", descritivo=True, grupo="x", grupo_aberto=True)]
        )

        assert analise.requisitos[0].descritivo is True
        assert analise.requisitos[0].grupo_aberto is True

    def test_requisito_implicito_de_idioma_fica_esperado(self):
        analise, _ = _analisar(
            [_requisito("Inglês", categoria="idioma", tipo="implicito", origem="interpretacao")]
        )

        requisito = analise.requisitos[0]

        assert requisito.tipo == TipoRequisitoTecnico.IMPLICITO
        assert requisito.importancia == ImportanciaRequisito.ESPERADO

    def test_envia_o_texto_limpo_ao_modelo_e_guarda_o_original(self):
        descricao = "Vaga [Acme](https://rastreio.exemplo.com/x?y=1) 🚀 com Python.\n\n* \n* Django"

        analise, cliente = _analisar([_requisito("Python")], descricao=descricao)

        assert "rastreio.exemplo.com" not in cliente.prompt_usuario
        assert "🚀" not in cliente.prompt_usuario
        assert "Acme" in cliente.prompt_usuario
        assert analise.texto_original == descricao

    def test_consulta_o_classificador_so_para_requisitos_sem_secao_declarada(self):
        classificador = ClassificadorFake()

        _analisar(
            [
                _requisito("Java", secao_declarada="requisitos"),
                _requisito("Kafka", secao_declarada="sem_secao"),
                _requisito("Docker"),
            ],
            classificador=classificador,
        )

        pedidos = classificador.chamadas[0][1]
        assert [pedido.nome for pedido in pedidos] == ["kafka", "docker"]

    def test_nao_consulta_o_classificador_quando_todos_tem_secao(self):
        classificador = ClassificadorFake()

        _analisar([_requisito("Java", secao_declarada="requisitos")], classificador=classificador)

        assert classificador.chamadas == []

    def test_usa_a_classificacao_do_jev_para_requisito_sem_secao(self):
        classificador = ClassificadorFake({"r0": ClassificacaoDeImportancia(ImportanciaRequisito.OBRIGATORIO, 0.92)})

        analise, _ = _analisar([_requisito("Kafka")], classificador=classificador)

        assert analise.requisitos[0].importancia == ImportanciaRequisito.OBRIGATORIO
        assert analise.requisitos[0].importancia_incerta is False

    @pytest.mark.parametrize("erro", [RuntimeError("jev fora"), ValueError("resposta inválida")])
    def test_falha_do_classificador_cai_no_padrao_esperado_e_incerto(self, erro):
        classificador = ClassificadorFake(erro=erro)

        analise, _ = _analisar([_requisito("Kafka")], classificador=classificador)

        assert analise.requisitos[0].importancia == ImportanciaRequisito.ESPERADO
        assert analise.requisitos[0].importancia_incerta is True

    def test_valores_desconhecidos_nos_campos_novos_sao_ignorados(self):
        analise, _ = _analisar(
            [_requisito("Java", secao_declarada="inventada", termo_de_nivel="muito", versao="onze")]
        )

        requisito = analise.requisitos[0]

        assert requisito.importancia == ImportanciaRequisito.ESPERADO
        assert requisito.profundidade is None
        assert requisito.versao is None


class TestNivelMinimoDeIdioma:
    def test_le_o_nivel_cefr_declarado_no_anuncio(self):
        analise, _ = _analisar(
            [_requisito("Inglês", categoria="idioma", nivel_minimo="B2")],
            descricao="Inglês B2 ou superior é obrigatório.",
        )

        assert analise.requisitos[0].nivel_minimo == NivelCefr.B2

    def test_descarta_o_nivel_que_o_anuncio_nao_declara(self):
        analise, _ = _analisar(
            [_requisito("Inglês", categoria="idioma", nivel_minimo="C1")],
            descricao="Inglês avançado.",
        )

        assert analise.requisitos[0].nivel_minimo is None

    def test_ignora_valor_que_nao_e_cefr(self):
        analise, _ = _analisar(
            [_requisito("Inglês", categoria="idioma", nivel_minimo="avançado")],
            descricao="Inglês avançado.",
        )

        assert analise.requisitos[0].nivel_minimo is None

    def test_so_idioma_recebe_nivel_minimo(self):
        analise, _ = _analisar(
            [_requisito("Java", nivel_minimo="B2")],
            descricao="Java B2.",
        )

        assert analise.requisitos[0].nivel_minimo is None

    def test_prompt_pede_o_nivel_so_quando_declarado(self):
        _, cliente = _analisar([_requisito("Java")])

        assert "nivel_minimo" in cliente.prompt_sistema
