from jobsync.curriculo.adapters.requisitos_para_prompt import descrever_requisitos, versoes_a_confirmar
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)
from jobsync.vaga.domain.analise_vaga import ImportanciaRequisito, ProfundidadeExigida, VersaoExigida


def _requisito(nome, tipo=TipoRequisitoTecnico.EXPLICITO, **campos):
    return RequisitoTecnico(
        nome=nome,
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=tipo,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        **campos,
    )


def _analise(*requisitos):
    return AnaliseVaga(requisitos=requisitos, ambiguidade=(), texto_original="vaga")


def _com_importancia(nome, importancia, **campos):
    return _requisito(nome, importancia=importancia, importancia_incerta=False, **campos)


class TestDescreverRequisitos:
    def test_analise_sem_importancia_conhecida_mantem_o_texto_por_tipo(self):
        analise = _analise(_requisito("Java"), _requisito("Trabalho em equipe", TipoRequisitoTecnico.IMPLICITO))

        texto = descrever_requisitos(analise)

        assert texto == (
            "Requisitos explícitos da vaga: Java\nRequisitos implícitos da vaga: Trabalho em equipe"
        )

    def test_analise_vazia_informa_nenhum(self):
        texto = descrever_requisitos(_analise())

        assert texto == "Requisitos explícitos da vaga: nenhum\nRequisitos implícitos da vaga: nenhum"

    def test_agrupa_por_importancia_com_contexto_separado(self):
        analise = _analise(
            _com_importancia("Java", ImportanciaRequisito.OBRIGATORIO),
            _com_importancia("Docker", ImportanciaRequisito.ESPERADO),
            _com_importancia("Kafka", ImportanciaRequisito.DESEJAVEL),
            _com_importancia("Startup", ImportanciaRequisito.CONTEXTO),
        )

        texto = descrever_requisitos(analise)

        assert "Obrigatórios: Java" in texto
        assert "Esperados: Docker" in texto
        assert "Desejáveis: Kafka" in texto
        assert "Contexto (não vira conteúdo do currículo): Startup" in texto

    def test_mostra_profundidade_e_versao_ao_lado_do_nome(self):
        analise = _analise(
            _com_importancia(
                "Java",
                ImportanciaRequisito.OBRIGATORIO,
                profundidade=ProfundidadeExigida.SOLIDO,
                versao=VersaoExigida("11", ou_superior=True),
            )
        )

        texto = descrever_requisitos(analise)

        assert "Java (profundidade: sólido; versão: 11 ou superior)" in texto

    def test_grupo_vira_um_item_com_qualquer_um_de(self):
        analise = _analise(
            _com_importancia("Java", ImportanciaRequisito.OBRIGATORIO, grupo="linguagem"),
            _com_importancia("Go", ImportanciaRequisito.OBRIGATORIO, grupo="linguagem"),
            _com_importancia("SQL", ImportanciaRequisito.OBRIGATORIO),
        )

        texto = descrever_requisitos(analise)

        assert "Obrigatórios: qualquer um de: Java, Go; SQL" in texto


class TestVersoesAConfirmar:
    def test_lista_as_tecnologias_com_versao_exigida(self):
        analise = _analise(
            _requisito("Java", versao=VersaoExigida("11", ou_superior=True)),
            _requisito("Python"),
            _requisito("Spring", versao=VersaoExigida("3")),
        )

        texto = versoes_a_confirmar(analise)

        assert "Java 11 ou superior" in texto
        assert "Spring 3" in texto
        assert "Python" not in texto

    def test_sem_versao_exigida_devolve_texto_vazio(self):
        assert versoes_a_confirmar(_analise(_requisito("Python"))) == ""
