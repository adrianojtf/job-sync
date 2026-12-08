"""Value Object: os dados de contato do candidato que aparecem no cabeçalho do currículo.

O LinkedIn é normalizado para um endereço que o ATS e o leitor de PDF seguem: com protocolo e com
o caminho codificado (percent-encoding). Um endereço que não é do LinkedIn não vira link; o
contato avisa em vez de levantar erro, porque o texto veio do usuário.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote, unquote, urlsplit, urlunsplit

_DOMINIO_DO_LINKEDIN = "linkedin.com"
_CARACTERES_SEGUROS_NO_CAMINHO = "/-_.~"

AVISO_LINKEDIN_INVALIDO = "O endereço do LinkedIn não é uma URL válida do linkedin.com e não vira link no PDF."
AVISO_LINKEDIN_NAO_ASCII = (
    "O endereço do LinkedIn tem caracteres fora do ASCII. O PDF usa o endereço codificado; "
    "prefira o link curto, sem acentos, do seu perfil."
)


@dataclass(frozen=True)
class ContatoDoCandidato:
    telefone: str = ""
    cidade: str = ""
    uf: str = ""
    linkedin: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "telefone", self.telefone.strip())
        object.__setattr__(self, "cidade", self.cidade.strip())
        object.__setattr__(self, "uf", self.uf.strip().upper())
        object.__setattr__(self, "linkedin", self.linkedin.strip())

    @property
    def localizacao(self) -> str:
        return ", ".join(parte for parte in (self.cidade, self.uf) if parte)

    @property
    def linkedin_href(self) -> str:
        """O endereço normalizado, ou vazio quando o texto não é uma URL do LinkedIn."""
        partes = self._partes_do_linkedin()
        if partes is None:
            return ""
        caminho = quote(unquote(partes.path), safe=_CARACTERES_SEGUROS_NO_CAMINHO)
        return urlunsplit((partes.scheme, partes.netloc, caminho, partes.query, partes.fragment))

    @property
    def linkedin_exibicao(self) -> str:
        """O texto do link: o que o usuário digitou, ou o endereço codificado quando há não ASCII."""
        if not self.linkedin or not self.linkedin_href or self.linkedin.isascii():
            return self.linkedin
        return self.linkedin_href.split("://", 1)[1]

    @property
    def aviso_do_linkedin(self) -> str | None:
        if not self.linkedin:
            return None
        if not self.linkedin_href:
            return AVISO_LINKEDIN_INVALIDO
        if not self.linkedin.isascii():
            return AVISO_LINKEDIN_NAO_ASCII
        return None

    def _partes_do_linkedin(self):
        if not self.linkedin:
            return None
        texto = self.linkedin if "://" in self.linkedin else f"https://{self.linkedin}"
        partes = urlsplit(texto)
        servidor = (partes.hostname or "").removeprefix("www.")
        dominio_valido = servidor == _DOMINIO_DO_LINKEDIN or servidor.endswith(f".{_DOMINIO_DO_LINKEDIN}")
        if partes.scheme not in ("http", "https") or not dominio_valido or partes.path in ("", "/"):
            return None
        return partes
