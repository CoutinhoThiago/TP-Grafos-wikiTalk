from __future__ import annotations

import csv
import gzip
import math
import statistics
import sys
import time
from pathlib import Path

import igraph as ig
import numpy as np
from scipy.stats import norm, t as student_t

from algoritmos_manuais import (
    bellman_ford_manual,
    dijkstra_manual,
    floyd_warshall_manual,
    kruskal_manual,
    prim_manual,
    tarjan_manual,
)
from buscas_manuais import bfs_csr, dfs_csr

ARQUIVO = Path("data/wiki-Talk.txt.gz")
PASTA = Path("resultados")
REPETICOES = 30
FONTE_ORIGINAL = 3215
TAMANHO_TARJAN_DIJKSTRA_BF = 600
TAMANHO_FLOYD = 80
TAMANHO_MST = 2500


def carregar_grafo() -> ig.Graph:
    if not ARQUIVO.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {ARQUIVO.resolve()}")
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


def csr_do_grafo(grafo: ig.Graph) -> tuple[np.ndarray, np.ndarray]:
    matriz = grafo.get_adjacency_sparse().tocsr()
    matriz.sum_duplicates()
    matriz.eliminate_zeros()
    matriz.sort_indices()
    indptr = np.asarray(matriz.indptr, dtype=np.int64)
    indices = np.asarray(matriz.indices, dtype=np.int32)
    return indptr, indices


def intervalo_confianca_95(valores: list[float]) -> tuple[float, float, float, float, str]:
    if not valores:
        raise ValueError("Nao ha medicoes para calcular intervalo de confianca.")
    media = statistics.mean(valores)
    desvio = statistics.stdev(valores) if len(valores) > 1 else 0.0
    if len(valores) >= 30:
        critico = float(norm.ppf(0.975))
        distribuicao = "Normal (Z)"
    else:
        critico = float(student_t.ppf(0.975, df=len(valores) - 1))
        distribuicao = "t-Student"
    margem = critico * desvio / math.sqrt(len(valores))
    return media, desvio, media - margem, media + margem, distribuicao


def medir(
    nome: str,
    funcao,
    base: str,
    vertices: int,
    arestas: int,
    complexidade: str,
    observacao: str,
    resultados: list[dict],
) -> object:
    print(f"\nAquecendo {nome} (fora da amostra estatistica)...", flush=True)
    funcao()
    tempos = []
    ultimo = None
    print(f"Medindo {nome}: {REPETICOES} repeticoes | {base}", flush=True)
    for repeticao in range(REPETICOES):
        inicio = time.perf_counter()
        ultimo = funcao()
        tempos.append(time.perf_counter() - inicio)
        if repeticao in (0, 9, 19, 29):
            print(f"  {repeticao + 1}/{REPETICOES}", flush=True)
    media, desvio, limite_inf, limite_sup, distribuicao = intervalo_confianca_95(tempos)
    resultados.append({
        "algoritmo": nome,
        "base_experimental": base,
        "vertices": vertices,
        "arestas": arestas,
        "repeticoes": len(tempos),
        "tempo_medio_s": media,
        "desvio_padrao_s": desvio,
        "ic95_inferior_s": limite_inf,
        "ic95_superior_s": limite_sup,
        "distribuicao_ic": distribuicao,
        "complexidade_teorica": complexidade,
        "observacao": observacao + " Uma execucao de aquecimento foi excluida das 30 medicoes.",
    })
    return ultimo


def construir_adjacencias_direcionadas(grafo: ig.Graph):
    adj = [[] for _ in range(grafo.vcount())]
    arestas_ponderadas = []
    arestas_simples = []
    for origem, destino in grafo.get_edgelist():
        adj[origem].append((destino, 1.0))
        arestas_ponderadas.append((origem, destino, 1.0))
        arestas_simples.append((origem, destino))
    return adj, arestas_ponderadas, arestas_simples


