from jobsync.curriculo.domain.alocador_de_conquistas import AlocadorDeConquistas
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao


def _experiencia(*conquistas: str) -> ExperienciaParaAvaliacao:
    return ExperienciaParaAvaliacao(descricao="Texto.", conquistas=conquistas)


def _sem_afinidade(conquista: str, indice: int) -> float:
    return 0.0


class TestAlocadorDeConquistas:
    def test_conquista_unica_fica_no_cargo_de_origem(self):
        experiencias = [_experiencia("Reduzi o tempo de resposta em 40%."), _experiencia("Liderei 5 pessoas.")]

        alocacao = AlocadorDeConquistas().alocar(experiencias, _sem_afinidade)

        assert alocacao == {0: ("Reduzi o tempo de resposta em 40%.",), 1: ("Liderei 5 pessoas.",)}

    def test_a_mesma_conquista_em_dois_cargos_fica_so_no_de_maior_afinidade(self):
        repetida = "Reduzi o tempo de resposta das APIs em 40%."
        experiencias = [_experiencia(repetida), _experiencia(repetida, "Liderei 5 pessoas.")]

        alocacao = AlocadorDeConquistas().alocar(
            experiencias, lambda conquista, indice: 1.0 if indice == 1 else 0.0
        )

        assert alocacao == {0: (), 1: (repetida, "Liderei 5 pessoas.")}

    def test_empate_de_afinidade_decide_pela_posicao_de_origem(self):
        repetida = "Reduzi o tempo de resposta das APIs em 40%."
        experiencias = [_experiencia(repetida), _experiencia(repetida)]

        alocacao = AlocadorDeConquistas().alocar(experiencias, _sem_afinidade)

        assert alocacao == {0: (repetida,), 1: ()}

    def test_conquistas_parecidas_contam_como_a_mesma(self):
        experiencias = [
            _experiencia("Reduzi o tempo de resposta das APIs em 40%."),
            _experiencia("Reduzi em 40% o tempo de resposta das APIs."),
        ]

        alocacao = AlocadorDeConquistas().alocar(experiencias, _sem_afinidade)

        assert alocacao[1] == ()
        assert len(alocacao[0]) == 1

    def test_a_ordem_das_conquistas_de_cada_cargo_e_preservada(self):
        experiencias = [_experiencia("Primeira.", "Segunda.", "Terceira.")]

        alocacao = AlocadorDeConquistas().alocar(experiencias, _sem_afinidade)

        assert alocacao[0] == ("Primeira.", "Segunda.", "Terceira.")

    def test_repeticao_dentro_do_mesmo_cargo_e_mantida(self):
        experiencias = [_experiencia("Entreguei APIs.", "Entreguei APIs.")]

        alocacao = AlocadorDeConquistas().alocar(experiencias, _sem_afinidade)

        assert alocacao[0] == ("Entreguei APIs.", "Entreguei APIs.")
