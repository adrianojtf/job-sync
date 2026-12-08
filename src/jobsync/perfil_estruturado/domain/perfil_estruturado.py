"""Entidades de domínio do Perfil Estruturado ("currículo mestre").

Permite ao usuário preencher os dados do próprio currículo em campos
estruturados (como já faz no LinkedIn/Gupy), em vez de depender de upload de
PDF + extração por IA a cada ação. `DadosPerfilExtraidos` tem a mesma forma
de `PerfilEstruturado`, mas sem `perfil_identificador` — é o "rascunho"
devolvido pela extração de um PDF, antes de ser associado a um login e salvo.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum, auto

from jobsync.perfil_estruturado.domain.blocos_experiencia import chave_de_tecnologia
from jobsync.shared_kernel.domain.conquistas_parecidas import sao_parecidas
from jobsync.perfil_estruturado.domain.exceptions import ExperienciaNaoEncontrada
from jobsync.shared_kernel.domain.contato import ContatoDoCandidato
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.shared_kernel.domain.rotulos_blocos_experiencia import BlocoExperiencia, rotulo_do_bloco
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto

LIMITE_DE_ITENS_POR_LISTA = 15
"""Máximo de experiências, formações, certificações e idiomas no perfil (as tecnologias não têm limite)."""


class NivelIdioma(Enum):
    """Nível de proficiência em um idioma."""

    BASICO = auto()
    INTERMEDIARIO = auto()
    AVANCADO = auto()
    FLUENTE = auto()
    NATIVO = auto()


class OrigemConquista(Enum):
    """De onde veio uma conquista guardada no banco de conquistas."""

    MANUAL = auto()
    RESPOSTA_PERGUNTA = auto()
    ELUCIDACAO_ATS = auto()


@dataclass(frozen=True)
class Conquista:
    """Uma conquista da experiência, escrita ou aprovada pelo usuário."""

    texto: str
    origem: OrigemConquista = OrigemConquista.MANUAL

    def __post_init__(self) -> None:
        if not self.texto or not self.texto.strip():
            raise ValueError("O texto da conquista não pode ser vazio.")
        object.__setattr__(self, "texto", self.texto.strip())


class OrigemSkill(Enum):
    """De onde veio uma skill da experiência, para a auditoria separar o que o usuário atestou."""

    INFORMADA = auto()
    EXTRAIDA = auto()
    ADICIONADA_ATS = auto()


@dataclass(frozen=True)
class Skill:
    """Uma skill da experiência e a origem dela."""

    nome: str
    origem: OrigemSkill

    def __post_init__(self) -> None:
        if not self.nome or not self.nome.strip():
            raise ValueError("Cada skill da experiência precisa de texto.")
        object.__setattr__(self, "nome", self.nome.strip())


class TipoExperiencia(Enum):
    """Emprego ou projeto pessoal: o projeto pessoal é sinalizado e comprimido no currículo."""

    EMPREGO = auto()
    PROJETO_PESSOAL = auto()


def _itens_preenchidos(itens: tuple[str, ...], nome: str) -> tuple[str, ...]:
    if not all(item and item.strip() for item in itens):
        raise ValueError(f"Cada {nome} da experiência precisa de texto.")
    return tuple(item.strip() for item in itens)


@dataclass(frozen=True)
class ExperienciaProfissional:
    """Uma experiência profissional do perfil.

    `periodo` é texto livre (ex: "Jan 2020 - Dez 2022", "2023 - Atual") em vez
    de datas estritas — simplifica a UX, já que o usuário raramente sabe o
    dia exato de início/fim de uma experiência.

    `conquistas` é o banco de conquistas da experiência (JOB-0042); a lista vazia
    mantém o comportamento anterior, a partir da `descricao`.

    Os quatro blocos da experiência (JOB-0045) são `contexto`, `responsabilidades`,
    `conquistas` (as "principais realizações") e `skills`. A `descricao` em texto livre é
    legada: serve de fonte da migração para os blocos. Os limites de itens por bloco valem
    para a geração pela IA, não são invariante: o usuário edita livremente.
    """

    empresa: str
    cargo: str
    periodo: str
    descricao: str
    conquistas: tuple[Conquista, ...] = ()
    contexto: str = ""
    responsabilidades: tuple[str, ...] = ()
    skills: tuple[Skill, ...] = ()
    tipo: TipoExperiencia = TipoExperiencia.EMPREGO
    produtos: tuple[str, ...] = ()
    """Produtos e sistemas nomeados da experiência, informados pelo usuário."""

    def __post_init__(self) -> None:
        if not self.empresa or not self.empresa.strip():
            raise ValueError("A empresa da experiência profissional não pode ser vazia.")
        if not self.cargo or not self.cargo.strip():
            raise ValueError("O cargo da experiência profissional não pode ser vazio.")
        textos = [normalizar_texto(conquista.texto) for conquista in self.conquistas]
        if len(set(textos)) != len(textos):
            raise ValueError("A experiência não pode ter conquistas duplicadas.")
        object.__setattr__(self, "contexto", self.contexto.strip())
        object.__setattr__(
            self, "responsabilidades", _itens_preenchidos(self.responsabilidades, "responsabilidade")
        )
        if len({chave_de_tecnologia(skill.nome) for skill in self.skills}) != len(self.skills):
            raise ValueError("A experiência não pode ter skills duplicadas.")
        object.__setattr__(self, "produtos", _itens_preenchidos(self.produtos, "produto"))

    @property
    def nomes_das_skills(self) -> tuple[str, ...]:
        return tuple(skill.nome for skill in self.skills)

    @property
    def eh_legada(self) -> bool:
        """Tem descrição em texto livre e nenhum dos quatro blocos: precisa migrar para os blocos."""
        return bool(self.descricao.strip()) and not (
            self.contexto or self.responsabilidades or self.conquistas or self.skills
        )

    def para_texto(self, idioma: str = "pt") -> str:
        """Texto da experiência: cabeçalho e, nos blocos, os rótulos do idioma; legada usa a descrição."""
        cabecalho = f"{self.cargo} — {self.empresa} ({self.periodo})"
        if self.eh_legada or not (self.contexto or self.responsabilidades or self.conquistas or self.skills):
            return f"{cabecalho}\n{self.descricao}".strip()
        linhas = [cabecalho]
        if self.contexto:
            linhas.append(f"{rotulo_do_bloco(BlocoExperiencia.CONTEXTO, idioma)}: {self.contexto}")
        for bloco, itens in (
            (BlocoExperiencia.RESPONSABILIDADES, self.responsabilidades),
            (BlocoExperiencia.REALIZACOES, tuple(conquista.texto for conquista in self.conquistas)),
        ):
            if itens:
                linhas.append(f"{rotulo_do_bloco(bloco, idioma)}:")
                linhas.extend(f"- {item}" for item in itens)
        if self.skills:
            linhas.append(f"{rotulo_do_bloco(BlocoExperiencia.SKILLS, idioma)}: {' | '.join(self.nomes_das_skills)}")
        return "\n".join(linhas)

    def tem_responsabilidade(self, texto: str) -> bool:
        """Se a experiência já tem uma responsabilidade com este texto, sem diferenciar caixa nem pontuação."""
        alvo = normalizar_texto(texto)
        return any(normalizar_texto(item) == alvo for item in self.responsabilidades)

    def conquistas_parecidas_com(self, texto: str) -> tuple[Conquista, ...]:
        """Conquistas já guardadas que dizem praticamente o mesmo que o texto informado."""
        return tuple(conquista for conquista in self.conquistas if sao_parecidas(conquista.texto, texto))


@dataclass(frozen=True)
class FormacaoAcademica:
    """Uma formação acadêmica do perfil."""

    instituicao: str
    curso: str
    periodo: str

    def __post_init__(self) -> None:
        if not self.instituicao or not self.instituicao.strip():
            raise ValueError("A instituição da formação acadêmica não pode ser vazia.")
        if not self.curso or not self.curso.strip():
            raise ValueError("O curso da formação acadêmica não pode ser vazio.")


@dataclass(frozen=True)
class Certificacao:
    """Uma certificação do perfil."""

    nome: str
    instituicao: str
    ano: str

    def __post_init__(self) -> None:
        if not self.nome or not self.nome.strip():
            raise ValueError("O nome da certificação não pode ser vazio.")


@dataclass(frozen=True)
class Idioma:
    """Um idioma do perfil, com o nível de proficiência."""

    idioma: str
    nivel: NivelIdioma
    nivel_cefr: NivelCefr | None = None
    """Nível em CEFR informado pelo usuário; o sistema não o deduz do `nivel`."""

    def __post_init__(self) -> None:
        if not self.idioma or not self.idioma.strip():
            raise ValueError("O nome do idioma não pode ser vazio.")


@dataclass(frozen=True)
class DadosPerfilExtraidos:
    """Rascunho de perfil extraído de um PDF via IA, antes de revisão e salvamento.

    Mesma forma de `PerfilEstruturado`, mas sem `perfil_identificador` — ainda
    não está associado a um login, e não é persistido diretamente.
    """

    nome_completo: str
    email: str
    linkedin: str
    resumo_profissional: str
    experiencias: tuple[ExperienciaProfissional, ...]
    formacoes: tuple[FormacaoAcademica, ...]
    certificacoes: tuple[Certificacao, ...]
    idiomas: tuple[Idioma, ...]
    tecnologias: tuple[str, ...]


@dataclass(frozen=True)
class PerfilEstruturado:
    """Agregado raiz: o currículo mestre estruturado de um perfil de login."""

    perfil_identificador: str
    nome_completo: str
    email: str
    linkedin: str
    resumo_profissional: str
    experiencias: tuple[ExperienciaProfissional, ...]
    formacoes: tuple[FormacaoAcademica, ...]
    certificacoes: tuple[Certificacao, ...]
    idiomas: tuple[Idioma, ...]
    tecnologias: tuple[str, ...]
    gravar_elucidacoes_no_perfil: bool = True
    """Se o conteúdo novo aprovado na edição guiada por ATS também é gravado no perfil (JOB-0049)."""
    titulo_profissional: str = ""
    """O título sob o nome no currículo, escrito pelo usuário; vazio quando ele não definiu."""
    contato: ContatoDoCandidato = ContatoDoCandidato()
    """Telefone e cidade/UF do cabeçalho; o e-mail e o LinkedIn seguem nos campos acima."""

    def __post_init__(self) -> None:
        if not self.perfil_identificador or not self.perfil_identificador.strip():
            raise ValueError("O identificador do perfil não pode ser vazio.")
        if not self.nome_completo or not self.nome_completo.strip():
            raise ValueError("O nome completo do perfil não pode ser vazio.")
        if not self.email or not self.email.strip():
            raise ValueError("O email do perfil não pode ser vazio.")

    def com_conquista_na_experiencia(self, indice: int, conquista: Conquista) -> PerfilEstruturado:
        """Perfil novo com a conquista no fim do banco da experiência; o resto não muda."""
        if not 0 <= indice < len(self.experiencias):
            raise ExperienciaNaoEncontrada()
        experiencia = self.experiencias[indice]
        atualizada = replace(experiencia, conquistas=(*experiencia.conquistas, conquista))
        experiencias = (*self.experiencias[:indice], atualizada, *self.experiencias[indice + 1 :])
        return replace(self, experiencias=experiencias)

    def _com_experiencia_atualizada(self, indice: int, atualizar) -> PerfilEstruturado:
        if not 0 <= indice < len(self.experiencias):
            raise ExperienciaNaoEncontrada()
        atualizada = atualizar(self.experiencias[indice])
        experiencias = (*self.experiencias[:indice], atualizada, *self.experiencias[indice + 1 :])
        return replace(self, experiencias=experiencias)

    def com_responsabilidade_na_experiencia(self, indice: int, texto: str) -> PerfilEstruturado:
        """Perfil novo com a responsabilidade no fim da experiência; uma já existente não se repete."""

        def adicionar(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            existentes = {normalizar_texto(item) for item in experiencia.responsabilidades}
            if normalizar_texto(texto) in existentes:
                return experiencia
            return replace(experiencia, responsabilidades=(*experiencia.responsabilidades, texto))

        return self._com_experiencia_atualizada(indice, adicionar)

    def com_skill_na_experiencia(self, indice: int, skill: str, origem: OrigemSkill) -> PerfilEstruturado:
        """Perfil novo com a skill no fim da experiência; uma tecnologia já presente não se repete.

        Um sinônimo de skill existente também conta como presente e não muda a origem dela.
        """

        def adicionar(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            existentes = {chave_de_tecnologia(item) for item in experiencia.nomes_das_skills}
            if chave_de_tecnologia(skill) in existentes:
                return experiencia
            return replace(experiencia, skills=(*experiencia.skills, Skill(skill, origem)))

        return self._com_experiencia_atualizada(indice, adicionar)

    def com_produtos_na_experiencia(self, indice: int, produtos: tuple[str, ...]) -> PerfilEstruturado:
        """Perfil novo com os produtos no fim da experiência; um nome já presente não se repete."""

        def adicionar(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            existentes = {normalizar_texto(item) for item in experiencia.produtos}
            novos: list[str] = []
            for produto in produtos:
                chave = normalizar_texto(produto)
                if chave not in existentes:
                    existentes.add(chave)
                    novos.append(produto)
            return replace(experiencia, produtos=(*experiencia.produtos, *novos))

        return self._com_experiencia_atualizada(indice, adicionar)

    def com_versao_na_skill(self, indice: int, tecnologia: str, versao: str) -> PerfilEstruturado:
        """Perfil novo com a skill da experiência renomeada com a versão que o usuário informou.

        A skill vira "Java 17" na mesma posição e passa a ter a origem INFORMADA. Levanta ValueError
        se a experiência não tem a tecnologia: a versão não cria uma skill que o usuário não atestou.
        """

        def versionar(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            chave = chave_de_tecnologia(tecnologia)
            posicoes = [i for i, skill in enumerate(experiencia.skills) if chave_de_tecnologia(skill.nome) == chave]
            if not posicoes:
                raise ValueError("A experiência não cita essa tecnologia.")
            skills = list(experiencia.skills)
            skills[posicoes[0]] = Skill(f"{skills[posicoes[0]].nome} {versao}", OrigemSkill.INFORMADA)
            return replace(experiencia, skills=tuple(skills))

        return self._com_experiencia_atualizada(indice, versionar)

    def com_responsabilidade_substituida(self, indice: int, original: str, nova: str) -> PerfilEstruturado:
        """Perfil novo com a responsabilidade trocada na mesma posição; levanta ValueError se não existir."""

        def substituir(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            alvo = normalizar_texto(original)
            posicoes = [i for i, item in enumerate(experiencia.responsabilidades) if normalizar_texto(item) == alvo]
            if not posicoes:
                raise ValueError("Responsabilidade não encontrada na experiência.")
            itens = list(experiencia.responsabilidades)
            itens[posicoes[0]] = nova
            return replace(experiencia, responsabilidades=tuple(itens))

        return self._com_experiencia_atualizada(indice, substituir)

    def com_conquista_substituida(self, indice: int, original: str, nova: Conquista) -> PerfilEstruturado:
        """Perfil novo com a conquista trocada na mesma posição; levanta ValueError se não existir."""

        def substituir(experiencia: ExperienciaProfissional) -> ExperienciaProfissional:
            alvo = normalizar_texto(original)
            posicoes = [i for i, item in enumerate(experiencia.conquistas) if normalizar_texto(item.texto) == alvo]
            if not posicoes:
                raise ValueError("Conquista não encontrada na experiência.")
            itens = list(experiencia.conquistas)
            itens[posicoes[0]] = nova
            return replace(experiencia, conquistas=tuple(itens))

        return self._com_experiencia_atualizada(indice, substituir)

    def com_contexto_na_experiencia(self, indice: int, texto: str) -> PerfilEstruturado:
        """Perfil novo com o contexto da experiência substituído: o contexto é um único parágrafo."""
        return self._com_experiencia_atualizada(indice, lambda experiencia: replace(experiencia, contexto=texto))

    def com_gravacao_de_elucidacoes(self, ligada: bool) -> PerfilEstruturado:
        return replace(self, gravar_elucidacoes_no_perfil=ligada)

    def tecnologias_ausentes(self) -> tuple[str, ...]:
        """Skills das experiências que ainda não constam nas tecnologias gerais, sem repetição."""
        conhecidas = {chave_de_tecnologia(tecnologia) for tecnologia in self.tecnologias}
        ausentes: list[str] = []
        for experiencia in self.experiencias:
            for skill in experiencia.nomes_das_skills:
                chave = chave_de_tecnologia(skill)
                if chave not in conhecidas:
                    conhecidas.add(chave)
                    ausentes.append(skill)
        return tuple(ausentes)

    def com_tecnologias_das_experiencias(self) -> PerfilEstruturado:
        """Perfil novo com as skills ausentes incluídas no fim das tecnologias gerais; nada é removido."""
        ausentes = self.tecnologias_ausentes()
        if not ausentes:
            return self
        return replace(self, tecnologias=(*self.tecnologias, *ausentes))
