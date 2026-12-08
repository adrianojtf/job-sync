"""Testes do adapter AjustadorExperienciaOpenAIClient."""
from unittest.mock import Mock

import pytest

from jobsync.curriculo import (
    ContextoVaga,
    DiretrizesExperiencia,
    EquivalenciaTecnologia,
    PedidoRefino,
    ExperienciaAdaptada,
    ExperienciaParaAvaliacao,
)
from jobsync.curriculo.adapters.ajustador_experiencia_openai_client import (
    AjustadorExperienciaOpenAIClient,
)
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

RESPOSTA = {
    "conquistas": ["Desenvolvi APIs em Java.", "Reduzi o tempo de resposta em 40%."],
    "contexto": "Na TechCorp, atuei na plataforma de pagamentos.",
}


def _cliente(resposta: dict) -> Mock:
    cliente = Mock(spec=ClienteOpenAI)
    cliente.solicitar_json.return_value = resposta
    return cliente


def _analise() -> AnaliseVaga:
    return AnaliseVaga(
        requisitos=(
            RequisitoTecnico(
                nome="Java",
                categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
                tipo=TipoRequisitoTecnico.EXPLICITO,
                origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
            ),
            RequisitoTecnico(
                nome="Trabalho em equipe",
                categoria=CategoriaRequisitoTecnico.HABILIDADE,
                tipo=TipoRequisitoTecnico.IMPLICITO,
                origem=OrigemRequisitoTecnico.INTERPRETACAO,
            ),
        ),
        ambiguidade=(),
        texto_original="Vaga Java sênior",
    )


def _original(
    descricao: str = "Fiz APIs em Java.", conquistas: tuple[str, ...] = ()
) -> ExperienciaParaAvaliacao:
    return ExperienciaParaAvaliacao(
        cargo="Dev", empresa="TechCorp", periodo="2022 - Atual", descricao=descricao, conquistas=conquistas
    )


def _atual() -> ExperienciaAdaptada:
    return ExperienciaAdaptada(
        cargo="Dev",
        empresa="TechCorp",
        periodo="2022 - Atual",
        conquistas=("Criei APIs.", "Reduzi custos."),
        contexto="Empresa de pagamentos.",
    )


def _contexto(idioma: str = "pt", cargo_alvo: str = "") -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga Java sênior",
        idioma_alvo=idioma,
        analise_vaga=_analise(),
        cargo_alvo=cargo_alvo,
    )


def _ajustar(
    cliente: Mock,
    descricao: str = "Fiz APIs em Java.",
    idioma: str = "pt",
    cargo_alvo: str = "",
    diretrizes: DiretrizesExperiencia | None = None,
    conquistas: tuple[str, ...] = (),
):
    return AjustadorExperienciaOpenAIClient(cliente).ajustar(
        experiencia=_original(descricao, conquistas),
        contexto=_contexto(idioma, cargo_alvo),
        diretrizes=diretrizes or DiretrizesExperiencia(),
    )


def _refinar(
    cliente: Mock, idioma: str = "pt", cargo_alvo: str = "", refino: PedidoRefino | None = None
):
    return AjustadorExperienciaOpenAIClient(cliente).refinar(
        experiencia=_atual(),
        contexto=_contexto(idioma, cargo_alvo),
        refino=refino or PedidoRefino(),
    )


class TestAjustadorExperienciaPraticasDaVaga:
    VAGA_COM_IA = "Vaga Python. Daily use of AI coding tools in your development workflow."

    def _ajustar_com_vaga(self, cliente: Mock, descricao: str):
        contexto = ContextoVaga(
            descricao_vaga=self.VAGA_COM_IA, idioma_alvo="pt", analise_vaga=_analise()
        )
        return AjustadorExperienciaOpenAIClient(cliente).ajustar(
            experiencia=_original(descricao), contexto=contexto, diretrizes=DiretrizesExperiencia()
        )

    def test_vaga_pede_ia_e_experiencia_cita_copilot_orienta_a_reescrever_responsabilidades_ou_contexto(self):
        cliente = _cliente(RESPOSTA)

        self._ajustar_com_vaga(cliente, "Fiz APIs em Python com GitHub Copilot.")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Práticas da vaga que esta experiência sustenta" in usuario
        assert "GitHub Copilot" in usuario
        assert "responsabilidades ou o contexto" in usuario

    def test_sem_ferramenta_de_ia_na_experiencia_nao_acrescenta_a_orientacao(self):
        cliente = _cliente(RESPOSTA)

        self._ajustar_com_vaga(cliente, "Fiz APIs em Python.")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Práticas da vaga" not in usuario


