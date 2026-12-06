"""Implementacoes didaticas de algoritmos de grafos sem dependencia de igraph.

Trabalho desgracado pra fazer mesmo com ia deveria valer mais 
"""
from __future__ import annotations

import heapq
import math
from typing import Iterable, Sequence

Adjacency = Sequence[Sequence[tuple[int, float]]]
WeightedEdge = tuple[int, int, float]
Edge = tuple[int, int]


def dijkstra_manual(adj: Adjacency, fonte: int = 0) -> list[float]:
    """Menores distancias em grafo com pesos nao negativos: O((V+E) log V)."""
    n = len(adj)
    if not 0 <= fonte < n:
        raise ValueError("Vertice-fonte fora do intervalo.")
    dist = [math.inf] * n
    dist[fonte] = 0.0
    fila = [(0.0, fonte)]
    while fila:
        distancia, u = heapq.heappop(fila)
        if distancia != dist[u]:
            continue
        for v, peso in adj[u]:
            if peso < 0:
                raise ValueError("Dijkstra exige pesos nao negativos.")
            alternativa = distancia + peso
            if alternativa < dist[v]:
                dist[v] = alternativa
                heapq.heappush(fila, (alternativa, v))
    return dist


def bellman_ford_manual(
    n: int,
    arestas: Iterable[WeightedEdge],
    fonte: int = 0,
) -> list[float]:
    """Menores distancias com pesos arbitrarios: O(VE) no pior caso."""
    if n < 0 or not 0 <= fonte < n:
        raise ValueError("Numero de vertices ou vertice-fonte invalido.")
    edges = list(arestas)
    dist = [math.inf] * n
    dist[fonte] = 0.0
    for _ in range(max(0, n - 1)):
        mudou = False
        for u, v, peso in edges:
            if not (0 <= u < n and 0 <= v < n):
                raise ValueError("Aresta contem vertice fora do intervalo.")
            if math.isfinite(dist[u]) and dist[u] + peso < dist[v]:
                dist[v] = dist[u] + peso
                mudou = True
        if not mudou:
            break
    for u, v, peso in edges:
        if math.isfinite(dist[u]) and dist[u] + peso < dist[v]:
            raise ValueError("Ciclo de peso negativo alcancavel detectado.")
    return dist


def floyd_warshall_manual(n: int, arestas: Iterable[WeightedEdge]):
    """Matriz de menores distancias: O(V^3) tempo e O(V^2) memoria."""
    if n < 0:
        raise ValueError("Numero de vertices invalido.")
    dist = [[math.inf] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, peso in arestas:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("Aresta contem vertice fora do intervalo.")
        if peso < dist[u][v]:
            dist[u][v] = peso
    for k in range(n):
        linha_k = dist[k]
        for i in range(n):
            dik = dist[i][k]
            if not math.isfinite(dik):
                continue
            linha_i = dist[i]
            for j in range(n):
                alternativa = dik + linha_k[j]
                if alternativa < linha_i[j]:
                    linha_i[j] = alternativa
    return dist


def tarjan_manual(n: int, arestas: Iterable[Edge]) -> tuple[int, list[list[int]]]:
    """Componentes fortemente conexas por Tarjan: O(V+E), versao recursiva."""
    if n < 0:
        raise ValueError("Numero de vertices invalido.")
    adj = [[] for _ in range(n)]
    for u, v in arestas:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("Aresta contem vertice fora do intervalo.")
        adj[u].append(v)

    indice = 0
    indices = [-1] * n
    lowlink = [0] * n
    pilha: list[int] = []
    na_pilha = [False] * n
    componentes: list[list[int]] = []

    def visitar(v: int) -> None:
        nonlocal indice
        indices[v] = lowlink[v] = indice
        indice += 1
        pilha.append(v)
        na_pilha[v] = True
        for w in adj[v]:
            if indices[w] == -1:
                visitar(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif na_pilha[w]:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            componente = []
            while True:
                w = pilha.pop()
                na_pilha[w] = False
                componente.append(w)
                if w == v:
                    break
            componentes.append(componente)

    for v in range(n):
        if indices[v] == -1:
            visitar(v)
    return len(componentes), componentes


def prim_manual(adj: Adjacency, fonte: int = 0) -> tuple[int, float, list[tuple[int, int, float]]]:
    """Arvore geradora minima por Prim com heap: O(E log V)."""
    n = len(adj)
    if n == 0:
        return 0, 0.0, []
    if not 0 <= fonte < n:
        raise ValueError("Vertice inicial fora do intervalo.")
    visitados = [False] * n
    visitados[fonte] = True
    heap = [(peso, fonte, v) for v, peso in adj[fonte]]
    heapq.heapify(heap)
    escolhidas = []
    custo_total = 0.0
    while heap and len(escolhidas) < n - 1:
        peso, u, v = heapq.heappop(heap)
        if visitados[v]:
            continue
        visitados[v] = True
        escolhidas.append((u, v, peso))
        custo_total += peso
        for w, peso_uv in adj[v]:
            if not visitados[w]:
                heapq.heappush(heap, (peso_uv, v, w))
    if len(escolhidas) != n - 1:
        raise ValueError("O grafo de entrada nao e conexo; Prim nao formou uma arvore geradora.")
    return len(escolhidas), custo_total, escolhidas


def kruskal_manual(n: int, arestas: Iterable[WeightedEdge]) -> tuple[int, float, list[WeightedEdge]]:
    """Arvore geradora minima por Kruskal e Union-Find: O(E log E)."""
    if n < 0:
        raise ValueError("Numero de vertices invalido.")
    pai = list(range(n))
    rank = [0] * n

    def encontrar(x: int) -> int:
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    def unir(a: int, b: int) -> bool:
        ra, rb = encontrar(a), encontrar(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        pai[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    escolhidas = []
    custo_total = 0.0
    for u, v, peso in sorted(arestas, key=lambda e: (e[2], min(e[0], e[1]), max(e[0], e[1]))):
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("Aresta contem vertice fora do intervalo.")
        if unir(u, v):
            escolhidas.append((u, v, peso))
            custo_total += peso
            if len(escolhidas) == n - 1:
                break
    if n > 0 and len(escolhidas) != n - 1:
        raise ValueError("O grafo de entrada nao e conexo; Kruskal nao formou uma arvore geradora.")
    return len(escolhidas), custo_total, escolhidas
