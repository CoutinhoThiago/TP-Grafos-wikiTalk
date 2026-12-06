import math
import unittest

from algoritmos_manuais import (
    bellman_ford_manual,
    dijkstra_manual,
    floyd_warshall_manual,
    kruskal_manual,
    prim_manual,
    tarjan_manual,
)


class TestAlgoritmosManuais(unittest.TestCase):
    def test_dijkstra_e_bellman_ford_mesmas_distancias(self):
        adj = [[(1, 1.0), (2, 4.0)], [(2, 2.0), (3, 6.0)], [(3, 1.0)], []]
        edges = [(0, 1, 1.0), (0, 2, 4.0), (1, 2, 2.0), (1, 3, 6.0), (2, 3, 1.0)]
        self.assertEqual(dijkstra_manual(adj, 0), [0.0, 1.0, 3.0, 4.0])
        self.assertEqual(bellman_ford_manual(4, edges, 0), [0.0, 1.0, 3.0, 4.0])

    def test_bellman_ford_aceita_aresta_negativa_sem_ciclo_negativo(self):
        edges = [(0, 1, 4.0), (0, 2, 5.0), (1, 2, -2.0)]
        self.assertEqual(bellman_ford_manual(3, edges, 0), [0.0, 4.0, 2.0])

    def test_bellman_ford_detecta_ciclo_negativo_alcancavel(self):
        edges = [(0, 1, 1.0), (1, 2, -2.0), (2, 1, -2.0)]
        with self.assertRaises(ValueError):
            bellman_ford_manual(3, edges, 0)

    def test_dijkstra_rejeita_peso_negativo(self):
        with self.assertRaises(ValueError):
            dijkstra_manual([[(1, -1.0)], []], 0)

    def test_floyd_warshall(self):
        dist = floyd_warshall_manual(4, [(0, 1, 1.0), (1, 2, 2.0), (0, 2, 7.0), (2, 3, 1.0)])
        self.assertEqual(dist[0], [0.0, 1.0, 3.0, 4.0])
        self.assertTrue(math.isinf(dist[3][0]))

    def test_tarjan(self):
        count, comps = tarjan_manual(5, [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 3)])
        self.assertEqual(count, 2)
        self.assertEqual(sorted(sorted(c) for c in comps), [[0, 1, 2], [3, 4]])

    def test_prim_e_kruskal(self):
        adj = [[(1, 1.0), (2, 4.0)], [(0, 1.0), (2, 2.0), (3, 5.0)],
               [(0, 4.0), (1, 2.0), (3, 1.0)], [(1, 5.0), (2, 1.0)]]
        edges = [(0, 1, 1.0), (0, 2, 4.0), (1, 2, 2.0), (1, 3, 5.0), (2, 3, 1.0)]
        prim = prim_manual(adj, 0)
        kruskal = kruskal_manual(4, edges)
        self.assertEqual(prim[0], 3)
        self.assertEqual(kruskal[0], 3)
        self.assertEqual(prim[1], 4.0)
        self.assertEqual(kruskal[1], 4.0)

    def test_mst_rejeita_grafo_desconexo(self):
        with self.assertRaises(ValueError):
            prim_manual([[(1, 1.0)], [(0, 1.0)], []], 0)
        with self.assertRaises(ValueError):
            kruskal_manual(3, [(0, 1, 1.0)])


if __name__ == '__main__':
    unittest.main()
