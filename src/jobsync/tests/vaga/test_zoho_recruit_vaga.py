import json

from jobsync.vaga.adapters.zoho_recruit_vaga import extrair_dados_zoho_recruit

URL = "https://empresa.zohorecruit.com/jobs/Careers/701535000004449088/Senior-Engineer?source=CareerSite"


def _literal_js(objeto) -> str:
    """Reproduz o escape que o Zoho aplica: aspas viram \\x22, barras e hifens recebem barra invertida."""
    texto = json.dumps(objeto)
    texto = texto.replace("\\", "\\\\").replace('"', "\\x22").replace("/", "\\/").replace("-", "\\-")
    return texto


def _pagina(vagas, empresa="Empresa Teste") -> str:
    return (
        f'<html><head><meta property="og:site_name" content="{empresa}">'
        f"<script>var jobs = JSON.parse('{_literal_js(vagas)}');\nvar page_id = '1';</script>"
        "</head><body></body></html>"
    )


def _vaga(**extras) -> dict:
    dados = {
        "Remote_Job": True,
        "Posting_Title": "Senior Full Stack Engineer \u2013 Agentic AI",
        "Job_Description": "<html><body><h2>About</h2><p>Build things.</p><ul><li>Python</li><li>React</li></ul></body></html>",
        "Job_Type": "Full time",
        "Industry": "Technology",
        "City": None,
        "State": None,
        "Country": None,
        "id": "701535000004449088",
    }
    dados.update(extras)
    return dados


def test_extrai_os_dados_da_vaga_embutida_na_pagina():
    dados = extrair_dados_zoho_recruit(_pagina([_vaga()]), URL)

    assert dados.cargo == "Senior Full Stack Engineer \u2013 Agentic AI"
    assert dados.empresa == "Empresa Teste"
    assert dados.tipo_contratacao == "Full time"
    assert dados.setor == "Technology"
    assert dados.local == "Remoto"
    assert "Build things." in dados.descricao
    assert "- Python" in dados.descricao
    assert "<" not in dados.descricao


def test_escolhe_a_vaga_cujo_id_esta_no_link():
    outras = _vaga(id="999", Posting_Title="Outra vaga")
    dados = extrair_dados_zoho_recruit(_pagina([outras, _vaga()]), URL)

    assert dados.cargo.startswith("Senior Full Stack")


def test_usa_a_unica_vaga_quando_o_link_nao_traz_o_id():
    dados = extrair_dados_zoho_recruit(_pagina([_vaga()]), "https://empresa.zohorecruit.com/jobs/Careers")

    assert dados.cargo.startswith("Senior Full Stack")


def test_com_varias_vagas_e_sem_id_no_link_nao_adivinha():
    pagina = _pagina([_vaga(), _vaga(id="999")])

    assert extrair_dados_zoho_recruit(pagina, "https://empresa.zohorecruit.com/jobs/Careers") is None


def test_monta_o_local_pela_cidade_estado_e_pais():
    vaga = _vaga(Remote_Job=False, City="São Paulo", State="SP", Country="Brasil")

    assert extrair_dados_zoho_recruit(_pagina([vaga]), URL).local == "São Paulo, SP, Brasil"


def test_devolve_none_quando_a_pagina_nao_tem_vagas_embutidas():
    assert extrair_dados_zoho_recruit("<html><body>nada</body></html>", URL) is None


def test_devolve_none_quando_o_json_embutido_e_invalido():
    pagina = "<script>var jobs = JSON.parse('nao e json');</script>"

    assert extrair_dados_zoho_recruit(pagina, URL) is None


def test_devolve_none_quando_a_vaga_nao_tem_descricao():
    assert extrair_dados_zoho_recruit(_pagina([_vaga(Job_Description="")]), URL) is None
