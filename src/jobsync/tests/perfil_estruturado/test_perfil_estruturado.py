"""Testes de invariantes das entidades do Perfil Estruturado."""

import pytest

from jobsync.perfil_estruturado.domain.exceptions import ExperienciaNaoEncontrada
from jobsync.perfil_estruturado import (
    Certificacao,
    Conquista,
    DadosPerfilExtraidos,
    ExperienciaProfissional,
    FormacaoAcademica,
    Idioma,
    NivelIdioma,
    OrigemConquista,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
)


def _perfil_estruturado(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="matheus",
        nome_completo="Matheus Henrique Moreira",
        email="matheus@example.com",
        linkedin="linkedin.com/in/matheus",
        resumo_profissional="Product Manager com experiência em SaaS.",
        experiencias=(),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=(),
    )
    dados.update(overrides)
    return PerfilEstruturado(**dados)


class TestExperienciaProfissional:
    def test_criar_valida(self):
        exp = ExperienciaProfissional(
            empresa="TechCorp", cargo="Eng. de Software", periodo="2020 - Atual", descricao="Backend."
        )
        assert exp.empresa == "TechCorp"

    def test_empresa_vazia_levanta_erro(self):
        with pytest.raises(ValueError):
            ExperienciaProfissional(empresa="", cargo="Eng.", periodo="2020", descricao="x")

    def test_cargo_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            ExperienciaProfissional(empresa="TechCorp", cargo="", periodo="2020", descricao="x")


class TestFormacaoAcademica:
    def test_criar_valida(self):
        formacao = FormacaoAcademica(instituicao="USP", curso="Ciência da Computação", periodo="2016-2020")
        assert formacao.instituicao == "USP"

    def test_instituicao_vazia_levanta_erro(self):
        with pytest.raises(ValueError):
            FormacaoAcademica(instituicao="", curso="ADS", periodo="2020")

    def test_curso_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            FormacaoAcademica(instituicao="USP", curso="", periodo="2020")


class TestCertificacao:
    def test_criar_valida(self):
        cert = Certificacao(nome="AWS Certified", instituicao="Amazon", ano="2023")
        assert cert.nome == "AWS Certified"

    def test_nome_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            Certificacao(nome="", instituicao="Amazon", ano="2023")


class TestIdioma:
    def test_criar_valido(self):
        idioma = Idioma(idioma="Inglês", nivel=NivelIdioma.AVANCADO)
        assert idioma.nivel == NivelIdioma.AVANCADO

    def test_idioma_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            Idioma(idioma="", nivel=NivelIdioma.BASICO)


class TestPerfilEstruturado:
    def test_criar_perfil_valido_com_listas_vazias(self):
        perfil = _perfil_estruturado()

        assert perfil.perfil_identificador == "matheus"
        assert perfil.experiencias == ()

    def test_criar_perfil_com_multiplas_entradas(self):
        perfil = _perfil_estruturado(
            experiencias=(
                ExperienciaProfissional("TechCorp", "Eng.", "2020-2022", "Backend"),
                ExperienciaProfissional("OutraEmpresa", "Sr Eng.", "2022-Atual", "Full stack"),
            ),
            idiomas=(Idioma("Inglês", NivelIdioma.FLUENTE),),
            tecnologias=("Python", "Docker"),
        )

        assert len(perfil.experiencias) == 2
        assert perfil.tecnologias == ("Python", "Docker")

    def test_identificador_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            _perfil_estruturado(perfil_identificador="")

    def test_nome_completo_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            _perfil_estruturado(nome_completo="")

    def test_email_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            _perfil_estruturado(email="")


class TestDadosPerfilExtraidos:
    def test_criar_sem_identificador(self):
        dados = DadosPerfilExtraidos(
            nome_completo="",
            email="",
            linkedin="",
            resumo_profissional="",
            experiencias=(),
            formacoes=(),
            certificacoes=(),
            idiomas=(),
            tecnologias=(),
        )

        assert dados.nome_completo == ""
        assert not hasattr(dados, "perfil_identificador")


def _experiencia(*conquistas: Conquista) -> ExperienciaProfissional:
    return ExperienciaProfissional(
        empresa="TechCorp", cargo="Eng. de Software", periodo="2020 - Atual", descricao="Backend.",
        conquistas=conquistas,
    )


class TestConquista:
    def test_origem_padrao_e_manual(self):
        assert Conquista("Reduzi o tempo de deploy.").origem == OrigemConquista.MANUAL

    def test_texto_vazio_levanta_erro(self):
        with pytest.raises(ValueError, match="conquista"):
            Conquista("   ")

    def test_texto_e_normalizado_sem_espacos_nas_pontas(self):
        assert Conquista("  Reduzi o tempo de deploy.  ").texto == "Reduzi o tempo de deploy."


