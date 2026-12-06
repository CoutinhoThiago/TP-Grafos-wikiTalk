from __future__ import annotations

import csv
import gzip
import math
import random
import statistics
import time
from pathlib import Path

import igraph as ig
import matplotlib.pyplot as plt
import numpy as np

from buscas_manuais import bfs_distances_csr
from metricas_manuais import coeficiente_local_manual, ccdf_graus_todos_vertices

BASE = Path(__file__).resolve().parent
ARQUIVO = BASE / "data" / "wiki-Talk.txt.gz"
PASTA = BASE / "resultados"
SEMENTE = 42
FONTES_CAMINHOS = 20
AMOSTRA_CLUSTER = 1000
GRAU_MAXIMO_CLUSTER = 2000


def carregar_grafo() -> ig.Graph:
    if not ARQUIVO.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {ARQUIVO}")
    n_declarado = None
    m_declarado = None
    arestas = []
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
        raise ValueError("Contagem das arestas difere do cabecalho SNAP.")
    return ig.Graph(n=n_declarado, edges=arestas, directed=True)


def salvar_csv(caminho: Path, cabecalho: list[str], linhas: list[list]) -> None:
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)


def csr_do_grafo(grafo: ig.Graph) -> tuple[np.ndarray, np.ndarray]:
    matriz = grafo.get_adjacency_sparse().tocsr()
    matriz.sum_duplicates()
    matriz.eliminate_zeros()
    matriz.sort_indices()
    return (
        np.asarray(matriz.indptr, dtype=np.int64),
        np.asarray(matriz.indices, dtype=np.int32),
    )


def distancia_media_por_fontes_manual(
    csr: tuple[np.ndarray, np.ndarray],
    n: int,
    fontes: list[int],
):
    indptr, indices = csr
    medias = []
    linhas = []
    for posicao, fonte in enumerate(fontes, start=1):
        distancias = bfs_distances_csr(indptr, indices, n, fonte)
        validas = distancias[distancias >= 0]
        if validas.size > 1:
            media = float(validas.sum(dtype=np.float64) / (validas.size - 1))
            excentricidade = int(validas.max())
            medias.append(media)
            linhas.append([fonte, media, excentricidade, int(validas.size)])
        print(f"  BFS manual de caminhos: {posicao}/{len(fontes)} fontes", flush=True)
    if not medias:
        raise RuntimeError("Nao foi possivel calcular distancias nas fontes amostradas.")
    return statistics.mean(medias), linhas


def clustering_manual_por_amostra(grafo: ig.Graph, rng: random.Random):
    quantidade = min(AMOSTRA_CLUSTER, grafo.vcount())
    amostra = rng.sample(range(grafo.vcount()), quantidade)
    graus = grafo.degree(amostra)
    coeficientes = []
    linhas = []
    excluidos = 0
    for vertice, grau in zip(amostra, graus):
        if grau > GRAU_MAXIMO_CLUSTER:
            excluidos += 1
            linhas.append([vertice, grau, "", "", "excluido_limite_grau"])
            continue
        arestas_vizinhos, coeficiente = coeficiente_local_manual(grafo, vertice)
        coeficientes.append(coeficiente)
        linhas.append([vertice, grau, arestas_vizinhos, coeficiente, "calculado_manualmente"])
    if not coeficientes:
        raise RuntimeError("Todos os vertices da amostra foram excluidos pelo limite de grau.")
    return statistics.mean(coeficientes), quantidade, excluidos, linhas


