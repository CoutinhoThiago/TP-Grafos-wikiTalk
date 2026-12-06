import unittest
import numpy as np

from buscas_manuais import bfs_csr, bfs_distances_csr, dfs_csr


class TestBuscasCSR(unittest.TestCase):
    def setUp(self):
        # Grafo direcionado: 0->1, 0->2, 1->3, 2->3, 3->4.
        self.indptr = np.array([0, 2, 3, 4, 5, 5], dtype=np.int32)
        self.indices = np.array([1, 2, 3, 3, 4], dtype=np.int32)

    def test_bfs_visita_vertices_atingiveis(self):
        ordem = bfs_csr(self.indptr, self.indices, 5, 0)
        self.assertEqual(set(ordem.tolist()), {0, 1, 2, 3, 4})
        self.assertEqual(ordem[0], 0)
        self.assertLess(ordem.tolist().index(1), ordem.tolist().index(3))
        self.assertLess(ordem.tolist().index(2), ordem.tolist().index(3))

    def test_dfs_visita_vertices_atingiveis(self):
        ordem = dfs_csr(self.indptr, self.indices, 5, 0)
        self.assertEqual(set(ordem.tolist()), {0, 1, 2, 3, 4})
        self.assertEqual(ordem[0], 0)

    def test_bfs_calcula_distancias_minimas(self):
        dist = bfs_distances_csr(self.indptr, self.indices, 5, 0)
        self.assertEqual(dist.tolist(), [0, 1, 1, 2, 3])

    def test_bfs_distancias_marca_inalcancaveis(self):
        indptr = np.array([0, 1, 1, 1], dtype=np.int32)
        indices = np.array([1], dtype=np.int32)
        self.assertEqual(bfs_distances_csr(indptr, indices, 3, 0).tolist(), [0, 1, -1])

    def test_bfs_rejeita_fonte_invalida(self):
        with self.assertRaises(ValueError):
            bfs_csr(self.indptr, self.indices, 5, 5)

    def test_dfs_rejeita_fonte_invalida(self):
        with self.assertRaises(ValueError):
            dfs_csr(self.indptr, self.indices, 5, -1)

    def test_vertices_inalcancaveis_nao_aparecem(self):
        indptr = np.array([0, 1, 1, 1], dtype=np.int32)
        indices = np.array([1], dtype=np.int32)
        self.assertEqual(bfs_csr(indptr, indices, 3, 0).tolist(), [0, 1])
        self.assertEqual(set(dfs_csr(indptr, indices, 3, 0).tolist()), {0, 1})


if __name__ == '__main__':
    unittest.main()
