"""Inventário dos dados brutos da ANEEL e da CEMIG (issues #3 e #4).

Percorre os arquivos de uma fonte e gera:
  - docs/dados/inventario_<fonte>.csv  -> uma linha por arquivo, com métricas de conteúdo
  - um resumo agregado impresso na tela (use para atualizar docs/dados/<fonte>.md)

As métricas são heurísticas, servem para orientar a conferência manual, não para substituí-la:
  - pag_escaneadas: páginas com menos de 100 caracteres de texto e com imagem (provável scan)
  - imgs_relevantes: imagens que ocupam mais de 15% da página (ignora logos e brasões)
  - tabelas: tabelas detectadas pelo PyMuPDF (find_tables)
  - pag_vetoriais: páginas com mais de 150 elementos de desenho (gráficos, diagramas, desenhos técnicos)
  - leg_figura / leg_grafico / leg_tabela: linhas que começam com "Figura N", "Gráfico N", "Tabela N" / "Quadro N"

Uso:
  python scripts/inventario.py aneel
  python scripts/inventario.py cemig --raiz /caminho/para/competicao-de-fine-tuning-de-nlp
"""

import argparse
import csv
import json
import os
import re
import sys
import warnings
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

warnings.filterwarnings("ignore")

RAIZ_PADRAO = os.path.expanduser("~/.cache/kagglehub/competitions/competicao-de-fine-tuning-de-nlp")

LEG_FIGURA = re.compile(r"^\s*(figura|fig\.)\s*\d+", re.I | re.M)
LEG_GRAFICO = re.compile(r"^\s*gr[aá]fico\s*\d+", re.I | re.M)
LEG_TABELA = re.compile(r"^\s*(tabela|quadro)\s*\d+", re.I | re.M)
MD_TABELA = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*\|", re.M)
HTML_TABELA = re.compile(r"<table", re.I)
IMG_REF = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img", re.I)

CAMPOS = [
    "caminho", "ext", "tamanho_kb", "paginas", "caracteres", "pag_escaneadas", "imgs_relevantes",
    "tabelas", "pag_vetoriais", "leg_figura", "leg_grafico", "leg_tabela",
    "tabelas_md", "tabelas_html", "refs_imagem", "docx_imagens", "docx_graficos",
    "tipo_ato", "n_anexos", "erro",
]


def legendas(texto):
    return dict(
        leg_figura=len(LEG_FIGURA.findall(texto)),
        leg_grafico=len(LEG_GRAFICO.findall(texto)),
        leg_tabela=len(LEG_TABELA.findall(texto)),
    )


def info_pdf(caminho):
    import pymupdf

    r = dict(paginas=0, caracteres=0, pag_escaneadas=0, imgs_relevantes=0, tabelas=0,
             pag_vetoriais=0, leg_figura=0, leg_grafico=0, leg_tabela=0)
    doc = pymupdf.open(caminho)
    r["paginas"] = doc.page_count
    for pagina in doc:
        texto = pagina.get_text()
        n = len(texto.strip())
        r["caracteres"] += n
        area = pagina.rect.width * pagina.rect.height
        imgs = pagina.get_image_info()
        grandes = sum(1 for im in imgs if (im["bbox"][2] - im["bbox"][0]) * (im["bbox"][3] - im["bbox"][1]) > 0.15 * area)
        r["imgs_relevantes"] += grandes
        if n < 100 and imgs:
            r["pag_escaneadas"] += 1
        if len(pagina.get_drawings()) > 150:
            r["pag_vetoriais"] += 1
        try:
            r["tabelas"] += len(pagina.find_tables().tables)
        except Exception:
            pass
        for k, v in legendas(texto).items():
            r[k] += v
    return r


def info_docx(caminho):
    import docx

    d = docx.Document(caminho)
    texto = "\n".join(p.text for p in d.paragraphs)
    with zipfile.ZipFile(caminho) as z:
        nomes = z.namelist()
    return dict(
        caracteres=len(texto),
        tabelas=len(d.tables),
        docx_imagens=sum(1 for n in nomes if n.startswith("word/media/")),
        docx_graficos=sum(1 for n in nomes if re.match(r"word/charts/chart\d+\.xml", n)),
        **legendas(texto),
    )


def info_texto(texto):
    return dict(
        caracteres=len(texto),
        tabelas_md=len(MD_TABELA.findall(texto)),
        tabelas_html=len(HTML_TABELA.findall(texto)),
        refs_imagem=len(IMG_REF.findall(texto)),
        **legendas(texto),
    )