class TestConquistasDaExperiencia:
    def test_experiencia_sem_conquistas_por_padrao(self):
        exp = ExperienciaProfissional("TechCorp", "Eng.", "2020", "Backend.")

        assert exp.conquistas == ()

    def test_conquistas_iguais_apos_normalizacao_levantam_erro(self):
        with pytest.raises(ValueError, match="duplicad"):
            _experiencia(Conquista("Reduzi o tempo de deploy."), Conquista("reduzi o tempo de DEPLOY"))

    def test_conquistas_parecidas_com_encontra_parafrase_com_caixa_e_acento(self):
        existente = Conquista("Reduzi o tempo de deploy em 40% com pipeline automatizado.")
        exp = _experiencia(existente, Conquista("Liderei a migração do banco de dados."))

        parecidas = exp.conquistas_parecidas_com("REDUZI o tempo de deploy com o pipeline automatizado")

        assert parecidas == (existente,)

    def test_conquistas_parecidas_com_nao_encontra_conquista_distinta(self):
        exp = _experiencia(Conquista("Liderei a migração do banco de dados."))

        assert exp.conquistas_parecidas_com("Construí uma API de pagamentos.") == ()


class TestComConquistaNaExperiencia:
    def _perfil_com_duas_experiencias(self) -> PerfilEstruturado:
        return _perfil_estruturado(
            experiencias=(
                _experiencia(Conquista("Reduzi o tempo de deploy.")),
                ExperienciaProfissional("Outra", "Dev", "2018", "Serviços em Go."),
            )
        )

    def test_devolve_um_perfil_novo_com_a_conquista_no_fim_da_experiencia_escolhida(self):
        perfil = self._perfil_com_duas_experiencias()
        nova = Conquista("Atuei com o cliente em um MVP.", OrigemConquista.RESPOSTA_PERGUNTA)

        atualizado = perfil.com_conquista_na_experiencia(1, nova)

        assert atualizado.experiencias[1].conquistas == (nova,)
        assert atualizado.experiencias[0] == perfil.experiencias[0]

    def test_nao_altera_o_perfil_original(self):
        perfil = self._perfil_com_duas_experiencias()

        perfil.com_conquista_na_experiencia(0, Conquista("Entreguei um MVP."))

        assert len(perfil.experiencias[0].conquistas) == 1

    def test_mantem_as_conquistas_existentes_da_experiencia(self):
        perfil = self._perfil_com_duas_experiencias()

        atualizado = perfil.com_conquista_na_experiencia(0, Conquista("Entreguei um MVP."))

        assert [c.texto for c in atualizado.experiencias[0].conquistas] == [
            "Reduzi o tempo de deploy.",
            "Entreguei um MVP.",
        ]

    @pytest.mark.parametrize("indice", [-1, 2, 10])
    def test_indice_fora_das_experiencias_levanta_erro(self, indice):
        with pytest.raises(ExperienciaNaoEncontrada):
            self._perfil_com_duas_experiencias().com_conquista_na_experiencia(indice, Conquista("Qualquer."))

    def test_conquista_duplicada_na_experiencia_levanta_erro(self):
        with pytest.raises(ValueError, match="duplicadas"):
            self._perfil_com_duas_experiencias().com_conquista_na_experiencia(
                0, Conquista("reduzi o TEMPO de deploy")
            )


def _skills(*nomes: str) -> tuple[Skill, ...]:
    return tuple(Skill(nome, OrigemSkill.INFORMADA) for nome in nomes)


def _experiencia_com_blocos(**overrides) -> ExperienciaProfissional:
    dados = dict(empresa="Starian", cargo="Dev", periodo="2024 - Atual", descricao="")
    dados.update(overrides)
    return ExperienciaProfissional(**dados)


