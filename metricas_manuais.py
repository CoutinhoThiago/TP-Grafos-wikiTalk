from __future__ import annotations

import numpy as np


def coeficiente_local_manual(grafo, vertice: int) -> tuple[int, float]:
    """Calcula E(N(v)) e C_v sem chamar funcao pronta de clustering.

    C_v = 2 * E(N(v)) / (k_v * (k_v - 1)); C_v = 0 quando k_v < 2.
    O grafo fornecido deve ser nao direcionado e simples.
    """
    vizinhos = sorted(set(grafo.neighbors(vertice, mode="all")))
    grau = len(vizinhos)
    if grau < 2:
        return 0, 0.0
    conjunto_vizinhos = set(vizinhos)
    arestas_entre_vizinhos = 0
    for u in vizinhos:
        for w in grafo.neighbors(u, mode="all"):
            if w > u and w in conjunto_vizinhos:
                arestas_entre_vizinhos += 1
    coeficiente = (2.0 * arestas_entre_vizinhos) / (grau * (grau - 1))
    return arestas_entre_vizinhos, coeficiente


def ccdf_graus_todos_vertices(graus) -> tuple[np.ndarray, np.ndarray, int, int, np.ndarray]:
    """Calcula CCDF P(K>=k), incluindo vertices de grau zero no denominador."""
    valores_grau = np.asarray(graus, dtype=np.int64)
    if valores_grau.size == 0 or np.any(valores_grau < 0):
        raise ValueError("A sequencia de graus deve ser nao vazia e nao negativa.")
    histograma = np.bincount(valores_grau)
    ks = np.flatnonzero(histograma)
    acumulada = np.cumsum(histograma[::-1], dtype=np.int64)[::-1]
    ccdf = acumulada[ks] / float(valores_grau.size)
    positivos = int(valores_grau.size - histograma[0])
    mascara = ks > 0
    return ks[mascara].astype(np.int64), ccdf[mascara], positivos, int(valores_grau.size), histograma