def ajustar_cauda_ccdf(valores, ccdf, histograma, total_vertices):
    if len(valores) < 5:
        return None
    graus_positivos = np.arange(1, len(histograma), dtype=np.int64)
    contagens_positivas = histograma[1:].astype(np.int64)
    total_positivo = int(contagens_positivas.sum())
    if total_positivo < 10:
        return None
    alvo = math.ceil(0.90 * total_positivo)
    xmin_idx = int(np.searchsorted(np.cumsum(contagens_positivas), alvo))
    xmin = int(graus_positivos[min(xmin_idx, len(graus_positivos) - 1)])
    mascara = valores >= xmin
    x = np.log(valores[mascara].astype(np.float64))
    y = np.log(ccdf[mascara].astype(np.float64))
    if len(x) < 3 or np.ptp(x) == 0:
        return None
    slope, intercept = np.polyfit(x, y, 1)
    previsto = slope * x + intercept
    ss_res = float(np.sum((y - previsto) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    vertices_cauda = int(histograma[xmin:].sum())
    return xmin, float(slope), 1.0 - float(slope), r2, int(mascara.sum()), vertices_cauda


def atualizar_metricas_parte1(
    distancia_media: float,
    linhas_fontes: list[list],
    cluster_media: float,
    tamanho_amostra: int,
    excluidos: int,
    tempo_caminhos: float,
) -> None:
    caminho = PASTA / "metricas_caminhos_clusterizacao.csv"
    linhas = []
    with caminho.open("r", encoding="utf-8-sig", newline="") as arquivo:
        for row in csv.DictReader(arquivo):
            if row["metrica"] == "distancia_media_amostral":
                row["valor"] = repr(distancia_media)
                row["observacao"] = f"Media de distancias de {len(linhas_fontes)} fontes, calculada por BFS manual em CSR; semente 42."
            elif row["metrica"] == "diametro_amostral_limite_inferior":
                row["valor"] = str(max(int(r[2]) for r in linhas_fontes))
                row["observacao"] = "Maior excentricidade encontrada na amostra; limite inferior do diametro real. BFS manual."
            elif row["metrica"] == "raio_amostral_limite_superior":
                row["valor"] = str(min(int(r[2]) for r in linhas_fontes))
                row["observacao"] = "Menor excentricidade encontrada na amostra; limite superior do raio real. BFS manual."
            elif row["metrica"] == "quantidade_fontes_caminhos":
                row["valor"] = str(len(linhas_fontes))
            elif row["metrica"] == "tempo_calculo_caminhos_segundos":
                row["valor"] = repr(tempo_caminhos)
            elif row["metrica"] == "clusterizacao_media_amostral":
                row["valor"] = repr(cluster_media)
                row["observacao"] = f"Media manual dos coeficientes locais de {tamanho_amostra - excluidos} vertices elegiveis; amostra sorteada de {tamanho_amostra}; semente 42."
            elif row["metrica"] == "tamanho_amostra_clusterizacao":
                row["valor"] = str(tamanho_amostra)
            elif row["metrica"] == "vertices_excluidos_amostra_clusterizacao":
                row["valor"] = str(excluidos)
            elif row["metrica"] == "triangulos_totais":
                row["valor"] = "nao calculado exatamente"
                row["observacao"] = "Nao foi realizada contagem independente exata; ver estimativa auxiliar em triangulos_parte1.csv."
            linhas.append(row)
    salvar_csv(caminho, ["metrica", "valor", "observacao"], [
        [row["metrica"], row["valor"], row["observacao"]] for row in linhas
    ])


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    print("Carregando grafo e extraindo a maior componente fraca...", flush=True)
    grafo = carregar_grafo()
    maior_fraca = grafo.connected_components(mode="weak").giant()
    projecao = maior_fraca.as_undirected(mode="collapse")
    projecao.simplify(multiple=True, loops=True)
    n, m = projecao.vcount(), projecao.ecount()

    print(f"Projecao analisada: {n:,} vertices, {m:,} arestas nao direcionadas.", flush=True)
    csr = csr_do_grafo(projecao)
    graus_projecao = np.diff(csr[0]).astype(np.int64)
    grau_medio = float(graus_projecao.mean())
    p_er = grau_medio / (n - 1) if n > 1 else float("nan")
    l_er = math.log(n) / math.log(grau_medio) if n > 1 and grau_medio > 1 else float("nan")

    rng_caminhos = random.Random(SEMENTE)
    fontes = rng_caminhos.sample(range(n), min(FONTES_CAMINHOS, n))
    print("Calculando L(G) por BFS manual em CSR...", flush=True)
    inicio = time.perf_counter()
    l_real, linhas_fontes = distancia_media_por_fontes_manual(csr, n, fontes)
    tempo_caminhos = time.perf_counter() - inicio
    salvar_csv(
        PASTA / "fontes_small_world.csv",
        ["vertice_na_componente", "distancia_media", "excentricidade", "vertices_alcancados"],
        linhas_fontes,
    )
    salvar_csv(
        PASTA / "medidas_caminhos_amostra.csv",
        ["indice_vertice_na_componente", "distancia_media_aos_demais", "excentricidade", "vertices_alcancados"],
        linhas_fontes,
    )

    rng_cluster = random.Random(SEMENTE)
    print("Calculando C(G) por contagem manual de arestas entre vizinhos...", flush=True)
    c_real, tamanho_amostra, excluidos, linhas_cluster = clustering_manual_por_amostra(
        projecao, rng_cluster
    )
    salvar_csv(
        PASTA / "clusterizacao_manual_amostra.csv",
        ["vertice_na_componente", "grau", "arestas_entre_vizinhos", "coeficiente_local", "status"],
        linhas_cluster,
    )
    atualizar_metricas_parte1(
        l_real, linhas_fontes, c_real, tamanho_amostra, excluidos, tempo_caminhos
    )

    razao_l = l_real / l_er if math.isfinite(l_er) and l_er > 0 else float("nan")
    razao_c = c_real / p_er if math.isfinite(p_er) and p_er > 0 else float("nan")
    sigma = razao_c / razao_l if math.isfinite(razao_l) and razao_l > 0 else float("nan")
    small_world = [
        ["vertices_componente", n, "Maior componente fraca projetada como nao direcionada simples."],
        ["arestas_projecao", m, "Arestas reciprocas colapsadas; lacos e paralelas removidos."],
        ["grau_medio_projecao", grau_medio, "Obtido pela estrutura CSR da projecao."],
        ["L_real_estimado", l_real, f"Media de {len(linhas_fontes)} fontes; BFS manual em CSR; estimativa amostral."],
        ["L_ER_aproximado", l_er, "Aproximacao analitica ln(n)/ln(<k>) para ER com mesmo n e grau medio."],
        ["C_real_estimado", c_real, f"Coeficiente medio local calculado manualmente em {tamanho_amostra - excluidos} vertices; {excluidos} excluidos por grau > {GRAU_MAXIMO_CLUSTER}."],
        ["C_ER_aproximado", p_er, "Para ER, clustering esperado aproximadamente p=<k>/(n-1)."],
        ["L_real_sobre_L_ER", razao_l, "Razao observada/ER; valores menores que 1 indicam caminhos observados mais curtos que a aproximacao ER."],
        ["C_real_sobre_C_ER", razao_c, "Razao entre clustering observado e esperado no ER aproximado."],
        ["indice_sigma_heuristico", sigma, "Indicador auxiliar (C/C_ER)/(L/L_ER); nao substitui a avaliacao dos dois criterios."],
    ]
    salvar_csv(PASTA / "small_world_comparacao.csv", ["metrica", "valor", "observacao"], small_world)

    print("Calculando CCDF dos graus de entrada, saida e total...", flush=True)
    graus_entrada = np.asarray(grafo.degree(mode="in"), dtype=np.int64)
    graus_saida = np.asarray(grafo.degree(mode="out"), dtype=np.int64)
    graus_total = graus_entrada + graus_saida
    series = {"entrada": graus_entrada, "saida": graus_saida, "total": graus_total}
    ajustes = []
    fig, ax = plt.subplots(figsize=(9, 6))
    for nome, graus in series.items():
        x, y, n_positivos, n_vertices, histograma = ccdf_graus_todos_vertices(graus)
        ax.loglog(x, y, marker=".", linestyle="none", label=f"Grau {nome}")
        ajuste = ajustar_cauda_ccdf(x, y, histograma, n_vertices)
        if ajuste:
            xmin, slope, gamma, r2, pontos_cauda, vertices_cauda = ajuste
            mascara = x >= xmin
            ax.loglog(x[mascara], np.exp(np.polyfit(np.log(x[mascara]), np.log(y[mascara]), 1)[1]) * x[mascara] ** slope,
                      linestyle="--", linewidth=1)
            ajustes.append([
                nome, xmin, slope, gamma, r2, n_positivos, n_vertices,
                pontos_cauda, vertices_cauda,
                "CCDF com denominador em todos os vertices, inclusive grau zero; ajuste log-log descritivo, sem teste KS/MLE formal.",
            ])
        else:
            ajustes.append([
                nome, "nao calculado", "nao calculado", "nao calculado", "nao calculado",
                n_positivos, n_vertices, 0, 0, "Amostra insuficiente para ajuste descritivo.",
            ])
    ax.set_xlabel("Grau k (escala log)")
    ax.set_ylabel("CCDF: P(K >= k), denominador = todos os vertices")
    ax.set_title("Distribuicao acumulada complementar dos graus - wiki-Talk")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(PASTA / "ccdf_graus_loglog.png", dpi=200)
    plt.close(fig)
    salvar_csv(
        PASTA / "ajuste_lei_potencia_ccdf.csv",
        ["tipo_grau", "xmin_percentil90", "inclinacao_ccdf", "gamma_estimado", "r2_linear",
         "vertices_grau_positivo", "vertices_totais_denominador", "pontos_na_cauda",
         "vertices_na_cauda", "observacao"],
        ajustes,
    )

    print("\nResumo small-world:")
    print(f"L real estimado (BFS manual): {l_real:.6f}; L_ER aproximado: {l_er:.6f}; razao={razao_l:.6f}")
    print(f"C real estimado (formula manual): {c_real:.8f}; C_ER aproximado: {p_er:.12g}; razao={razao_c:.6g}")
    print("CCDF: denominador inclui todos os vertices, inclusive grau zero.")
    print("Os ajustes da lei de potencia sao descritivos; R2 nao comprova uma lei de potencia.")


if __name__ == "__main__":
    main()
