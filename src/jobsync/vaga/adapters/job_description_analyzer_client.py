"""Adapter para análise de descrição de vaga usando GPT-6 Luna.

O adapter consome ClienteOpenAI e retorna o modelo de domínio AnaliseVaga.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr

from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    VersaoExigida,
)
from jobsync.vaga.domain.classificador_de_importancia_port import (
    ClassificacaoDeImportancia,
    ClassificadorDeImportanciaPort,
    PedidoDeImportancia,
)
from jobsync.vaga.domain.definir_importancia_do_requisito import (
    DefinirImportanciaDoRequisito,
    SecaoDoAnuncio,
    SinaisDeImportancia,
    TermoDeNivel,
)
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort
from jobsync.vaga.domain.limpador_de_texto_de_vaga import LimpadorDeTextoDeVaga

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _RequisitoLido:
    """Requisito como veio do modelo, antes de definir a importância."""

    nome: str
    categoria: CategoriaRequisitoTecnico
    tipo: TipoRequisitoTecnico
    origem: OrigemRequisitoTecnico
    trecho: str | None
    secao: SecaoDoAnuncio
    termo: TermoDeNivel | None
    anos_minimos: int | None
    versao: VersaoExigida | None
    nivel_minimo: str | None
    grupo: str | None
    grupo_aberto: bool
    declarado_obrigatorio: bool
    descritivo: bool
    ocorre_em_secoes_distintas: bool

_PROMPT_SISTEMA = """\
Você é um assistente especializado em extrair requisitos de descrições de vagas.
Sua tarefa é retornar SOMENTE as informações explicitamente mencionadas ou claramente
inferidas no texto, sem inventar tecnologias, frameworks ou habilidades que não
estejam presentes na descrição.

Responda ESTRITAMENTE em JSON com o formato:
{
  "senioridade": "junior | pleno | senior | null",
  "requisitos": [
    {
      "nome": "string",
      "categoria": "tecnologia | ferramenta | habilidade | metodologia | banco de dados | idioma | formacao | certificacao | soft skill | setor | outra",
      "tipo": "explicito | implicito | ambiguidade",
      "origem": "descricao_vaga | interpretacao | desconhecida",
      "trecho": "trecho curto do texto da vaga que originou o requisito",
      "secao_declarada": "requisitos | desejavel | responsabilidades | empresa | sem_secao",
      "termo_de_nivel": "nocoes | basico | familiaridade | solido | avancado | preferably | diferencial | null",
      "anos_minimos": 0,
      "versao": {"valor": "string", "ou_superior": true},
      "nivel_minimo": "A1 | A2 | B1 | B2 | C1 | C2 | null",
      "grupo": "string | null",
      "grupo_aberto": false,
      "declarado_obrigatorio": false,
      "descritivo": false,
      "ocorre_em_secoes_distintas": false
    }
  ],
  "ambiguidade": ["string" /* textos que indicam inferência ou contexto incerto */]
}

