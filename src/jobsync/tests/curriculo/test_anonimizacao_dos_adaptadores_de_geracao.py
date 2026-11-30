from unittest.mock import Mock

from jobsync.curriculo import (
    ContextoVaga,
    DiretrizesExperiencia,
    ExperienciaParaAvaliacao,
    SecaoCurriculo,
    TipoSecao,
)
from jobsync.curriculo.adapters.ajustador_experiencia_openai_client import AjustadorExperienciaOpenAIClient
from jobsync.curriculo.adapters.ajustador_texto_client import AjustadorTextoClient
from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_para_envio
from jobsync.curriculo.adapters.identificador_equivalencias_openai_client import (
    IdentificadorEquivalenciasOpenAIClient,
)
from jobsync.curriculo.adapters.identificador_lacunas_openai_client import IdentificadorLacunasOpenAIClient
from jobsync.curriculo.domain.lacuna_da_vaga import HistoricoDoCandidato
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

TEXTO_PESSOAL = "Maria Souza (maria@example.com, linkedin.com/in/maria) trabalha com Java."


def _contexto(termos_pessoais=("Maria Souza", "maria@example.com", "linkedin.com/in/maria")) -> ContextoVaga:
    requisito = RequisitoTecnico(
        nome="Java",
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
    )
    return ContextoVaga(
        descricao_vaga="Vaga de backend em Java.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="Vaga"),
        termos_pessoais=termos_pessoais,
    )


def _cliente(resposta: dict) -> Mock:
    cliente = Mock(spec=ClienteOpenAI)
    cliente.solicitar_json.return_value = resposta
    return cliente


def _prompt(cliente: Mock) -> str:
    return cliente.solicitar_json.call_args.kwargs["prompt_usuario"]


def _sem_dados_pessoais(prompt: str) -> None:
    for termo in ("Maria", "Souza", "maria@example.com", "linkedin.com/in/maria"):
        assert termo not in prompt
    assert "Java" in prompt


class TestAnonimizarParaEnvio:
    def test_remove_nome_email_e_link_do_candidato(self):
        resultado = anonimizar_para_envio(TEXTO_PESSOAL, _contexto())

        assert "Maria" not in resultado
        assert "maria@example.com" not in resultado
        assert "Java" in resultado

    def test_sem_termos_pessoais_ainda_remove_email(self):
        resultado = anonimizar_para_envio(TEXTO_PESSOAL, _contexto(termos_pessoais=()))

        assert "maria@example.com" not in resultado


class TestAnonimizacaoDoAjustadorDeTexto:
    def test_o_prompt_nao_traz_dados_pessoais_da_secao(self):
        cliente = _cliente({"conteudo_ajustado": "Texto ajustado"})
        secao = SecaoCurriculo(TipoSecao.PERFIL, "Perfil", TEXTO_PESSOAL)

        AjustadorTextoClient(cliente_openai=cliente).ajustar_secao(secao=secao, contexto=_contexto())

        _sem_dados_pessoais(_prompt(cliente))


class TestAnonimizacaoDoAjustadorDeExperiencia:
    def test_o_prompt_nao_traz_dados_pessoais_da_experiencia(self):
        cliente = _cliente({"contexto": "ok", "responsabilidades": [], "conquistas": ["Entreguei"], "skills": []})
        experiencia = ExperienciaParaAvaliacao(descricao=TEXTO_PESSOAL, cargo="Dev", empresa="Acme")

        AjustadorExperienciaOpenAIClient(cliente_openai=cliente).ajustar(
            experiencia, _contexto(), DiretrizesExperiencia()
        )

        _sem_dados_pessoais(_prompt(cliente))


class TestAnonimizacaoDoIdentificadorDeEquivalencias:
    def test_o_prompt_nao_traz_dados_pessoais_das_experiencias(self):
        cliente = _cliente({"equivalencias": []})
        experiencia = ExperienciaParaAvaliacao(descricao=TEXTO_PESSOAL, cargo="Dev")

        IdentificadorEquivalenciasOpenAIClient(cliente_openai=cliente).identificar((experiencia,), _contexto())

        _sem_dados_pessoais(_prompt(cliente))


class TestAnonimizacaoDoIdentificadorDeLacunas:
    def test_o_prompt_nao_traz_dados_pessoais_do_historico(self):
        cliente = _cliente({"lacunas": []})
        historico = HistoricoDoCandidato(
            resumo=TEXTO_PESSOAL,
            experiencias=(ExperienciaParaAvaliacao(descricao=TEXTO_PESSOAL, cargo="Dev"),),
            tecnologias=("Java",),
        )

        IdentificadorLacunasOpenAIClient(cliente_openai=cliente).identificar(historico, _contexto())

        _sem_dados_pessoais(_prompt(cliente))