class TestBlocosDaExperiencia:
    def test_blocos_novos_sao_vazios_por_padrao(self):
        experiencia = _experiencia_com_blocos()

        assert experiencia.contexto == ""
        assert experiencia.responsabilidades == ()
        assert experiencia.skills == ()

    def test_normaliza_espacos_nas_pontas_dos_blocos(self):
        experiencia = _experiencia_com_blocos(
            contexto="  ERP financeiro.  ", responsabilidades=(" Projetar telas ",), skills=_skills(" Java ")
        )

        assert experiencia.contexto == "ERP financeiro."
        assert experiencia.responsabilidades == ("Projetar telas",)
        assert experiencia.nomes_das_skills == ("Java",)

    def test_responsabilidade_vazia_levanta_erro(self):
        with pytest.raises(ValueError, match="responsabilidade"):
            _experiencia_com_blocos(responsabilidades=("Projetar", "  "))

    def test_skill_vazia_levanta_erro(self):
        with pytest.raises(ValueError, match="skill"):
            _experiencia_com_blocos(skills=_skills("Java", ""))

    def test_skills_repetidas_ignorando_caixa_levantam_erro(self):
        with pytest.raises(ValueError, match="duplicadas"):
            _experiencia_com_blocos(skills=_skills("Java", "java"))

    def test_skills_c_e_c_sustenido_nao_sao_duplicadas(self):
        experiencia = _experiencia_com_blocos(skills=_skills("C", "C#", "C++"))

        assert experiencia.nomes_das_skills == ("C", "C#", "C++")

    def test_experiencia_legada_tem_descricao_e_nenhum_bloco(self):
        assert _experiencia_com_blocos(descricao="Backend em Java.").eh_legada is True

    @pytest.mark.parametrize(
        "bloco",
        [
            {"contexto": "ERP."},
            {"responsabilidades": ("Projetar",)},
            {"skills": _skills("Java")},
        ],
    )
    def test_experiencia_com_algum_bloco_nao_e_legada(self, bloco):
        assert _experiencia_com_blocos(descricao="Backend.", **bloco).eh_legada is False

    def test_experiencia_com_conquistas_nao_e_legada(self):
        experiencia = _experiencia_com_blocos(descricao="Backend.", conquistas=(Conquista(texto="Reduzi custos"),))

        assert experiencia.eh_legada is False

    def test_experiencia_sem_descricao_nem_blocos_nao_e_legada(self):
        assert _experiencia_com_blocos().eh_legada is False


class TestSincroniaDeSkills:
    def test_tecnologias_ausentes_lista_skills_que_nao_constam_nas_gerais(self):
        perfil = _perfil_estruturado(
            experiencias=(_experiencia_com_blocos(skills=_skills("Java", "Flyway")),),
            tecnologias=("java", "SQL"),
        )

        assert perfil.tecnologias_ausentes() == ("Flyway",)

    def test_comparacao_ignora_caixa_e_espacos_extras(self):
        perfil = _perfil_estruturado(
            experiencias=(_experiencia_com_blocos(skills=_skills("Rest  APIs")),),
            tecnologias=("REST APIs",),
        )

        assert perfil.tecnologias_ausentes() == ()

    def test_skill_repetida_em_duas_experiencias_aparece_uma_vez(self):
        perfil = _perfil_estruturado(
            experiencias=(
                _experiencia_com_blocos(skills=_skills("Java", "React")),
                _experiencia_com_blocos(empresa="Outra", skills=_skills("react", "WildFly")),
            ),
        )

        assert perfil.tecnologias_ausentes() == ("Java", "React", "WildFly")

    def test_com_tecnologias_das_experiencias_inclui_no_fim_da_lista(self):
        perfil = _perfil_estruturado(
            experiencias=(_experiencia_com_blocos(skills=_skills("Java", "Flyway")),),
            tecnologias=("SQL", "Java"),
        )

        sincronizado = perfil.com_tecnologias_das_experiencias()

        assert sincronizado.tecnologias == ("SQL", "Java", "Flyway")
        assert perfil.tecnologias == ("SQL", "Java")

    def test_sem_skills_ausentes_devolve_o_mesmo_perfil(self):
        perfil = _perfil_estruturado(experiencias=(_experiencia_com_blocos(skills=_skills("Java")),), tecnologias=("Java",))

        assert perfil.com_tecnologias_das_experiencias() == perfil

    def test_nunca_remove_tecnologias_gerais(self):
        perfil = _perfil_estruturado(experiencias=(_experiencia_com_blocos(),), tecnologias=("Python",))

        assert perfil.com_tecnologias_das_experiencias().tecnologias == ("Python",)


