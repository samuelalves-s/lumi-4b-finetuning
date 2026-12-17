from lumi.texto.limpeza import (
    normalizar_espacos,
    remover_linhas_repetidas,
    remover_links_md,
    remover_placeholders_imagem,
    remover_rodape_aneel,
    remover_tags_html,
    tabelas_html_para_md,
)


def test_remove_link_mantem_texto():
    assert remover_links_md("Despacho nº [1.613](https://leis.org/x), de 7") == "Despacho nº 1.613, de 7"


def test_remove_rodape():
    t = "Art. 1º Fica...\n\nEste texto não substitui o publicado no D.O. de 09.10.2026."
    r = remover_rodape_aneel(t)
    assert "não substitui" not in r and "Art. 1º" in r


def test_tabela_html_vira_markdown():
    html = "<table><tr><th>Subgrupo</th><th>TUSD</th></tr><tr><td>A2</td><td>19,97</td></tr></table>"
    md = tabelas_html_para_md("antes\n" + html + "\ndepois")
    assert "| Subgrupo" in md and "19,97" in md and "<td>" not in md
    assert md.startswith("antes") and md.rstrip().endswith("depois")


def test_tabela_html_com_cabecalho_em_duas_linhas():
    html = (
        "<table><thead><tr><th colspan='2'>TARIFAS</th></tr><tr><th>TUSD</th><th>TE</th></tr></thead>"
        "<tbody><tr><td>1</td><td>2</td></tr></tbody></table>"
    )
    md = tabelas_html_para_md(html)
    assert "TUSD" in md and "TE" in md and "<" not in md


def test_tabela_html_ilegivel_mantem_texto_das_celulas():
    md = tabelas_html_para_md("<table><tr><td>Classificação: Público</td></table>")
    assert "Classificação: Público" in md and "<" not in md


def test_tabela_html_sem_celulas_nao_quebra():
    assert "<" not in tabelas_html_para_md("a <table></table> b")


def test_remove_placeholder_imagem():
    assert remover_placeholders_imagem("a\n![image](image_1.png)\nb").split() == ["a", "b"]


def test_remove_linhas_repetidas_mas_preserva_tabela():
    t = "\n".join(["Classificação: Público", "| CABO DE AÇO MR 6,4 | 2 |"] * 10 + ["texto único"])
    r = remover_linhas_repetidas(t, min_repeticoes=10)
    assert "Classificação" not in r
    assert r.count("| CABO DE AÇO MR 6,4 | 2 |") == 10
    assert "texto único" in r


def test_linha_abaixo_do_limite_fica():
    t = "\n".join(["Classificação: Público"] * 9)
    assert remover_linhas_repetidas(t, min_repeticoes=10).count("Classificação") == 9


def test_normaliza_espacos():
    assert normalizar_espacos("a  \n\n\n\nb\n") == "a\n\nb"


def test_tabela_preserva_valores_exatamente():
    html = "<table><tr><th>A</th><th>B</th><th>C</th></tr><tr><td>007</td><td>0.10</td><td>1.234,5</td></tr></table>"
    md = tabelas_html_para_md(html)
    for valor in ("007", "0.10", "1.234,5"):
        assert valor in md


def test_tabela_html_sem_fechamento_nao_deixa_tags():
    md = tabelas_html_para_md("antes\n<table border='1'><tr><td>90x2</td><td>DETALHE TAMPA</td></tr>")
    assert "<" not in md and "90x2" in md and "DETALHE TAMPA" in md and md.startswith("antes")


def test_tabela_sem_fechamento_seguida_de_outra_nao_perde_conteudo():
    t = ("<table><tr><td>90x2</td></tr>\n"
         "texto entre tabelas\n"
         "<table><tr><th>A</th></tr><tr><td>valor B</td></tr></table>")
    md = tabelas_html_para_md(t)
    assert "<" not in md
    for conteudo in ("90x2", "texto entre tabelas", "valor B"):
        assert conteudo in md


def test_tabela_aninhada_nao_deixa_tags():
    t = ("<table><tr><td>externa A<table><tr><th>X</th></tr><tr><td>C2</td></tr></table>"
         "</td><td>externa B</td></tr></table>")
    md = tabelas_html_para_md(t)
    assert "<" not in md
    for conteudo in ("externa A", "C2", "externa B"):
        assert conteudo in md


def test_tag_cortada_no_fim_do_arquivo_e_removida():
    assert "<" not in tabelas_html_para_md("DETALHE TAMPA</td")
    assert "<" not in tabelas_html_para_md("| a |\n\n<tr")


# --- correções da revisão final ---

def test_repetidas_preserva_titulos_delimitadores_listas_e_valores():  # Final I1
    preservar = ["## LISTA DE MATERIAL", "$$", "```", "- Cabo STP", "500", "90±1", "NOTAS:"]
    t = "\n".join(preservar * 10 + ["Classificação: Público"] * 10)
    r = remover_linhas_repetidas(t, min_repeticoes=10)
    for linha in preservar:
        assert r.split("\n").count(linha) == 10, linha
    assert "Classificação: Público" not in r


def test_tabela_markdown_compacta_sem_padding():  # Final I2
    html = ("<table><tr><th>Item</th><th>Descrição</th></tr>"
            "<tr><td>1</td><td>" + "texto longo " * 20 + "</td></tr><tr><td>2</td><td>b</td></tr></table>")
    md = tabelas_html_para_md(html)
    assert "   " not in md and "----" not in md
    assert "| 2 | b |" in md


def test_barra_vertical_na_celula_e_escapada():  # Final (Minor 4 → Important)
    md = tabelas_html_para_md("<table><tr><th>A</th><th>B</th></tr><tr><td>—||—</td><td>x</td></tr></table>")
    assert "—\\|\\|—" in md
    assert md.strip().split("\n")[-1].count(" | ") == 1


def test_html_de_layout_restante_e_removido():  # Final I5
    t = '<div style="text-align: center;">\n  <div>Título&nbsp;centralizado</div><br/>\n</div> texto <strong>forte</strong>'
    r = remover_tags_html(t)
    assert "<" not in r and "&nbsp;" not in r
    assert "Título" in r and "centralizado" in r and "forte" in r


def test_menor_que_no_texto_nao_e_tag():
    assert remover_tags_html("tensão < 5 kV e x<y") == "tensão < 5 kV e x<y"


def test_blocos_dentro_de_celula_nao_grudam():  # Final I6
    html = ("<table><tr><th>A</th></tr><tr><td><ul><li>um</li><li>dois</li></ul></td></tr>"
            "<tr><td><p>a</p><p>b</p></td></tr><tr><td>m<sup>2</sup> e I<sub>Trip</sub></td></tr></table>")
    md = tabelas_html_para_md(html)
    assert "umdois" not in md and "um" in md and "dois" in md
    assert "| ab |" not in md
    assert "m^2" in md and "I_Trip" in md