class TestAjustadorExperienciaOpenAIClientAjustar:
    def test_devolve_conquistas_e_contexto_preservando_cargo_empresa_e_periodo(self):
        resultado = _ajustar(_cliente(RESPOSTA))

        assert resultado == ExperienciaAdaptada(
            cargo="Dev",
            empresa="TechCorp",
            periodo="2022 - Atual",
            conquistas=("Desenvolvi APIs em Java.", "Reduzi o tempo de resposta em 40%."),
            contexto="Na TechCorp, atuei na plataforma de pagamentos.",
        )

    def test_prompt_de_sistema_define_o_padrao_de_conquistas_e_contexto(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"].lower()
        assert "de 3 a 5" in sistema
        assert "verbo de ação" in sistema
        assert "contexto" in sistema
        assert "de 1 a 3 frases" in sistema
        assert "plausíveis" not in sistema
        assert "não altere cargo, empresa nem período" in sistema
        assert '"conquistas"' in sistema

    def test_prompt_de_sistema_proibe_metrica_voz_e_tempo_fora_do_padrao(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"].lower()
        assert "nunca invente nem estime métrica, volume ou número" in sistema
        assert "sem sujeito" in sistema
        assert "presente" in sistema and "passado" in sistema
        assert "somente as skills" in sistema

    def test_skill_fora_da_experiencia_de_origem_e_descartada(self):
        resposta = {**RESPOSTA, "skills": ["Java", "Kafka"]}

        experiencia = _ajustar(_cliente(resposta), descricao="Fiz APIs em Java.")

        assert experiencia.skills == ("Java",)

    def test_skill_cadastrada_na_experiencia_e_mantida(self):
        resposta = {**RESPOSTA, "skills": ["Kafka", "Go"]}
        original = ExperienciaParaAvaliacao(
            cargo="Dev", empresa="TechCorp", periodo="2022", descricao="Fiz APIs.", skills=("Kafka",)
        )

        experiencia = AjustadorExperienciaOpenAIClient(_cliente(resposta)).ajustar(
            experiencia=original, contexto=_contexto(), diretrizes=DiretrizesExperiencia()
        )

        assert experiencia.skills == ("Kafka",)

    def test_cargos_da_mesma_empresa_levam_o_resumo_do_outro_para_diferenciar_o_escopo(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(
            cliente,
            diretrizes=DiretrizesExperiencia(
                outros_cargos_da_empresa=("Tech Lead: liderou o time de pagamentos.",)
            ),
        )

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Outros cargos na mesma empresa" in usuario
        assert "Tech Lead: liderou o time de pagamentos." in usuario
        assert "diferencie o escopo" in usuario.lower()

    def test_sem_outro_cargo_na_empresa_o_prompt_nao_traz_o_bloco(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        assert "Outros cargos na mesma empresa" not in cliente.solicitar_json.call_args.kwargs["prompt_usuario"]

    def test_prompt_do_usuario_traz_a_experiencia_a_vaga_os_requisitos_e_o_idioma(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, idioma="en")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Fiz APIs em Java." in usuario
        assert "Vaga Java sênior" in usuario
        assert "Requisitos explícitos da vaga: Java" in usuario
        assert "Requisitos implícitos da vaga: Trabalho em equipe" in usuario
        assert "inglês" in usuario

    def test_descricao_em_branco_nao_chama_a_ia_nem_inventa_conteudo(self):
        cliente = _cliente(RESPOSTA)

        resultado = _ajustar(cliente, descricao="  ")

        cliente.solicitar_json.assert_not_called()
        assert resultado == ExperienciaAdaptada(
            cargo="Dev", empresa="TechCorp", periodo="2022 - Atual", conquistas=()
        )

    def test_contexto_ausente_vira_texto_vazio_e_os_textos_sao_aparados(self):
        resultado = _ajustar(_cliente({"conquistas": ["  Criei APIs.  "]}))

        assert resultado.conquistas == ("Criei APIs.",)
        assert resultado.contexto == ""

    @pytest.mark.parametrize(
        "resposta",
        [
            {},
            {"conquistas": []},
            {"conquistas": "Criei APIs."},
            {"conquistas": ["Criei APIs.", "  "]},
            {"conquistas": [1]},
            {"conquistas": ["Criei APIs."], "contexto": 5},
        ],
    )
    def test_resposta_fora_do_formato_gera_erro(self, resposta):
        with pytest.raises(ValueError, match="conquistas"):
            _ajustar(_cliente(resposta))


class TestAjustadorExperienciaOpenAIClientRefinar:
    def test_devolve_conquistas_e_contexto_novos_preservando_a_identificacao(self):
        resultado = _refinar(_cliente(RESPOSTA))

        assert resultado == ExperienciaAdaptada(
            cargo="Dev",
            empresa="TechCorp",
            periodo="2022 - Atual",
            conquistas=("Desenvolvi APIs em Java.", "Reduzi o tempo de resposta em 40%."),
            contexto="Na TechCorp, atuei na plataforma de pagamentos.",
        )

    def test_prompt_do_usuario_traz_as_conquistas_e_o_contexto_atuais(self):
        cliente = _cliente(RESPOSTA)

        _refinar(cliente, idioma="en")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "- Criei APIs." in usuario
        assert "- Reduzi custos." in usuario
        assert "Empresa de pagamentos." in usuario
        assert "Vaga Java sênior" in usuario
        assert "inglês" in usuario

    def test_resposta_fora_do_formato_gera_erro(self):
        with pytest.raises(ValueError, match="conquistas"):
            _refinar(_cliente({"conquistas": []}))


class TestAjustadorExperienciaOpenAIClientCargoAlvo:
    def test_ajustar_envia_o_cargo_alvo_no_prompt_do_usuario(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, cargo_alvo="Code Reviewer")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Cargo-alvo (título da vaga): Code Reviewer" in usuario

    def test_refinar_envia_o_cargo_alvo_no_prompt_do_usuario(self):
        cliente = _cliente(RESPOSTA)

        _refinar(cliente, cargo_alvo="Code Reviewer")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Cargo-alvo (título da vaga): Code Reviewer" in usuario

    def test_sem_cargo_alvo_o_prompt_nao_cita_o_cargo_alvo(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Cargo-alvo" not in usuario


class TestAjustadorExperienciaOpenAIClientDiretrizes:
    def test_prompt_de_sistema_traz_as_regras_de_cargo_alvo_tecnologias_e_responsabilidades(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"]
        assert "Use o cargo-alvo para escolher a ênfase e o vocabulário" in sistema
        assert "Não acrescente tecnologias além das que estão no texto e das trocas indicadas" in sistema
        assert "responsabilidade essencial da vaga" in sistema
        assert "comum ao cargo desta experiência" in sistema
        assert "atípicas para o cargo" in sistema
        assert "não invente métricas para elas" in sistema

    def test_troca_indica_a_tecnologia_nova_e_pede_citacao_explicita_no_contexto(self):
        cliente = _cliente(RESPOSTA)
        diretrizes = DiretrizesExperiencia(trocar=(EquivalenciaTecnologia(original="React", alvo="Angular"),))

        _ajustar(cliente, diretrizes=diretrizes)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Use Angular no lugar de React" in usuario
        assert "cite Angular de forma explícita no contexto" in usuario
        assert "inclua Angular nas skills no lugar de React" in usuario

    def test_manutencao_pede_citacao_explicita_da_tecnologia_original(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, diretrizes=DiretrizesExperiencia(manter=("React",)))

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Mantenha React" in usuario
        assert "cite React de forma explícita no contexto" in usuario

    def test_sem_diretrizes_o_prompt_nao_traz_ajustes_de_tecnologia(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Ajustes de tecnologia" not in usuario

    def test_refinar_mantem_as_tecnologias_ja_citadas(self):
        cliente = _cliente(RESPOSTA)

        _refinar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Mantenha as tecnologias já citadas nas conquistas, no contexto, nas responsabilidades e nas skills atuais" in usuario


class TestAjustadorExperienciaOpenAIClientRefino:
    def test_refinar_usa_o_foco_com_vaga_da_tentativa_e_as_sugestoes_anteriores(self):
        cliente = _cliente(RESPOSTA)
        refino = PedidoRefino(tentativa=2, sugestoes_anteriores=("- Versão anterior.",))

        _refinar(cliente, refino=refino)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Foco desta versão: impacto e resultados" in usuario
        assert "Não repita estas versões já sugeridas" in usuario
        assert "- Versão anterior." in usuario

    def test_primeira_tentativa_foca_na_aderencia_a_vaga(self):
        cliente = _cliente(RESPOSTA)

        _refinar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Foco desta versão: aderência à vaga" in usuario
        assert "Não repita" not in usuario


CONQUISTAS_DO_BANCO = (
    "Reduzi o tempo de deploy com pipeline automatizado.",
    "Atuei com o cliente na entrega de um MVP.",
    "Liderei a migração do banco de dados.",
)


class TestAjustadorExperienciaOpenAIClientConquistasDoBanco:
    def test_prompt_do_usuario_traz_as_conquistas_cadastradas(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, conquistas=CONQUISTAS_DO_BANCO)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Conquistas cadastradas pelo usuário" in usuario
        assert all(f"- {conquista}" in usuario for conquista in CONQUISTAS_DO_BANCO)
        assert "Fiz APIs em Java." in usuario

    def test_prompt_do_usuario_pede_de_3_a_5_conquistas_as_mais_aderentes_a_vaga(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, conquistas=CONQUISTAS_DO_BANCO)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Escolha de 3 a 5 delas" in usuario
        assert "as mais aderentes à vaga e ao cargo-alvo" in usuario
        assert "com a mais relevante primeiro" in usuario

    def test_prompt_do_usuario_proibe_acrescentar_fato_e_numero_novo(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, conquistas=CONQUISTAS_DO_BANCO)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "sem acrescentar fato, número, resultado, tecnologia ou prática que a conquista não tenha" in usuario
        assert "nunca proponha número novo" in usuario

    def test_prompt_do_usuario_trata_menos_de_3_conquistas_e_conquistas_sem_relacao_com_a_vaga(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente, conquistas=CONQUISTAS_DO_BANCO[:1])

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Se houver menos de 3 conquistas cadastradas, use todas" in usuario
        assert "complete as demais a partir da descrição original" in usuario
        assert "escolha as 3 mais próximas, sem forçar uma relação inexistente" in usuario

    def test_sem_conquistas_cadastradas_o_prompt_nao_traz_o_bloco_nem_a_regra(self):
        cliente = _cliente(RESPOSTA)

        _ajustar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Conquistas cadastradas pelo usuário" not in usuario
        assert "Escolha de 3 a 5 delas" not in usuario

    def test_conquistas_sem_descricao_chamam_a_ia(self):
        cliente = _cliente(RESPOSTA)

        resultado = _ajustar(cliente, descricao="  ", conquistas=CONQUISTAS_DO_BANCO)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Descrição original: (não informada)" in usuario
        assert resultado.conquistas == tuple(RESPOSTA["conquistas"])

    def test_refinar_nao_traz_o_bloco_de_conquistas_cadastradas(self):
        cliente = _cliente(RESPOSTA)

        _refinar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Conquistas cadastradas pelo usuário" not in usuario


RESPOSTA_COMPLETA = {
    **RESPOSTA,
    "responsabilidades": ["Projetar APIs.", "Testar entregas.", "Revisar código."],
    "skills": ["Java", "PostgreSQL"],
}


class TestAjustadorExperienciaOpenAIClientQuatroBlocos:
    def test_devolve_os_quatro_blocos_em_uma_unica_chamada(self):
        cliente = _cliente(RESPOSTA_COMPLETA)

        resultado = _ajustar(cliente, descricao="Fiz APIs em Java com PostgreSQL.")

        assert resultado.responsabilidades == ("Projetar APIs.", "Testar entregas.", "Revisar código.")
        assert resultado.skills == ("Java", "PostgreSQL")
        assert resultado.conquistas == ("Desenvolvi APIs em Java.", "Reduzi o tempo de resposta em 40%.")
        assert cliente.solicitar_json.call_count == 1

    def test_prompt_de_sistema_define_o_formato_e_os_limites_dos_quatro_blocos(self):
        cliente = _cliente(RESPOSTA_COMPLETA)

        _ajustar(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"]
        assert '"responsabilidades"' in sistema
        assert '"skills"' in sistema
        assert "Responsabilidades: de 3 a 5" in sistema

    def test_responsabilidades_e_skills_ausentes_viram_listas_vazias(self):
        resultado = _ajustar(_cliente(RESPOSTA))

        assert (resultado.responsabilidades, resultado.skills) == ((), ())

    def test_listas_com_mais_de_cinco_itens_sao_cortadas(self):
        resposta = {**RESPOSTA_COMPLETA, "responsabilidades": [f"Item {n}." for n in range(8)]}

        resultado = _ajustar(_cliente(resposta))

        assert len(resultado.responsabilidades) == 5

    @pytest.mark.parametrize(
        "resposta",
        [
            {**RESPOSTA_COMPLETA, "responsabilidades": "texto solto"},
            {**RESPOSTA_COMPLETA, "skills": ["Java", ""]},
        ],
    )
    def test_blocos_novos_fora_do_formato_geram_erro(self, resposta):
        with pytest.raises(ValueError):
            _ajustar(_cliente(resposta))

    def test_prompt_do_usuario_traz_os_blocos_cadastrados_no_perfil(self):
        cliente = _cliente(RESPOSTA_COMPLETA)
        experiencia = ExperienciaParaAvaliacao(
            cargo="Dev", empresa="TechCorp", periodo="2022", descricao="",
            contexto="ERP financeiro.", responsabilidades=("Projetar telas",), skills=("Java", "Flyway"),
        )

        AjustadorExperienciaOpenAIClient(cliente).ajustar(experiencia, _contexto(), DiretrizesExperiencia())

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Contexto cadastrado: ERP financeiro." in usuario
        assert "Projetar telas" in usuario
        assert "Skills cadastradas: Java, Flyway" in usuario

    def test_so_com_blocos_cadastrados_chama_a_ia(self):
        cliente = _cliente(RESPOSTA_COMPLETA)
        experiencia = ExperienciaParaAvaliacao(
            cargo="Dev", empresa="TechCorp", periodo="2022", descricao="", skills=("Java",)
        )

        AjustadorExperienciaOpenAIClient(cliente).ajustar(experiencia, _contexto(), DiretrizesExperiencia())

        cliente.solicitar_json.assert_called_once()

    def test_refinar_traz_responsabilidades_e_skills_atuais_e_devolve_os_quatro_blocos(self):
        cliente = _cliente(RESPOSTA_COMPLETA)
        atual = ExperienciaAdaptada(
            cargo="Dev", empresa="TechCorp", periodo="2022", conquistas=("Criei APIs.",),
            contexto="Empresa de pagamentos.", responsabilidades=("Projetar telas.",), skills=("Java",),
        )

        resultado = AjustadorExperienciaOpenAIClient(cliente).refinar(atual, _contexto(), PedidoRefino())

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Projetar telas." in usuario
        assert "Skills atuais: Java" in usuario
        assert resultado.skills == ("Java", "PostgreSQL")