def verificar_eulerianidade_direcionada(
    grafo: ig.Graph,
    csr_fraco: tuple[np.ndarray, np.ndarray],
) -> dict:
    entrada = grafo.degree(mode="in")
    saida = grafo.degree(mode="out")
    nao_isolados = [v for v, (i, o) in enumerate(zip(entrada, saida)) if i + o > 0]
    diferencas = [saida[v] - entrada[v] for v in nao_isolados]
    balanceado = all(d == 0 for d in diferencas)
    inicios = sum(d == 1 for d in diferencas)
    finais = sum(d == -1 for d in diferencas)
    diferencas_validas = all(d in (-1, 0, 1) for d in diferencas)

    if nao_isolados:
        indptr, indices = csr_fraco
        alcancados = bfs_csr(indptr, indices, grafo.vcount(), nao_isolados[0])
        conectado_apos_isolados = len(alcancados) == len(nao_isolados)
    else:
        conectado_apos_isolados = True

    circuito = conectado_apos_isolados and balanceado and bool(nao_isolados)
    trilha = (
        conectado_apos_isolados
        and diferencas_validas
        and ((inicios == 1 and finais == 1) or (inicios == 0 and finais == 0))
        and bool(nao_isolados)
    )
    return {
        "vertices_nao_isolados": len(nao_isolados),
        "conectividade_fraca_verificada_por_BFS_manual": conectado_apos_isolados,
        "vertices_com_grau_saida_maior_entrada": inicios,
        "vertices_com_grau_entrada_maior_saida": finais,
        "vertices_com_diferenca_de_grau_invalida": sum(d not in (-1, 0, 1) for d in diferencas),
        "todos_balanceados": balanceado,
        "trilha_euleriana_direcionada": trilha,
        "circuito_euleriano_direcionado": circuito,
        "justificativa": (
            "Foram verificados os graus de entrada/saida e a conectividade fraca "
            "entre vertices ativos por BFS manual; isolados nao afetam a decisao."
        ),
    }


