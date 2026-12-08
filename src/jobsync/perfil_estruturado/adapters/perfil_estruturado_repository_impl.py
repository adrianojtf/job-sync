"""Implementação PostgreSQL de PerfilEstruturadoRepository.

Uma linha por `perfil_identificador` (upsert, sem histórico/versionamento —
decisão confirmada no PRD). As sub-listas (experiências, formações,
certificações, idiomas, tecnologias) ficam em colunas JSONB, já que não há
necessidade de consultar por campos individuais delas.
"""
from __future__ import annotations

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Certificacao,
    Conquista,
    ExperienciaProfissional,
    FormacaoAcademica,
    Idioma,
    NivelIdioma,
    OrigemConquista,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
    TipoExperiencia,
)
from jobsync.perfil_estruturado.domain.blocos_experiencia import chave_de_tecnologia
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.shared_kernel.domain.contato import ContatoDoCandidato
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr


class PerfilEstruturadoRepositoryImpl(PerfilEstruturadoRepository):
    """Implementação PostgreSQL da porta de Perfil Estruturado."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def salvar(self, perfil: PerfilEstruturado) -> PerfilEstruturado:
        with self._pool.connection() as conexao:
            conexao.execute(
                """
                INSERT INTO perfil_estruturado (
                    perfil_identificador, nome_completo, email, linkedin, resumo_profissional,
                    experiencias_json, formacoes_json, certificacoes_json, idiomas_json, tecnologias_json,
                    gravar_elucidacoes_no_perfil, titulo_profissional, telefone, cidade, uf
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(perfil_identificador) DO UPDATE SET
                    nome_completo = excluded.nome_completo,
                    email = excluded.email,
                    linkedin = excluded.linkedin,
                    resumo_profissional = excluded.resumo_profissional,
                    experiencias_json = excluded.experiencias_json,
                    formacoes_json = excluded.formacoes_json,
                    certificacoes_json = excluded.certificacoes_json,
                    idiomas_json = excluded.idiomas_json,
                    tecnologias_json = excluded.tecnologias_json,
                    gravar_elucidacoes_no_perfil = excluded.gravar_elucidacoes_no_perfil,
                    titulo_profissional = excluded.titulo_profissional,
                    telefone = excluded.telefone,
                    cidade = excluded.cidade,
                    uf = excluded.uf
                """,
                (
                    perfil.perfil_identificador,
                    perfil.nome_completo,
                    perfil.email,
                    perfil.linkedin,
                    perfil.resumo_profissional,
                    Jsonb([self._experiencia_para_json(e) for e in perfil.experiencias]),
                    Jsonb([f.__dict__ for f in perfil.formacoes]),
                    Jsonb([c.__dict__ for c in perfil.certificacoes]),
                    Jsonb([self._idioma_para_json(i) for i in perfil.idiomas]),
                    Jsonb(list(perfil.tecnologias)),
                    perfil.gravar_elucidacoes_no_perfil,
                    perfil.titulo_profissional,
                    perfil.contato.telefone,
                    perfil.contato.cidade,
                    perfil.contato.uf,
                ),
            )
        return perfil

    @staticmethod
    def _experiencia_para_json(experiencia: ExperienciaProfissional) -> dict:
        return {
            "empresa": experiencia.empresa,
            "cargo": experiencia.cargo,
            "periodo": experiencia.periodo,
            "descricao": experiencia.descricao,
            "contexto": experiencia.contexto,
            "responsabilidades": list(experiencia.responsabilidades),
            "skills": [{"nome": skill.nome, "origem": skill.origem.name} for skill in experiencia.skills],
            "tipo": experiencia.tipo.name,
            "produtos": list(experiencia.produtos),
            "conquistas": [
                {"texto": conquista.texto, "origem": conquista.origem.name}
                for conquista in experiencia.conquistas
            ],
        }

    @staticmethod
    def _idioma_para_json(idioma: Idioma) -> dict:
        return {
            "idioma": idioma.idioma,
            "nivel": idioma.nivel.name,
            "nivel_cefr": idioma.nivel_cefr.value if idioma.nivel_cefr else None,
        }

    @staticmethod
    def _json_para_skill(dados: str | dict) -> Skill:
        """Skill salva antes da origem é só o texto e vira extraída."""
        if isinstance(dados, str):
            return Skill(dados, OrigemSkill.EXTRAIDA)
        return Skill(dados["nome"], OrigemSkill[dados["origem"]])

    @staticmethod
    def _skills_sem_sinonimos(dados: list) -> tuple[Skill, ...]:
        """Lê as skills e mantém só a primeira de cada grupo de sinônimos.

        O catálogo cresce com o tempo: um perfil salvo com "React" e "React.js" era válido e deixa de ser.
        Ler o perfil nunca pode falhar por isso, senão o currículo mestre some das telas.
        """
        vistas: set[str] = set()
        skills: list[Skill] = []
        for item in dados:
            skill = PerfilEstruturadoRepositoryImpl._json_para_skill(item)
            chave = chave_de_tecnologia(skill.nome)
            if chave not in vistas:
                vistas.add(chave)
                skills.append(skill)
        return tuple(skills)

    @staticmethod
    def _json_para_idioma(dados: dict) -> Idioma:
        cefr = dados.get("nivel_cefr")
        return Idioma(
            idioma=dados["idioma"],
            nivel=NivelIdioma[dados["nivel"]],
            nivel_cefr=NivelCefr(cefr) if cefr else None,
        )

    @staticmethod
    def _json_para_experiencia(dados: dict) -> ExperienciaProfissional:
        """Perfis salvos antes do banco de conquistas, dos quatro blocos e do tipo não têm essas chaves."""
        return ExperienciaProfissional(
            empresa=dados["empresa"],
            cargo=dados["cargo"],
            periodo=dados["periodo"],
            descricao=dados["descricao"],
            conquistas=tuple(
                Conquista(texto=c["texto"], origem=OrigemConquista[c["origem"]])
                for c in dados.get("conquistas", [])
            ),
            contexto=dados.get("contexto", ""),
            responsabilidades=tuple(dados.get("responsabilidades", [])),
            skills=PerfilEstruturadoRepositoryImpl._skills_sem_sinonimos(dados.get("skills", [])),
            tipo=TipoExperiencia[dados.get("tipo", TipoExperiencia.EMPREGO.name)],
            produtos=tuple(dados.get("produtos", [])),
        )

    def buscar_por_perfil(self, perfil_identificador: str) -> PerfilEstruturado | None:
        with self._pool.connection() as conexao:
            linha = conexao.execute(
                """
                SELECT nome_completo, email, linkedin, resumo_profissional,
                       experiencias_json, formacoes_json, certificacoes_json, idiomas_json, tecnologias_json,
                       gravar_elucidacoes_no_perfil, titulo_profissional, telefone, cidade, uf
                FROM perfil_estruturado
                WHERE perfil_identificador = %s
                """,
                (perfil_identificador,),
            ).fetchone()
        if linha is None:
            return None
        return self._linha_para_perfil_estruturado(perfil_identificador, linha)

    @staticmethod
    def _linha_para_perfil_estruturado(perfil_identificador: str, linha: tuple) -> PerfilEstruturado:
        (
            nome_completo,
            email,
            linkedin,
            resumo_profissional,
            experiencias,
            formacoes,
            certificacoes,
            idiomas,
            tecnologias,
            gravar_elucidacoes_no_perfil,
            titulo_profissional,
            telefone,
            cidade,
            uf,
        ) = linha

        return PerfilEstruturado(
            perfil_identificador=perfil_identificador,
            nome_completo=nome_completo,
            email=email,
            linkedin=linkedin,
            resumo_profissional=resumo_profissional,
            experiencias=tuple(PerfilEstruturadoRepositoryImpl._json_para_experiencia(e) for e in experiencias),
            formacoes=tuple(FormacaoAcademica(**f) for f in formacoes),
            certificacoes=tuple(Certificacao(**c) for c in certificacoes),
            idiomas=tuple(PerfilEstruturadoRepositoryImpl._json_para_idioma(i) for i in idiomas),
            tecnologias=tuple(tecnologias),
            gravar_elucidacoes_no_perfil=gravar_elucidacoes_no_perfil,
            titulo_profissional=titulo_profissional,
            contato=ContatoDoCandidato(telefone=telefone, cidade=cidade, uf=uf),
        )
