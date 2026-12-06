from __future__ import annotations

import csv
import gzip
import gc
import math
import random
import statistics
import time
from pathlib import Path

import igraph as ig
import matplotlib.pyplot as plt
import numpy as np

ARQUIVO = Path("data/wiki-Talk.txt.gz")
PASTA = Path("resultados")
SEMENTE = 42
FRACAO_REMOCAO = 0.05
REPETICOES_ALEATORIAS = 30
FONTES_DISTANCIA_POR_CASO = 5
LIMITE_DISTANCIA_EXATA = 100
TAMANHO_GRAFO_ORIGINAL = 0


def carregar_grafo() -> ig.Graph:
    if not ARQUIVO.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {ARQUIVO.resolve()}")
    arestas = []
    n_declarado = None
    m_declarado = None
    with gzip.open(ARQUIVO, "rt", encoding="utf-8") as arquivo:
        for numero, linha in enumerate(arquivo, 1):
            if linha.startswith("# Nodes:"):
                partes = linha.replace("#", "").split()
                n_declarado, m_declarado = int(partes[1]), int(partes[3])
                continue
            if not linha.strip() or linha.startswith("#"):
                continue
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(f"Linha {numero} invalida: {linha!r}")
            arestas.append((int(partes[0]), int(partes[1])))
    if n_declarado is None or len(arestas) != m_declarado:
        raise ValueError("Contagem do arquivo difere do cabecalho SNAP ou cabecalho ausente.")
    return ig.Graph(n=n_declarado, edges=arestas, directed=True)


def salvar_csv(caminho: Path, linhas: list[dict]) -> None:
    if not linhas:
        raise ValueError(f"Nenhuma linha para gravar em {caminho}.")
    campos = list(dict.fromkeys(chave for linha in linhas for chave in linha.keys()))
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, extrasaction="raise")
        escritor.writeheader()
        escritor.writerows(linhas)


def medir_residual(grafo: ig.Graph, rng: random.Random) -> dict:
    n = grafo.vcount()
    componentes_obj = grafo.connected_components(mode="weak")
    tamanhos = componentes_obj.sizes()
    maior = max(tamanhos) if tamanhos else 0
    componentes = len(tamanhos)
    graus = grafo.degree(mode="all")
    isolados = sum(grau == 0 for grau in graus)
    fracao_isolados = isolados / n if n else 0.0

    distancia_media = float("nan")
    fontes_usadas = 0
    metodo_distancia = "nao calculada: componente vazia ou unitária"
    if maior > 1:
        gigante = componentes_obj.giant()
        if gigante.vcount() <= LIMITE_DISTANCIA_EXATA:
            fontes = list(range(gigante.vcount()))
            metodo_distancia = "exata: todas as fontes da maior componente"
        else:
            fontes = rng.sample(
                range(gigante.vcount()),
                min(FONTES_DISTANCIA_POR_CASO, gigante.vcount()),
            )
            metodo_distancia = f"estimativa: {len(fontes)} fontes uniformemente sorteadas"
        medias = []
        for fonte in fontes:
            distancias = gigante.distances(source=[fonte], mode="all")[0]
            finitas = [d for d in distancias if math.isfinite(d)]
            if len(finitas) > 1:
                medias.append(sum(finitas) / (len(finitas) - 1))
        if medias:
            distancia_media = statistics.mean(medias)
            fontes_usadas = len(medias)
        del gigante

    return {
        "vertices_remanescentes": n,
        "arestas_remanescentes": grafo.ecount(),
        "maior_componente_vertices": maior,
        "maior_componente_fracao_remanescente": maior / n if n else 0.0,
        "maior_componente_fracao_original": maior / TAMANHO_GRAFO_ORIGINAL if TAMANHO_GRAFO_ORIGINAL else 0.0,
        "numero_componentes": componentes,
        "distancia_media_amostral": distancia_media,
        "fontes_distancia_utilizadas": fontes_usadas,
        "metodo_calculo_distancia": metodo_distancia,
        "vertices_isolados": isolados,
        "fracao_vertices_isolados": fracao_isolados,
    }


def resumir_aleatorio(linhas: list[dict], campos: list[str], ataque: dict) -> list[dict]:
    resumo = []
    for campo in campos:
        valores = [float(l[campo]) for l in linhas if math.isfinite(float(l[campo]))]
        resumo.append({
            "metrica": campo,
            "media": statistics.mean(valores) if valores else float("nan"),
            "desvio_padrao": statistics.stdev(valores) if len(valores) > 1 else 0.0,
            "minimo": min(valores) if valores else float("nan"),
            "maximo": max(valores) if valores else float("nan"),
            "repeticoes_validas": len(valores),
            "valor_ataque_direcionado": ataque.get(campo, float("nan")),
        })
    return resumo