Regras:
- Não promova automaticamente frameworks relacionados a uma linguagem sem que
eles sejam mencionados de forma explícita.
- Não inclua listas vazias ou itens inventados.
- Se não houver itens claros, retorne um array vazio em "requisitos".
- Em "ambiguidade", liste trechos curtos do texto da vaga que precisam de revisão manual.
- "secao_declarada": a seção do anúncio em que o requisito aparece (requisitos, desejável ou
diferenciais, responsabilidades, empresa). Use "sem_secao" se o anúncio não separar seções.
Não decida a importância: informe só o que o texto diz.
- "termo_de_nivel": a expressão de nível ao lado do requisito: "noções de" e "conhecimento básico"
(nocoes, basico); "familiaridade" e "bom conhecimento" (familiaridade); "strong", "in-depth" e
"sólido" (solido); "avançado" (avancado); "preferably" (preferably); "será um diferencial" dentro
da lista de requisitos (diferencial). Use null se não houver.
- "anos_minimos" e "versao": preencha só se o texto pedir anos de experiência ou uma versão
("Java 11 ou superior" tem ou_superior verdadeiro; "Java 25" tem ou_superior falso). Use null caso contrário.
- "nivel_minimo": só para idiomas e só quando o anúncio escreve o nível CEFR ("Inglês B2").
Nunca converta "avançado" ou "fluente" em nível CEFR; use null nesses casos.
- Alternativas ("Terraform ou CloudFormation", "Docker and/or Kubernetes") recebem o mesmo "grupo".
Listas de exemplos ("como Spring Boot, FastAPI ou NestJS", "ou similares") têm "grupo_aberto" verdadeiro.
- "descritivo": verdadeiro quando o requisito não nomeia uma tecnologia ("experiência em
desenvolvimento assíncrono").
- "declarado_obrigatorio": verdadeiro só quando o texto diz expressamente que é obrigatório
("mandatory", "obrigatório", "é necessário").
- "ocorre_em_secoes_distintas": verdadeiro quando o mesmo item aparece em responsabilidades e
em diferenciais.
- Se o anúncio estiver em inglês e não citar idioma, inclua o requisito "Inglês" com categoria
"idioma", tipo "implicito" e origem "interpretacao".
- "senioridade": só se o texto indicar (por exemplo "sênior", "pleno", "júnior" ou número de anos).
"""


class JobDescriptionAnalyzerClient(JobDescriptionAnalyzerPort):
    """Implementação do adaptador de análise de vaga usando GPT-6 Luna."""

    def __init__(
        self,
        cliente_openai: ClienteOpenAI | None = None,
        classificador: ClassificadorDeImportanciaPort | None = None,
    ) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()
        self._classificador = classificador
        self._limpador = LimpadorDeTextoDeVaga()
        self._definir_importancia = DefinirImportanciaDoRequisito()

    def analisar(self, descricao_vaga: str) -> AnaliseVaga:
        if not descricao_vaga or not descricao_vaga.strip():
            raise ValueError("A descrição da vaga é obrigatória para análise de requisitos.")

        texto_limpo = self._limpador.limpar(descricao_vaga)
        prompt_usuario = self._construir_prompt_usuario(texto_limpo)
        try:
            resposta = self._cliente_openai.solicitar_json(
                prompt_sistema=_PROMPT_SISTEMA,
                prompt_usuario=prompt_usuario,
            )
        except ValueError as erro:
            raise ValueError(
                f"Falha ao parsear a resposta da OpenAI para análise de vaga: {erro}"
            ) from erro

        return self._montar_analise(descricao_vaga, texto_limpo, resposta)

    @staticmethod
    def _construir_prompt_usuario(descricao_vaga: str) -> str:
        return f"Descrição da vaga a ser analisada:\n\n{descricao_vaga}"

    def _montar_analise(
        self, descricao_vaga: str, texto_limpo: str, dados: dict[str, Any]
    ) -> AnaliseVaga:
        requisitos_brutos = dados.get("requisitos")
        if requisitos_brutos is None:
            raise ValueError("Resposta inválida do modelo: campo 'requisitos' não encontrado.")
        if not isinstance(requisitos_brutos, list):
            raise ValueError("Resposta inválida do modelo: 'requisitos' deve ser uma lista.")

        lidos = [self._parse_requisito(item) for item in requisitos_brutos]
        classificacoes = self._classificar_sem_secao(texto_limpo, lidos)
        requisitos = tuple(
            self._montar_requisito(lido, classificacoes.get(indice), texto_limpo)
            for indice, lido in enumerate(lidos)
        )

        ambiguidade_bruta = dados.get("ambiguidade", [])
        if not isinstance(ambiguidade_bruta, list):
            raise ValueError("Resposta inválida do modelo: 'ambiguidade' deve ser uma lista.")

        ambiguidade = tuple(
            item.strip()
            for item in ambiguidade_bruta
            if isinstance(item, str) and item.strip()
        )

        return AnaliseVaga(
            requisitos=requisitos,
            ambiguidade=ambiguidade,
            texto_original=descricao_vaga,
            senioridade=self._mapear_senioridade(dados.get("senioridade")),
        )

    def _classificar_sem_secao(
        self, texto_limpo: str, lidos: list[_RequisitoLido]
    ) -> dict[int, ClassificacaoDeImportancia]:
        pendentes = [
            (indice, lido) for indice, lido in enumerate(lidos) if lido.secao == SecaoDoAnuncio.SEM_SECAO
        ]
        if self._classificador is None or not pendentes:
            return {}
        pedidos = tuple(PedidoDeImportancia(f"r{indice}", lido.nome) for indice, lido in pendentes)
        try:
            respostas = self._classificador.classificar(texto_limpo, pedidos)
        except (RuntimeError, ValueError):
            logger.warning("Classificador de importância indisponível; usando o padrão esperado.")
            return {}
        return {
            indice: respostas[f"r{indice}"] for indice, _ in pendentes if f"r{indice}" in respostas
        }

    def _montar_requisito(
        self, lido: _RequisitoLido, classificacao: ClassificacaoDeImportancia | None, texto_limpo: str
    ) -> RequisitoTecnico:
        definida = self._definir_importancia.definir(
            SinaisDeImportancia(
                categoria=lido.categoria,
                tipo=lido.tipo,
                secao=lido.secao,
                termo_de_nivel=lido.termo,
                ocorre_em_secoes_distintas=lido.ocorre_em_secoes_distintas,
                declarado_obrigatorio=lido.declarado_obrigatorio,
            ),
            classificacao,
        )
        return RequisitoTecnico(
            nome=lido.nome,
            categoria=lido.categoria,
            tipo=lido.tipo,
            origem=lido.origem,
            importancia=definida.importancia,
            importancia_incerta=definida.incerta,
            profundidade=definida.profundidade,
            anos_minimos=lido.anos_minimos,
            versao=lido.versao,
            nivel_minimo=self._nivel_minimo_declarado(lido, texto_limpo),
            grupo=lido.grupo,
            grupo_aberto=lido.grupo_aberto,
            trecho_origem=lido.trecho,
            barreira=definida.barreira,
            descritivo=lido.descritivo,
        )

    def _parse_requisito(self, requisito: Any) -> _RequisitoLido:
        if not isinstance(requisito, dict):
            raise ValueError("Resposta inválida do modelo: cada requisito deve ser um objeto JSON.")

        nome = self._normalizar_texto(requisito.get("nome") or "")
        if not nome:
            raise ValueError("Resposta inválida do modelo: cada requisito deve conter um nome não vazio.")

        categoria = self._mapear_categoria(requisito.get("categoria"))
        tipo = self._mapear_tipo(requisito.get("tipo"))
        origem = self._mapear_origem(requisito.get("origem"), tipo)

        return _RequisitoLido(
            nome=nome,
            categoria=categoria,
            tipo=tipo,
            origem=origem,
            trecho=self._texto_opcional(requisito.get("trecho")),
            secao=self._mapear_secao(requisito.get("secao_declarada")),
            termo=self._mapear_termo(requisito.get("termo_de_nivel")),
            anos_minimos=self._mapear_anos(requisito.get("anos_minimos")),
            versao=self._mapear_versao(requisito.get("versao")),
            nivel_minimo=self._texto_opcional(requisito.get("nivel_minimo")),
            grupo=self._texto_opcional(requisito.get("grupo")),
            grupo_aberto=requisito.get("grupo_aberto") is True,
            declarado_obrigatorio=requisito.get("declarado_obrigatorio") is True,
            descritivo=requisito.get("descritivo") is True,
            ocorre_em_secoes_distintas=requisito.get("ocorre_em_secoes_distintas") is True,
        )

    @staticmethod
    def _nivel_minimo_declarado(lido: _RequisitoLido, texto_da_vaga: str) -> NivelCefr | None:
        """Só vale o nível CEFR que o próprio anúncio escreve; o resto o sistema não deduz."""
        if lido.categoria != CategoriaRequisitoTecnico.IDIOMA or lido.nivel_minimo is None:
            return None
        try:
            nivel = NivelCefr.ler(lido.nivel_minimo)
        except ValueError:
            return None
        declarado = re.search(rf"(?<![A-Za-z0-9]){nivel.value}(?![A-Za-z0-9])", texto_da_vaga, re.IGNORECASE)
        return nivel if declarado else None

    @staticmethod
    def _texto_opcional(valor: Any) -> str | None:
        if not isinstance(valor, str):
            return None
        return valor.strip() or None

    def _mapear_secao(self, valor: Any) -> SecaoDoAnuncio:
        secoes = {
            "requisitos": SecaoDoAnuncio.REQUISITOS,
            "desejavel": SecaoDoAnuncio.DESEJAVEL,
            "responsabilidades": SecaoDoAnuncio.RESPONSABILIDADES,
            "empresa": SecaoDoAnuncio.EMPRESA,
            "sem_secao": SecaoDoAnuncio.SEM_SECAO,
        }
        return secoes.get(self._normalizar_texto(valor or ""), SecaoDoAnuncio.SEM_SECAO)

    def _mapear_termo(self, valor: Any) -> TermoDeNivel | None:
        termos = {
            "nocoes": TermoDeNivel.NOCOES,
            "basico": TermoDeNivel.BASICO,
            "familiaridade": TermoDeNivel.FAMILIARIDADE,
            "solido": TermoDeNivel.SOLIDO,
            "avancado": TermoDeNivel.AVANCADO,
            "preferably": TermoDeNivel.PREFERABLY,
            "diferencial": TermoDeNivel.DIFERENCIAL,
        }
        return termos.get(self._normalizar_texto(valor or ""))

    def _mapear_senioridade(self, valor: Any) -> Senioridade | None:
        senioridades = {
            "junior": Senioridade.JUNIOR,
            "pleno": Senioridade.PLENO,
            "senior": Senioridade.SENIOR,
        }
        return senioridades.get(self._normalizar_texto(valor or ""))

    @staticmethod
    def _mapear_anos(valor: Any) -> int | None:
        if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
            return None
        try:
            anos = int(float(valor))
        except ValueError:
            return None
        return anos if anos > 0 else None

    @staticmethod
    def _mapear_versao(valor: Any) -> VersaoExigida | None:
        if not isinstance(valor, dict):
            return None
        numero = valor.get("valor")
        if numero is None or not str(numero).strip():
            return None
        return VersaoExigida(valor=str(numero).strip(), ou_superior=valor.get("ou_superior") is True)

    def _mapear_categoria(self, categoria: Any) -> CategoriaRequisitoTecnico:
        texto = self._normalizar_texto(categoria or "")
        categorias: dict[str, CategoriaRequisitoTecnico] = {
            "tecnologia": CategoriaRequisitoTecnico.TECNOLOGIA,
            "technology": CategoriaRequisitoTecnico.TECNOLOGIA,
            "linguagem": CategoriaRequisitoTecnico.TECNOLOGIA,
            "linguagem de programacao": CategoriaRequisitoTecnico.TECNOLOGIA,
            "ferramenta": CategoriaRequisitoTecnico.FERRAMENTA,
            "framework": CategoriaRequisitoTecnico.FERRAMENTA,
            "habilidade": CategoriaRequisitoTecnico.HABILIDADE,
            "skill": CategoriaRequisitoTecnico.HABILIDADE,
            "metodologia": CategoriaRequisitoTecnico.METODOLOGIA,
            "metodo": CategoriaRequisitoTecnico.METODOLOGIA,
            "banco de dados": CategoriaRequisitoTecnico.BANCO_DE_DADOS,
            "database": CategoriaRequisitoTecnico.BANCO_DE_DADOS,
            "idioma": CategoriaRequisitoTecnico.IDIOMA,
            "language": CategoriaRequisitoTecnico.IDIOMA,
            "formacao": CategoriaRequisitoTecnico.FORMACAO,
            "educacao": CategoriaRequisitoTecnico.FORMACAO,
            "certificacao": CategoriaRequisitoTecnico.CERTIFICACAO,
            "soft skill": CategoriaRequisitoTecnico.SOFT_SKILL,
            "soft skills": CategoriaRequisitoTecnico.SOFT_SKILL,
            "setor": CategoriaRequisitoTecnico.SETOR,
            "dominio": CategoriaRequisitoTecnico.SETOR,
            "outra": CategoriaRequisitoTecnico.OUTRA,
        }
        return categorias.get(texto, CategoriaRequisitoTecnico.OUTRA)

    def _mapear_tipo(self, tipo: Any) -> TipoRequisitoTecnico:
        texto = self._normalizar_texto(tipo or "")
        tipos: dict[str, TipoRequisitoTecnico] = {
            "explicito": TipoRequisitoTecnico.EXPLICITO,
            "explícito": TipoRequisitoTecnico.EXPLICITO,
            "explicit": TipoRequisitoTecnico.EXPLICITO,
            "implicito": TipoRequisitoTecnico.IMPLICITO,
            "implícito": TipoRequisitoTecnico.IMPLICITO,
            "implicit": TipoRequisitoTecnico.IMPLICITO,
            "ambiguidade": TipoRequisitoTecnico.AMBIGUO,
            "ambigous": TipoRequisitoTecnico.AMBIGUO,
            "ambiguous": TipoRequisitoTecnico.AMBIGUO,
        }
        if not texto:
            return TipoRequisitoTecnico.EXPLICITO
        if texto not in tipos:
            raise ValueError(
                f"Resposta inválida do modelo: tipo de requisito desconhecido '{tipo}'."
            )
        return tipos[texto]

    def _mapear_origem(
        self, origem: Any, tipo: TipoRequisitoTecnico
    ) -> OrigemRequisitoTecnico:
        texto = self._normalizar_texto(origem or "")
        origens: dict[str, OrigemRequisitoTecnico] = {
            "descricao_vaga": OrigemRequisitoTecnico.DESCRICAO_VAGA,
            "origem_descricao_vaga": OrigemRequisitoTecnico.DESCRICAO_VAGA,
            "descricao": OrigemRequisitoTecnico.DESCRICAO_VAGA,
            "interpretacao": OrigemRequisitoTecnico.INTERPRETACAO,
            "interpretation": OrigemRequisitoTecnico.INTERPRETACAO,
            "desconhecida": OrigemRequisitoTecnico.DESCONHECIDA,
            "unknown": OrigemRequisitoTecnico.DESCONHECIDA,
        }
        if texto:
            return origens.get(texto, OrigemRequisitoTecnico.DESCONHECIDA)

        if tipo == TipoRequisitoTecnico.EXPLICITO:
            return OrigemRequisitoTecnico.DESCRICAO_VAGA
        return OrigemRequisitoTecnico.INTERPRETACAO

    @staticmethod
    def _normalizar_texto(valor: Any) -> str:
        if valor is None:
            return ""
        texto = str(valor).strip()
        texto = unicodedata.normalize("NFKD", texto)
        return "".join(ch for ch in texto if not unicodedata.combining(ch)).lower()