class TestElucidacoesNaExperiencia:
    def _perfil(self) -> PerfilEstruturado:
        return _perfil_estruturado(
            experiencias=(
                _experiencia_com_blocos(
                    responsabilidades=("Manter APIs.",), skills=_skills("Java"), contexto="Time de pagamentos."
                ),
                _experiencia_com_blocos(empresa="Outra", cargo="QA"),
            )
        )

    def test_gravar_elucidacoes_no_perfil_e_verdadeiro_por_padrao(self):
        assert _perfil_estruturado().gravar_elucidacoes_no_perfil is True

    def test_adiciona_responsabilidade_no_fim_sem_mexer_nas_outras_experiencias(self):
        perfil = self._perfil()

        atualizado = perfil.com_responsabilidade_na_experiencia(0, "Usei Kafka para eventos.")

        assert atualizado.experiencias[0].responsabilidades == ("Manter APIs.", "Usei Kafka para eventos.")
        assert atualizado.experiencias[1] == perfil.experiencias[1]

    def test_responsabilidade_repetida_nao_duplica(self):
        atualizado = self._perfil().com_responsabilidade_na_experiencia(0, "  manter APIs ")

        assert atualizado.experiencias[0].responsabilidades == ("Manter APIs.",)

    def test_responsabilidade_vazia_levanta_erro(self):
        with pytest.raises(ValueError):
            self._perfil().com_responsabilidade_na_experiencia(0, "  ")

    def test_adiciona_skill_no_fim(self):
        atualizado = self._perfil().com_skill_na_experiencia(0, "Kafka", OrigemSkill.INFORMADA)

        assert atualizado.experiencias[0].nomes_das_skills == ("Java", "Kafka")

    def test_skill_repetida_por_chave_de_tecnologia_nao_duplica(self):
        atualizado = self._perfil().com_skill_na_experiencia(0, " java ", OrigemSkill.INFORMADA)

        assert atualizado.experiencias[0].nomes_das_skills == ("Java",)

    def test_contexto_novo_substitui_o_anterior(self):
        atualizado = self._perfil().com_contexto_na_experiencia(0, "Plataforma de pagamentos B2B.")

        assert atualizado.experiencias[0].contexto == "Plataforma de pagamentos B2B."

    def test_nao_altera_o_perfil_original(self):
        perfil = self._perfil()

        perfil.com_skill_na_experiencia(0, "Kafka", OrigemSkill.INFORMADA)

        assert perfil.experiencias[0].nomes_das_skills == ("Java",)

    @pytest.mark.parametrize("indice", [-1, 2, 10])
    def test_indice_fora_das_experiencias_levanta_erro(self, indice):
        perfil = self._perfil()

        with pytest.raises(ExperienciaNaoEncontrada):
            perfil.com_responsabilidade_na_experiencia(indice, "Algo.")
        with pytest.raises(ExperienciaNaoEncontrada):
            perfil.com_skill_na_experiencia(indice, "Kafka", OrigemSkill.INFORMADA)
        with pytest.raises(ExperienciaNaoEncontrada):
            perfil.com_contexto_na_experiencia(indice, "Algo.")

    def test_trocar_a_configuracao_devolve_perfil_novo(self):
        perfil = _perfil_estruturado()

        desligado = perfil.com_gravacao_de_elucidacoes(False)

        assert desligado.gravar_elucidacoes_no_perfil is False
        assert perfil.gravar_elucidacoes_no_perfil is True


class TestSubstituicaoDeResponsabilidade:
    def _perfil(self) -> PerfilEstruturado:
        return _perfil_estruturado(
            experiencias=(
                _experiencia_com_blocos(responsabilidades=("Manter APIs de pagamento.", "Revisar código.")),
                _experiencia_com_blocos(empresa="Outra", cargo="QA", responsabilidades=("Automatizar testes.",)),
            )
        )

    def test_tem_responsabilidade_ignora_caixa_acento_e_pontuacao(self):
        experiencia = self._perfil().experiencias[0]

        assert experiencia.tem_responsabilidade("manter apis de pagamento") is True
        assert experiencia.tem_responsabilidade("Outra coisa.") is False

    def test_substitui_a_responsabilidade_mantendo_a_posicao_e_as_outras(self):
        perfil = self._perfil()

        atualizado = perfil.com_responsabilidade_substituida(
            0, "Manter APIs de pagamento.", "Manter APIs de pagamento usando Redis."
        )

        assert atualizado.experiencias[0].responsabilidades == (
            "Manter APIs de pagamento usando Redis.",
            "Revisar código.",
        )
        assert atualizado.experiencias[1] == perfil.experiencias[1]

    def test_localiza_o_original_pelo_texto_normalizado(self):
        atualizado = self._perfil().com_responsabilidade_substituida(
            0, "revisar codigo", "Revisar código com Redis."
        )

        assert atualizado.experiencias[0].responsabilidades[1] == "Revisar código com Redis."

    def test_original_inexistente_levanta_erro(self):
        with pytest.raises(ValueError, match="Responsabilidade"):
            self._perfil().com_responsabilidade_substituida(0, "Texto que não existe.", "Novo.")

    def test_nao_altera_o_perfil_original(self):
        perfil = self._perfil()

        perfil.com_responsabilidade_substituida(0, "Revisar código.", "Revisar código com Redis.")

        assert perfil.experiencias[0].responsabilidades[1] == "Revisar código."

    @pytest.mark.parametrize("indice", [-1, 2])
    def test_indice_fora_das_experiencias_levanta_erro(self, indice):
        with pytest.raises(ExperienciaNaoEncontrada):
            self._perfil().com_responsabilidade_substituida(indice, "a", "b")
