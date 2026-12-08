import pytest

from jobsync.curriculo.domain.voz_verbal import Pessoa, Tempo, Voz, classificar


class TestClassificar:
    @pytest.mark.parametrize(
        ("frase", "tempo", "pessoa"),
        [
            ("Desenvolvi APIs REST em Java", Tempo.PASSADO, Pessoa.PRIMEIRA),
            ("Reduzi o tempo de resposta em 30%", Tempo.PASSADO, Pessoa.PRIMEIRA),
            ("Desenvolveu a integração com o ERP", Tempo.PASSADO, Pessoa.TERCEIRA),
            ("Liderou a migração para microsserviços", Tempo.PASSADO, Pessoa.TERCEIRA),
            ("Desenvolve APIs REST em Java", Tempo.PRESENTE, Pessoa.TERCEIRA),
            ("Desenvolvo APIs REST em Java", Tempo.PRESENTE, Pessoa.PRIMEIRA),
            ("Lidera a equipe de integração", Tempo.PRESENTE, Pessoa.TERCEIRA),
            ("Developed REST APIs in Java", Tempo.PASSADO, Pessoa.INDEFINIDA),
            ("Built a billing service", Tempo.PASSADO, Pessoa.INDEFINIDA),
            ("Develops REST APIs in Java", Tempo.PRESENTE, Pessoa.INDEFINIDA),
            ("Lead the integration team", Tempo.PRESENTE, Pessoa.INDEFINIDA),
        ],
    )
    def test_le_tempo_e_pessoa_pelo_primeiro_verbo(self, frase, tempo, pessoa):
        resultado = classificar(frase)

        assert resultado is not None
        assert resultado.voz == Voz.ATIVA
        assert resultado.tempo == tempo
        assert resultado.pessoa == pessoa

    @pytest.mark.parametrize(
        "frase",
        [
            "Foi desenvolvida a integração com o ERP",
            "Fui responsável pelo desenvolvimento das APIs",
            "Was responsible for the billing service",
            "Were developed three new modules",
        ],
    )
    def test_detecta_voz_passiva(self, frase):
        assert classificar(frase).voz == Voz.PASSIVA

    @pytest.mark.parametrize(
        "frase",
        ["Eu desenvolvi as APIs", "Nós migramos o banco", "I built the service", "Ele liderou a equipe", "We migrated the stack"],
    )
    def test_detecta_sujeito_explicito(self, frase):
        assert classificar(frase).voz == Voz.COM_SUJEITO

    @pytest.mark.parametrize(
        "frase",
        ["Plataforma de contas a receber", "Atendimento a clientes corporativos", "30% menos incidentes", "", "   "],
    )
    def test_frase_sem_verbo_de_acao_nao_e_classificada(self, frase):
        assert classificar(frase) is None

    def test_ignora_marcador_e_caixa(self):
        assert classificar("- desenvolvi APIs").tempo == Tempo.PASSADO
        assert classificar("• DESENVOLVEU APIs").tempo == Tempo.PASSADO

    def test_ignora_acento(self):
        assert classificar("Implementei a automação").tempo == Tempo.PASSADO
