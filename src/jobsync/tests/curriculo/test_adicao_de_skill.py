"""Testes das regras de domínio da adição rápida de skill do ATS (JOB-0050)."""
import pytest

from jobsync.curriculo.domain.adicao_de_skill import (
    LIMITE_DE_PALAVRAS_NOVAS,
    ExperienciaParaEncaixe,
    PropostaDeEncaixe,
    reescrita_so_acrescenta_a_skill,
)
from jobsync.curriculo.domain.elucidacao import numeros_do_texto


class TestReescritaSoAcrescentaASkill:
    @pytest.mark.parametrize(
        "original, reescrita, skill",
        [
            ("Mantive APIs de pagamento.", "Mantive APIs de pagamento usando Redis.", "Redis"),
            ("Mantive APIs de pagamento.", "Mantive APIs de pagamento com cache em Redis.", "redis"),
            ("Desenvolvi serviços.", "Desenvolvi serviços em Apache Kafka.", "Apache Kafka"),
            ("Reduzi custos em 20%.", "Reduzi custos em 20% com AWS.", "AWS"),
            ("Mantive APIs.", "Mantive APIs REST na AWS, com foco em disponibilidade.", "AWS"),
        ],
    )
    def test_aceita_quando_preserva_o_original_e_acrescenta_a_skill(self, original, reescrita, skill):
        assert reescrita_so_acrescenta_a_skill(original, reescrita, skill) is True

    @pytest.mark.parametrize(
        "original, reescrita, skill",
        [
            ("Mantive APIs de pagamento.", "Mantive APIs de pagamento Redis.", "Redis"),
            ("Mantive APIs.", "Mantive Redis APIs.", "Redis"),
            ("Mantive APIs de pagamento.", "Mantive APIs de pagamento. Redis.", "Redis"),
            ("Participei de reuniões.", "Participei de reuniões, Redis.", "Redis"),
        ],
    )
    def test_recusa_a_skill_inserida_sem_um_conector_que_a_encaixe_na_frase(self, original, reescrita, skill):
        assert reescrita_so_acrescenta_a_skill(original, reescrita, skill) is False

    @pytest.mark.parametrize(
        "original, reescrita, skill",
        [
            ("Mantive APIs.", "Mantive APIs com o Redis.", "Redis"),
            ("Maintained APIs.", "Maintained APIs using Redis.", "Redis"),
            ("Mantive APIs.", "Mantive APIs através de Redis.", "Redis"),
        ],
    )
    def test_aceita_a_skill_introduzida_por_conector_ou_por_conector_e_artigo(self, original, reescrita, skill):
        assert reescrita_so_acrescenta_a_skill(original, reescrita, skill) is True

    def test_recusa_quando_o_original_ja_cita_a_skill(self):
        original = "Mantive APIs com Redis."

        assert reescrita_so_acrescenta_a_skill(original, "Mantive APIs com Redis em produção, com Redis.", "Redis") is False

    def test_recusa_quando_a_skill_nao_aparece(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs.", "Mantive APIs de pagamento.", "Redis") is False

    def test_recusa_quando_nada_foi_acrescentado(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs com Redis.", "Mantive APIs com Redis.", "Redis") is False

    def test_recusa_numero_que_o_original_nao_tinha(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs.", "Mantive APIs com Redis para 500 usuários.", "Redis") is False

    @pytest.mark.parametrize("skill", ["S3", "EC2", "OAuth2"])
    def test_aceita_o_numero_que_faz_parte_do_nome_da_skill(self, skill):
        assert reescrita_so_acrescenta_a_skill("Armazenei arquivos.", f"Armazenei arquivos em {skill}.", skill) is True

    def test_aceita_numero_que_o_original_ja_tinha(self):
        assert reescrita_so_acrescenta_a_skill("Atendi 1.000 usuários.", "Atendi 1.000 usuários com Redis.", "Redis") is True

    def test_recusa_quando_uma_palavra_do_original_some(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs de pagamento.", "Mantive APIs usando Redis.", "Redis") is False

    def test_recusa_quando_a_ordem_das_palavras_muda(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs de pagamento.", "APIs de pagamento Mantive Redis.", "Redis") is False

    def test_recusa_acima_do_limite_de_palavras_novas(self):
        novas = " ".join(f"palavra{letra}" for letra in "abcdefgh"[:LIMITE_DE_PALAVRAS_NOVAS])

        assert reescrita_so_acrescenta_a_skill("Mantive APIs.", f"Mantive APIs {novas} com Redis.", "Redis") is False

    def test_aceita_exatamente_no_limite_de_palavras_novas(self):
        novas = " ".join(f"palavra{letra}" for letra in "abcdefgh"[: LIMITE_DE_PALAVRAS_NOVAS - 2])

        assert reescrita_so_acrescenta_a_skill("Mantive APIs.", f"Mantive APIs {novas} com Redis.", "Redis") is True

    def test_ignora_caixa_acento_e_pontuacao(self):
        assert reescrita_so_acrescenta_a_skill("Mantive serviços!", "MANTIVE SERVICOS, com Redis", "redis") is True

    @pytest.mark.parametrize("original, skill", [("", "Redis"), ("   ", "Redis"), ("Mantive APIs.", ""), ("Mantive APIs.", "  ")])
    def test_recusa_original_ou_skill_vazios(self, original, skill):
        assert reescrita_so_acrescenta_a_skill(original, "Mantive APIs com Redis.", skill) is False

    def test_a_skill_precisa_ser_palavra_inteira(self):
        assert reescrita_so_acrescenta_a_skill("Mantive APIs.", "Mantive APIs com Redisson.", "Redis") is False


class TestModelos:
    def test_experiencia_para_encaixe_guarda_as_responsabilidades(self):
        experiencia = ExperienciaParaEncaixe(1, "Dev", "Acme", ("Mantive APIs.",))

        assert experiencia.responsabilidades == ("Mantive APIs.",)

    def test_indice_negativo_levanta_erro(self):
        with pytest.raises(ValueError):
            ExperienciaParaEncaixe(-1, "Dev", "Acme", ())

    def test_proposta_com_indice_negativo_levanta_erro(self):
        with pytest.raises(ValueError):
            PropostaDeEncaixe(0, -1, "a", "b")

    def test_proposta_com_reescrita_vazia_levanta_erro(self):
        with pytest.raises(ValueError):
            PropostaDeEncaixe(0, 0, "a", "  ")


class TestNumerosDoTexto:
    def test_ignora_separadores_de_milhar_e_decimal(self):
        assert numeros_do_texto("1.000 usuários e 2,5 anos") == {"1000", "25"}
