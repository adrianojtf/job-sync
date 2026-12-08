"""Catálogo estático de equivalências entre termos de vagas e de currículos (JOB-0048).

Cada entrada diz o que satisfaz um termo pedido pela vaga:
- `aliases`: outros nomes do mesmo termo, em português e inglês (sinônimo);
- `membros`: termos mais específicos que o cobrem (Spring Boot cobre Spring Framework; MySQL cobre SQL);
- `adjacentes`: experiência próxima, que cobre só em parte (Clean Architecture para DDD);
- `familia`: tecnologias intercambiáveis, usadas só quando a vaga lista exemplos ("como X, Y ou similares").

Todos os termos estão normalizados (minúsculas, sem acento). O catálogo cresce com as vagas da base
de referência; nomes curtos de risco (como "rest" e "js") ficam de fora para não casar por acaso.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from jobsync.shared_kernel.domain.menciona_termo import normalizar_para_comparacao


class TipoDeCobertura(Enum):
    """Quão forte é a cobertura, da mais forte para a mais fraca."""

    EXATA = auto()
    SINONIMO = auto()
    HIERARQUIA = auto()
    ADJACENTE = auto()


@dataclass(frozen=True)
class EntradaDoCatalogo:
    canonico: str
    aliases: tuple[str, ...] = ()
    membros: tuple[str, ...] = ()
    adjacentes: tuple[str, ...] = ()
    familia: str | None = None

    @property
    def nomes(self) -> tuple[str, ...]:
        return (self.canonico, *self.aliases)

    @property
    def exibicao(self) -> str | None:
        """Como o termo é escrito no currículo, quando o catálogo conhece a grafia oficial."""
        return _EXIBICOES.get(self.canonico)


def _e(canonico: str, aliases=(), membros=(), adjacentes=(), familia=None) -> EntradaDoCatalogo:
    return EntradaDoCatalogo(canonico, tuple(aliases), tuple(membros), tuple(adjacentes), familia)


_EXIBICOES = {
    "java": "Java",
    "jvm": "JVM",
    "golang": "Go",
    "c#": "C#",
    "python": "Python",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "kotlin": "Kotlin",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "oracle": "Oracle",
    "sql server": "SQL Server",
    "sql": "SQL",
    "nosql": "NoSQL",
    "orm": "ORM",
    "jpa": "JPA",
    "ddd": "DDD",
    "tdd": "TDD",
    "ci/cd": "CI/CD",
    "rest apis": "REST APIs",
    "spring boot": "Spring Boot",
    "express.js": "Express.js",
    "fastify": "Fastify",
    "nestjs": "NestJS",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "laravel": "Laravel",
    "asp.net": "ASP.NET",
    "react": "React",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "kafka": "Kafka",
    "rabbitmq": "RabbitMQ",
    "linux": "Linux",
    "git": "Git",
    "oauth2": "OAuth2",
}

_BANCOS_SQL = ("postgresql", "postgres", "mysql", "oracle", "sql server", "sqlite", "db2", "mariadb")

ENTRADAS: tuple[EntradaDoCatalogo, ...] = (
    _e("java", familia="linguagem"),
    _e("jvm", membros=("java", "kotlin", "scala", "groovy", "clojure")),
    _e("golang", aliases=("go",), familia="linguagem"),
    _e("c#", aliases=("csharp", "c sharp"), familia="linguagem"),
    _e("python", familia="linguagem"),
    _e("typescript", familia="linguagem"),
    _e("javascript", familia="linguagem"),
    _e("kotlin", familia="linguagem"),
    _e("postgresql", aliases=("postgres", "psql"), familia="banco-relacional"),
    _e("mysql", familia="banco-relacional"),
    _e("oracle", aliases=("oracle database", "oracle db"), familia="banco-relacional"),
    _e("sql server", aliases=("mssql", "microsoft sql server"), familia="banco-relacional"),
    _e(
        "banco de dados relacional",
        aliases=(
            "banco relacional",
            "bancos relacionais",
            "bancos de dados relacionais",
            "relational database",
            "relational databases",
            "rdbms",
        ),
        membros=_BANCOS_SQL,
    ),
    _e("sql", membros=(*_BANCOS_SQL, "t-sql", "pl/sql", "plsql")),
    _e(
        "nosql",
        aliases=("banco nosql", "bancos nosql", "nosql databases"),
        membros=("mongodb", "redis", "cassandra", "dynamodb", "couchdb", "elasticsearch", "neo4j"),
    ),
    _e(
        "orm",
        aliases=("object-relational mapping", "object relational mapping", "mapeamento objeto-relacional"),
        membros=("hibernate", "jpa", "sqlalchemy", "entity framework", "typeorm", "prisma", "sequelize", "mybatis"),
    ),
    _e("jpa", aliases=("jakarta persistence",), adjacentes=("hibernate",)),
    _e(
        "orientacao a objetos",
        aliases=(
            "orientacao a objeto",
            "programacao orientada a objetos",
            "object-oriented",
            "object oriented",
            "object-oriented design",
            "object-oriented programming",
            "oop",
            "ood",
            "poo",
        ),
        adjacentes=("java", "c#", "kotlin", "c++", "clean architecture", "hexagonal architecture", "solid"),
    ),
    _e(
        "estruturas de dados",
        aliases=("estrutura de dados", "data structures"),
        adjacentes=("binary tree", "arvore binaria", "algorithms", "algoritmos", "caching"),
    ),
    _e(
        "ddd",
        aliases=("domain-driven design", "domain driven design", "design orientado a dominio"),
        adjacentes=("clean architecture", "hexagonal architecture"),
    ),
    _e("clean code", aliases=("codigo limpo",), adjacentes=("clean architecture", "hexagonal architecture", "solid")),
    _e("tdd", aliases=("test-driven development", "test driven development", "desenvolvimento orientado a testes")),
    _e(
        "testes unitarios",
        aliases=("unit testing", "unit tests", "unit test", "teste unitario", "testes de unidade"),
        membros=("junit", "pytest", "jest", "mockito", "testng", "xunit"),
    ),
    _e(
        "ci/cd",
        aliases=(
            "cicd",
            "ci cd",
            "continuous integration",
            "continuous delivery",
            "continuous deployment",
            "integracao continua",
            "entrega continua",
            "github actions",
            "gitlab ci",
            "jenkins",
            "circleci",
        ),
        adjacentes=("docker", "maven", "sonar", "sonarqube", "devops"),
    ),
    _e(
        "observabilidade",
        aliases=("observability",),
        adjacentes=("monitoring", "monitored", "monitoramento", "logging", "prometheus", "grafana", "datadog"),
    ),
    _e(
        "monitoring",
        aliases=("monitoramento", "monitored", "monitorado", "monitorar"),
        adjacentes=("observability", "observabilidade", "logging", "prometheus", "grafana"),
    ),
    _e("microservices", aliases=("microsservicos", "microservicos", "microservice", "microsservico")),
    _e(
        "distributed applications",
        aliases=(
            "distributed systems",
            "distributed system",
            "sistemas distribuidos",
            "aplicacoes distribuidas",
            "distributed software",
        ),
    ),
    _e(
        "rest apis",
        aliases=("restful apis", "rest api", "restful api", "apis rest", "api rest", "apis restful", "restful"),
    ),
    _e("spring boot", aliases=("springboot",), familia="framework-backend"),
    _e(
        "spring framework",
        aliases=("spring",),
        membros=(
            "spring boot",
            "spring cloud",
            "spring mvc",
            "spring data",
            "spring security",
            "spring webflux",
            "spring batch",
        ),
    ),
    _e("express.js", aliases=("expressjs",), familia="framework-backend"),
    _e("fastify", familia="framework-backend"),
    _e("nestjs", aliases=("nest.js",), familia="framework-backend"),
    _e("fastapi", familia="framework-backend"),
    _e("django", familia="framework-backend"),
    _e("flask", familia="framework-backend"),
    _e("laravel", familia="framework-backend"),
    _e("asp.net", aliases=("asp.net core",), familia="framework-backend"),
    _e("docker", familia="container"),
    _e("kubernetes", aliases=("k8s",), familia="container"),
    _e(
        "containers",
        aliases=("containerizacao", "containerization", "containerized environments"),
        membros=("docker", "kubernetes", "podman", "docker compose"),
    ),
    _e(
        "cloud",
        aliases=("nuvem", "cloud computing", "cloud environments", "cloud platforms", "servicos em nuvem"),
        membros=("aws", "azure", "gcp", "google cloud", "amazon web services"),
    ),
    _e("aws", aliases=("amazon web services",)),
    _e("kafka", aliases=("apache kafka",), familia="mensageria"),
    _e("react", aliases=("react.js", "reactjs", "react js"), familia="framework-frontend"),
    _e("rabbitmq", familia="mensageria"),
    _e(
        "mensageria",
        aliases=("asynchronous messaging", "messaging", "message broker", "message queue", "mensageria assincrona"),
        membros=("kafka", "rabbitmq", "sqs", "activemq", "pulsar", "nats"),
    ),
    _e(
        "event-driven architecture",
        aliases=("event-driven architectures", "event driven", "arquitetura orientada a eventos"),
        adjacentes=("rabbitmq", "kafka", "messaging", "mensageria"),
    ),
    _e("scrum", adjacentes=("agile", "kanban")),
    _e("agile", aliases=("agil", "metodologias ageis", "agile methodologies"), adjacentes=("scrum", "kanban")),
    _e("linux", aliases=("gnu/linux",), membros=("ubuntu", "centos", "debian", "red hat", "rhel")),
    _e("git", membros=("github", "gitlab", "bitbucket")),
    _e("swagger", aliases=("openapi",)),
    _e("oauth2", aliases=("oauth 2", "oauth 2.0", "oauth2.0", "oauth")),
)

_PRIORIDADE = {
    TipoDeCobertura.EXATA: 0,
    TipoDeCobertura.SINONIMO: 1,
    TipoDeCobertura.HIERARQUIA: 2,
    TipoDeCobertura.ADJACENTE: 3,
}


class CatalogoDeEquivalencias:
    """Responde que termos do currículo satisfazem um requisito da vaga, e com que força."""

    def __init__(self, entradas: tuple[EntradaDoCatalogo, ...] = ENTRADAS) -> None:
        self._entradas = entradas

    def termos_que_satisfazem(self, requisito: str) -> tuple[tuple[str, TipoDeCobertura], ...]:
        chave = normalizar_para_comparacao(requisito)
        termos: dict[str, TipoDeCobertura] = {chave: TipoDeCobertura.EXATA}
        for entrada in self._entradas:
            if chave not in entrada.nomes:
                continue
            for nome in entrada.nomes:
                self._registrar(termos, nome, TipoDeCobertura.SINONIMO)
            for membro in entrada.membros:
                self._registrar(termos, membro, TipoDeCobertura.HIERARQUIA)
            for adjacente in entrada.adjacentes:
                self._registrar(termos, adjacente, TipoDeCobertura.ADJACENTE)
        return tuple(sorted(termos.items(), key=lambda par: _PRIORIDADE[par[1]]))

    def entrada_do_termo(self, termo: str) -> EntradaDoCatalogo | None:
        """A entrada cujo nome canônico ou alias é o termo, sem diferenciar caixa nem acento."""
        chave = normalizar_para_comparacao(termo)
        return next((entrada for entrada in self._entradas if chave in entrada.nomes), None)

    def chave_canonica(self, termo: str) -> str:
        """A chave que iguala sinônimos e variações de caixa, acento e espaços; vale para termo fora do catálogo."""
        entrada = self.entrada_do_termo(termo)
        if entrada is not None:
            return entrada.canonico
        return " ".join(normalizar_para_comparacao(termo).split())

    def termos_da_mesma_familia(self, termo: str) -> tuple[str, ...]:
        chave = normalizar_para_comparacao(termo)
        familias = {e.familia for e in self._entradas if chave in e.nomes and e.familia}
        irmaos: list[str] = []
        for entrada in self._entradas:
            if entrada.familia in familias and chave not in entrada.nomes:
                irmaos.extend(entrada.nomes)
        return tuple(irmaos)

    @staticmethod
    def _registrar(termos: dict[str, TipoDeCobertura], nome: str, tipo: TipoDeCobertura) -> None:
        atual = termos.get(nome)
        if atual is None or _PRIORIDADE[tipo] < _PRIORIDADE[atual]:
            termos[nome] = tipo