def gravar_csv(caminho: Path, linhas: list[dict]) -> None:
    if not linhas:
        raise ValueError(f"Nenhum resultado para gravar em {caminho}.")
    campos = list(dict.fromkeys(chave for linha in linhas for chave in linha.keys()))
    with caminho.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, extrasaction="raise")
        escritor.writeheader()
        escritor.writerows(linhas)


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    print("Carregando o grafo original direcionado...", flush=True)
    grafo = carregar_grafo()
    print(f"Grafo: {grafo.vcount():,} vertices; {grafo.ecount():,} arestas.", flush=True)
    if FONTE_ORIGINAL >= grafo.vcount():
        raise ValueError(f"Fonte {FONTE_ORIGINAL} nao existe no grafo.")

    print("Preparando CSR direcionado e nao direcionado para as rotinas manuais...", flush=True)
    csr_direcionado = csr_do_grafo(grafo)
    grafo_fraco = grafo.as_undirected(mode="collapse")
    grafo_fraco.simplify(multiple=True, loops=True)
    csr_fraco = csr_do_grafo(grafo_fraco)

    resultados = []
    ordem_bfs = medir(
        "BFS manual (CSR/Numba)",
        lambda: bfs_csr(*csr_direcionado, grafo.vcount(), FONTE_ORIGINAL),
        "grafo original direcionado completo; fonte=3215",
        grafo.vcount(), grafo.ecount(), "O(V + E)",
        "Implementacao propria BFS iterativa em CSR, compilada por Numba; busca no sentido das arestas.",
        resultados,
    )
    ordem_dfs = medir(
        "DFS manual (CSR/Numba)",
        lambda: dfs_csr(*csr_direcionado, grafo.vcount(), FONTE_ORIGINAL),
        "grafo original direcionado completo; fonte=3215",
        grafo.vcount(), grafo.ecount(), "O(V + E)",
        "Implementacao propria DFS iterativa em CSR, compilada por Numba; busca no sentido das arestas.",
        resultados,
    )

    euler_resultado = medir(
        "Verificacao de Eulerianidade",
        lambda: verificar_eulerianidade_direcionada(grafo, csr_fraco),
        "grafo original direcionado completo",
        grafo.vcount(), grafo.ecount(), "O(V + E)",
        "Verificacao propria de balanceamento e conectividade fraca por BFS manual.",
        resultados,
    )
    gravar_csv(PASTA / "eulerianidade_parte2.csv", [
        {"metrica": chave, "valor": valor} for chave, valor in euler_resultado.items()
    ])

    print("\nPreparando amostra direcionada conectada por BFS manual...", flush=True)
    ids_direcionados = ordem_bfs[:min(TAMANHO_TARJAN_DIJKSTRA_BF, len(ordem_bfs))].tolist()
    sub_direcionado = grafo.induced_subgraph(ids_direcionados)
    adj, arestas_ponderadas, arestas_simples = construir_adjacencias_direcionadas(sub_direcionado)
    n_d, m_d = sub_direcionado.vcount(), sub_direcionado.ecount()
    fonte_local = sorted(ids_direcionados).index(FONTE_ORIGINAL)
    print(f"Amostra direcionada: {n_d:,} vertices; {m_d:,} arestas; fonte local={fonte_local}.", flush=True)

    tarjan_resultado = medir(
        "Tarjan (implementacao propria)",
        lambda: tarjan_manual(n_d, arestas_simples)[0],
        f"subgrafo direcionado induzido por BFS; V={n_d}; fonte original=3215",
        n_d, m_d, "O(V + E)",
        "Implementacao propria de Tarjan; resultado restrito a amostra de vertices.",
        resultados,
    )
    dist_dijkstra = medir(
        "Dijkstra (peso unitario)",
        lambda: dijkstra_manual(adj, fonte_local),
        f"subgrafo direcionado BFS; V={n_d}; fonte local={fonte_local}; peso=1",
        n_d, m_d, "O((V + E) log V)",
        "Implementacao propria em Python com heap; peso 1 representa um passo de comunicacao.",
        resultados,
    )
    dist_bellman = medir(
        "Bellman-Ford (peso unitario)",
        lambda: bellman_ford_manual(n_d, arestas_ponderadas, fonte_local),
        f"subgrafo direcionado BFS; V={n_d}; fonte local={fonte_local}; peso=1",
        n_d, m_d, "O(V * E)",
        "Implementacao propria; pesos unitarios e verificacao de ciclos negativos.",
        resultados,
    )

    n_fw = min(TAMANHO_FLOYD, n_d)
    sub_fw = sub_direcionado.induced_subgraph(list(range(n_fw)))
    arestas_fw = [(u, v, 1.0) for u, v in sub_fw.get_edgelist()]
    dist_floyd = medir(
        "Floyd-Warshall (implementacao propria)",
        lambda: floyd_warshall_manual(n_fw, arestas_fw),
        f"subgrafo direcionado reduzido; V={n_fw}; peso=1",
        n_fw, sub_fw.ecount(), "O(V^3) tempo; O(V^2) memoria",
        "Implementacao propria por programacao dinamica; limitada a 80 vertices pelo custo cubico.",
        resultados,
    )

    print("\nPreparando amostra conectada para Prim e Kruskal...", flush=True)
    ordem_fraca = bfs_csr(*csr_fraco, grafo.vcount(), FONTE_ORIGINAL)
    ids_mst = ordem_fraca[:min(TAMANHO_MST, len(ordem_fraca))].tolist()
    if len(ids_mst) < 2:
        raise RuntimeError("A BFS fraca nao encontrou vertices suficientes para MST.")
    sub_mst_dir = grafo.induced_subgraph(ids_mst)
    sub_mst = sub_mst_dir.as_undirected(mode="collapse")
    sub_mst.simplify(multiple=True, loops=True)
    n_mst, m_mst = sub_mst.vcount(), sub_mst.ecount()
    adj_mst = [[] for _ in range(n_mst)]
    arestas_mst = []
    for u, v in sub_mst.get_edgelist():
        adj_mst[u].append((v, 1.0))
        adj_mst[v].append((u, 1.0))
        arestas_mst.append((u, v, 1.0))
    if n_mst > 1 and m_mst < n_mst - 1:
        raise RuntimeError("A amostra MST parece desconexa; confira a BFS fraca e a projecao.")

    resultado_prim = medir(
        "Prim (implementacao propria; peso unitario)",
        lambda: prim_manual(adj_mst, 0),
        f"projecao nao direcionada simples; amostra BFS fraca; V={n_mst}; peso=1",
        n_mst, m_mst, "O(E log V) com heap binario",
        "Implementacao propria de Prim com heap; grafo projetado para nao direcionado.",
        resultados,
    )
    resultado_kruskal = medir(
        "Kruskal (implementacao propria; peso unitario)",
        lambda: kruskal_manual(n_mst, arestas_mst),
        f"projecao nao direcionada simples; amostra BFS fraca; V={n_mst}; peso=1",
        n_mst, m_mst, "O(E log E)",
        "Implementacao propria de Kruskal com Union-Find; grafo projetado para nao direcionado.",
        resultados,
    )

    gravar_csv(PASTA / "tempos_algoritmos_parte2.csv", resultados)
    distancias_iguais = len(dist_dijkstra) == len(dist_bellman) and all(
        (a == b) or (math.isinf(a) and math.isinf(b))
        for a, b in zip(dist_dijkstra, dist_bellman)
    )
    pares_floyd = int(np.isfinite(np.asarray(dist_floyd, dtype=np.float64)).sum())
    saidas = [
        {"algoritmo": "BFS", "resultado_resumido": f"{len(ordem_bfs):,} vertices alcancados a partir de 3215; implementacao manual"},
        {"algoritmo": "DFS", "resultado_resumido": f"{len(ordem_dfs):,} vertices alcancados a partir de 3215; implementacao manual"},
        {"algoritmo": "Eulerianidade", "resultado_resumido": str(euler_resultado)},
        {"algoritmo": "Tarjan", "resultado_resumido": f"{tarjan_resultado} componentes fortemente conexas na amostra; implementacao manual"},
        {"algoritmo": "Dijkstra", "resultado_resumido": f"{sum(math.isfinite(d) for d in dist_dijkstra)} vertices alcancaveis; implementacao manual"},
        {"algoritmo": "Bellman-Ford", "resultado_resumido": f"{sum(math.isfinite(d) for d in dist_bellman)} vertices alcancaveis; mesmas distancias que Dijkstra={distancias_iguais}"},
        {"algoritmo": "Floyd-Warshall", "resultado_resumido": f"{pares_floyd} pares com caminho na matriz {n_fw}x{n_fw}; implementacao manual"},
        {"algoritmo": "Prim", "resultado_resumido": f"{resultado_prim[0]} arestas; custo={resultado_prim[1]}; implementacao manual"},
        {"algoritmo": "Kruskal", "resultado_resumido": f"{resultado_kruskal[0]} arestas; custo={resultado_kruskal[1]}; implementacao manual"},
    ]
    gravar_csv(PASTA / "resultados_algoritmos_parte2.csv", saidas)
    print("\nArquivos gerados:")
    print(" - resultados/tempos_algoritmos_parte2.csv")
    print(" - resultados/resultados_algoritmos_parte2.csv")
    print(" - resultados/eulerianidade_parte2.csv")
    print("\nTodos os benchmarks usaram implementacoes proprias e 30 medicoes apos aquecimento.")


if __name__ == "__main__":
    main()