def analisa(args):
    caminho, raiz = args
    ext = caminho.rsplit(".", 1)[-1].lower()
    r = dict(caminho=os.path.relpath(caminho, raiz), ext=ext,
             tamanho_kb=round(os.path.getsize(caminho) / 1024))
    try:
        if ext == "pdf":
            r.update(info_pdf(caminho))
        elif ext == "docx":
            r.update(info_docx(caminho))
        elif ext == "json":
            j = json.load(open(caminho, encoding="utf-8"))
            r.update(info_texto(j.get("corpo") or ""))
            r["tipo_ato"] = j.get("tipo")
            r["n_anexos"] = len(j.get("arquivos") or [])
        elif ext == "md":
            r.update(info_texto(open(caminho, encoding="utf-8", errors="replace").read()))
    except Exception as e:  # registra e segue: o erro também é informação do levantamento
        r["erro"] = repr(e)[:200]
    return r


def resumo(linhas):
    def n(f):
        return sum(1 for r in linhas if f(r))

    def soma(campo, f=lambda r: True):
        return sum(int(r.get(campo) or 0) for r in linhas if f(r))

    print(f"\nArquivos: {len(linhas)} | por extensão: {dict(Counter(r['ext'] for r in linhas))}")
    print(f"Tamanho total: {soma('tamanho_kb') / 1024:.1f} MB | erros de leitura: {n(lambda r: r.get('erro'))}")

    pdf = [r for r in linhas if r["ext"] == "pdf" and not r.get("erro")]
    if pdf:
        pags = sorted(int(r["paginas"]) for r in pdf)
        esc = lambda r: int(r["pag_escaneadas"]) >= 0.8 * int(r["paginas"])
        print(f"\nPDF: {len(pdf)} | páginas: {sum(pags)} (mediana {pags[len(pags) // 2]}, máx {pags[-1]})")
        print(f"  escaneados (>=80% das páginas): {n(lambda r: r in pdf and esc(r))}")
        print(f"  parcialmente escaneados: {n(lambda r: r in pdf and 0 < int(r['pag_escaneadas']) and not esc(r))}")
        print(f"  com tabelas: {n(lambda r: r in pdf and int(r['tabelas']))} (total {soma('tabelas', lambda r: r in pdf)})")
        print(f"  com imagens relevantes: {n(lambda r: r in pdf and int(r['imgs_relevantes']))} (total {soma('imgs_relevantes', lambda r: r in pdf)})")
        print(f"  com páginas vetoriais (gráficos/diagramas/desenhos): {n(lambda r: r in pdf and int(r['pag_vetoriais']))}")
        print(f"  com legenda Figura/Gráfico/Tabela: {n(lambda r: r in pdf and int(r['leg_figura']))}"
              f"/{n(lambda r: r in pdf and int(r['leg_grafico']))}/{n(lambda r: r in pdf and int(r['leg_tabela']))}")

    dx = [r for r in linhas if r["ext"] == "docx" and not r.get("erro")]
    if dx:
        print(f"\nDOCX: {len(dx)} | com tabelas: {n(lambda r: r in dx and int(r['tabelas']))}"
              f" | com imagens: {n(lambda r: r in dx and int(r['docx_imagens']))}"
              f" | com gráficos nativos: {n(lambda r: r in dx and int(r['docx_graficos']))}")

    for ext in ("json", "md"):
        g = [r for r in linhas if r["ext"] == ext and not r.get("erro")]
        if not g:
            continue
        c = sorted(int(r["caracteres"]) for r in g)
        print(f"\n{ext.upper()}: {len(g)} | caracteres: mediana {c[len(c) // 2]}, máx {c[-1]}")
        print(f"  com tabela Markdown: {n(lambda r: r in g and int(r['tabelas_md']))}"
              f" | com tabela HTML: {n(lambda r: r in g and int(r['tabelas_html']))}"
              f" | com referência a imagem: {n(lambda r: r in g and int(r['refs_imagem']))}")
        if ext == "json":
            print(f"  por tipo de ato: {dict(Counter(r['tipo_ato'] for r in g).most_common())}")
            print(f"  com anexos: {n(lambda r: r in g and int(r['n_anexos']))} (total {soma('n_anexos', lambda r: r in g)})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fonte", choices=["aneel", "cemig"])
    ap.add_argument("--raiz", default=RAIZ_PADRAO, help="pasta da competição baixada pelo kagglehub")
    ap.add_argument("--saida", default="docs/dados")
    ap.add_argument("--processos", type=int, default=os.cpu_count())
    a = ap.parse_args()

    base = os.path.join(a.raiz, a.fonte)
    if not os.path.isdir(base):
        sys.exit(f"Pasta não encontrada: {base}. Baixe os dados (ver README) ou use --raiz.")
    arquivos = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(base) for f in fs if not f.startswith("."))
    print(f"Analisando {len(arquivos)} arquivos de {base} ...", flush=True)

    with ProcessPoolExecutor(a.processos) as ex:
        linhas = list(ex.map(analisa, [(p, base) for p in arquivos], chunksize=4))

    os.makedirs(a.saida, exist_ok=True)
    destino = os.path.join(a.saida, f"inventario_{a.fonte}.csv")
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)
    print(f"CSV salvo em {destino}")
    resumo(linhas)


if __name__ == "__main__":
    main()
