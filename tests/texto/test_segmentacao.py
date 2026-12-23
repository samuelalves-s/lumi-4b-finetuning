from lumi.texto.segmentacao import segmentar


def test_quebra_por_titulo():
    t = "intro\n\n## Art. 1º\ntexto 1\n\n## Art. 2º\ntexto 2"
    assert segmentar(t, 1000) == [
        ("", "intro"),
        ("Art. 1º", "## Art. 1º\ntexto 1"),
        ("Art. 2º", "## Art. 2º\ntexto 2"),
    ]


def test_secao_longa_quebra_por_paragrafo_sem_perder_texto():
    paragrafos = [f"parágrafo {i} " + "x" * 50 for i in range(10)]
    t = "## Seção\n\n" + "\n\n".join(paragrafos)
    partes = segmentar(t, 200)
    assert len(partes) > 1 and all(s == "Seção" for s, _ in partes)
    juntos = "\n\n".join(tr for _, tr in partes)
    assert all(p in juntos for p in paragrafos)
    assert all(len(tr) <= 200 for _, tr in partes)


def test_paragrafo_gigante_nao_e_cortado():
    t = "## S\n\n" + "y" * 500
    assert any("y" * 500 in tr for _, tr in segmentar(t, 100))


def test_texto_vazio():
    assert segmentar("   \n\n", 100) == []


def test_titulo_sem_texto_nao_vira_trecho():
    assert segmentar("# Anexo", 100) == []


# --- correções da revisão final ---

def test_tabela_grande_e_quebrada_por_linhas_repetindo_cabecalho():  # Final I3
    cab = "| Item | Valor |\n|---|---|"
    linhas = [f"| item {i} | {i * 7} |" for i in range(200)]
    t = "## Tabela\n\n" + cab + "\n" + "\n".join(linhas)
    partes = segmentar(t, 500)
    assert all(len(tr) <= 500 for _, tr in partes)
    corpo = [tr for _, tr in partes if "| item" in tr]
    assert len(corpo) > 1 and all(tr.lstrip("# Tabela\n").startswith(cab) or cab in tr for tr in corpo)
    juntos = "\n".join(tr for _, tr in partes)
    assert all(l in juntos for l in linhas)


def test_paragrafo_de_muitas_linhas_e_quebrado_por_linha():  # Final I3
    t = "## S\n" + "\n".join(f"linha {i} " + "z" * 40 for i in range(100))
    partes = segmentar(t, 400)
    assert len(partes) > 1 and all(len(tr) <= 400 for _, tr in partes)


def test_secao_so_com_titulo_e_ignorada():  # Final I4
    t = "## TÍTULO I\n### Capítulo 1\nArt. 1º Texto."
    assert segmentar(t, 1000) == [("Capítulo 1", "### Capítulo 1\nArt. 1º Texto.")]
