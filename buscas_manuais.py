from __future__ import annotations

import numpy as np
from numba import njit


@njit(cache=True)
def _bfs_csr(indptr, indices, n, fonte):
    visitado = np.zeros(n, dtype=np.uint8)
    fila = np.empty(n, dtype=np.int32)
    ordem = np.empty(n, dtype=np.int32)
    inicio = 0
    fim = 0
    quantidade = 0
    fila[fim] = fonte
    fim += 1
    visitado[fonte] = 1
    while inicio < fim:
        u = fila[inicio]
        inicio += 1
        ordem[quantidade] = u
        quantidade += 1
        for pos in range(indptr[u], indptr[u + 1]):
            v = indices[pos]
            if visitado[v] == 0:
                visitado[v] = 1
                fila[fim] = v
                fim += 1
    return ordem[:quantidade]


@njit(cache=True)
def _dfs_csr(indptr, indices, n, fonte):
    visitado = np.zeros(n, dtype=np.uint8)
    cursor = indptr[:-1].copy()
    pilha = np.empty(n, dtype=np.int32)
    ordem = np.empty(n, dtype=np.int32)
    profundidade = 1
    quantidade = 1
    pilha[0] = fonte
    ordem[0] = fonte
    visitado[fonte] = 1
    while profundidade > 0:
        u = pilha[profundidade - 1]
        if cursor[u] < indptr[u + 1]:
            v = indices[cursor[u]]
            cursor[u] += 1
            if visitado[v] == 0:
                visitado[v] = 1
                ordem[quantidade] = v
                quantidade += 1
                pilha[profundidade] = v
                profundidade += 1
        else:
            profundidade -= 1
    return ordem[:quantidade]



@njit(cache=True)
def _bfs_distances_csr(indptr, indices, n, fonte):
    distancias = np.full(n, -1, dtype=np.int32)
    fila = np.empty(n, dtype=np.int32)
    inicio = 0
    fim = 0
    fila[fim] = fonte
    fim += 1
    distancias[fonte] = 0

    while inicio < fim:
        u = fila[inicio]
        inicio += 1
        proxima = distancias[u] + 1
        for pos in range(indptr[u], indptr[u + 1]):
            v = indices[pos]
            if distancias[v] == -1:
                distancias[v] = proxima
                fila[fim] = v
                fim += 1
    return distancias

def bfs_csr(indptr: np.ndarray, indices: np.ndarray, n: int, fonte: int) -> np.ndarray:
    if not 0 <= fonte < n:
        raise ValueError("Vertice-fonte fora do intervalo.")
    return _bfs_csr(indptr, indices, n, fonte)


def dfs_csr(indptr: np.ndarray, indices: np.ndarray, n: int, fonte: int) -> np.ndarray:
    if not 0 <= fonte < n:
        raise ValueError("Vertice-fonte fora do intervalo.")
    return _dfs_csr(indptr, indices, n, fonte)


def bfs_distances_csr(
    indptr: np.ndarray, indices: np.ndarray, n: int, fonte: int
) -> np.ndarray:
    if n < 0 or not 0 <= fonte < n:
        raise ValueError("Vertice-fonte fora do intervalo.")
    if len(indptr) != n + 1 or int(indptr[-1]) != len(indices):
        raise ValueError("Estrutura CSR inconsistente.")
    return _bfs_distances_csr(indptr, indices, n, fonte)
