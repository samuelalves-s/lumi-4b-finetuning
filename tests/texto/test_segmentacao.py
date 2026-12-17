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


def test_titulo_sem_texto_vira_trecho_so_com_titulo():
    assert segmentar("# Anexo", 100) == [("Anexo", "# Anexo")]