def gerar_boxplots(resultados_aleatorios: list[dict], ataque: dict) -> None:
    configuracoes = [
        ("maior_componente_fracao_original", "Maior componente / vertices originais", False),
        ("numero_componentes", "Numero de componentes (escala simetrica log)", True),
        ("distancia_media_amostral", "Distancia media na maior componente", False),
        ("fracao_vertices_isolados", "Fracao de vertices isolados", False),
    ]
    fig, eixos = plt.subplots(2, 2, figsize=(13, 9))
    for eixo, (campo, titulo, escala_log) in zip(eixos.flat, configuracoes):
        valores = [
            float(l[campo]) for l in resultados_aleatorios
            if l.get(campo) not in (None, "", "nan") and math.isfinite(float(l[campo]))
        ]
        if not valores:
            raise ValueError(f"Nenhuma medicao valida para boxplot: {campo}")
        ataque_valor = float(ataque[campo])
        eixo.boxplot([valores], positions=[1], widths=0.45, showmeans=False)
        media = statistics.mean(valores)
        desvio = statistics.stdev(valores) if len(valores) > 1 else 0.0
        eixo.errorbar([1], [media], yerr=[desvio], fmt="o", capsize=5,
                      label="Media +/- desvio-padrao")
        eixo.scatter([2], [ataque_valor], marker="D", s=55,
                     label="Ataque por grau 5%")
        eixo.set_xticks([1, 2], ["Falha aleatoria", "Ataque por grau"])
        if escala_log:
            eixo.set_yscale("log")
        eixo.set_title(titulo)
        eixo.grid(True, axis="y", alpha=0.25)
        eixo.legend(fontsize=8)
    fig.suptitle("Robustez do wiki-Talk: falhas aleatorias e ataque direcionado")
    fig.tight_layout()
    fig.savefig(PASTA / "boxplot_robustez.png", dpi=200)
    plt.close(fig)


def main() -> None:
    global TAMANHO_GRAFO_ORIGINAL
    PASTA.mkdir(exist_ok=True)
    rng = random.Random(SEMENTE)
    inicio_total = time.perf_counter()

    print("Carregando grafo direcionado...", flush=True)
    direcionado = carregar_grafo()
    print("Extraindo maior componente fracamente conexa...", flush=True)
    maior_fraca = direcionado.connected_components(mode="weak").giant()
    print("Criando projecao nao direcionada simples...", flush=True)
    base = maior_fraca.as_undirected(mode="collapse")
    base.simplify(multiple=True, loops=True)
    TAMANHO_GRAFO_ORIGINAL = base.vcount()
    quantidade_remover = int(FRACAO_REMOCAO * TAMANHO_GRAFO_ORIGINAL)
    print(
        f"Base: {base.vcount():,} vertices, {base.ecount():,} arestas; "
        f"remocao={quantidade_remover:,} ({FRACAO_REMOCAO:.0%}).",
        flush=True,
    )

    baseline = medir_residual(base, rng)
    baseline["cenario"] = "baseline"
    baseline["repeticao"] = 0
    salvar_csv(PASTA / "robustez_baseline.csv", [baseline])

    resultados_aleatorios = []
    for repeticao in range(1, REPETICOES_ALEATORIAS + 1):
        print(f"Remocao aleatoria: repeticao {repeticao}/{REPETICOES_ALEATORIAS}", flush=True)
        removidos = rng.sample(range(base.vcount()), quantidade_remover)
        residual = base.copy()
        residual.delete_vertices(removidos)
        metricas = medir_residual(residual, rng)
        metricas["cenario"] = "aleatorio_5_porcento"
        metricas["repeticao"] = repeticao
        metricas["vertices_removidos"] = quantidade_remover
        metricas["criterio_desempate_ataque"] = "nao aplicavel a falha aleatoria"
        resultados_aleatorios.append(metricas)
        del residual
        gc.collect()

    print("Calculando ataque direcionado por grau...", flush=True)
    graus = np.asarray(base.degree(mode="all"), dtype=np.int64)
    indices_ataque = np.lexsort((np.arange(len(graus), dtype=np.int64), -graus))[:quantidade_remover]
    residual_ataque = base.copy()
    residual_ataque.delete_vertices(indices_ataque.tolist())
    ataque = medir_residual(residual_ataque, rng)
    ataque["cenario"] = "ataque_direcionado_top_grau_5_porcento"
    ataque["repeticao"] = 1
    ataque["vertices_removidos"] = quantidade_remover
    ataque["criterio_desempate_ataque"] = "grau decrescente; em empate, ID local crescente"

    resultados = resultados_aleatorios + [ataque]
    if len(resultados_aleatorios) != REPETICOES_ALEATORIAS:
        raise RuntimeError("A quantidade de repeticoes aleatorias nao corresponde a configuracao.")
    if sum(r.get("cenario") == "ataque_direcionado_top_grau_5_porcento" for r in resultados) != 1:
        raise RuntimeError("Deve existir exatamente um ataque direcionado.")
    salvar_csv(PASTA / "robustez_resultados.csv", resultados)
    campos = [
        "maior_componente_vertices",
        "maior_componente_fracao_remanescente",
        "maior_componente_fracao_original",
        "numero_componentes",
        "distancia_media_amostral",
        "vertices_isolados",
        "fracao_vertices_isolados",
    ]
    salvar_csv(PASTA / "robustez_resumo.csv", resumir_aleatorio(resultados_aleatorios, campos, ataque))
    gerar_boxplots(resultados_aleatorios, ataque)

    print("\nArquivos gerados:")
    print(" - resultados/robustez_baseline.csv")
    print(" - resultados/robustez_resultados.csv")
    print(" - resultados/robustez_resumo.csv")
    print(" - resultados/boxplot_robustez.png")
    print(f"Tempo total: {time.perf_counter() - inicio_total:.2f} segundos", flush=True)
    print("Centralidade do ataque: grau total na projecao nao direcionada simples.")
    print("Distancia: estimada por 5 fontes quando LCC > 100 vertices; exata ate 100 vertices.")


if __name__ == "__main__":
    main()
