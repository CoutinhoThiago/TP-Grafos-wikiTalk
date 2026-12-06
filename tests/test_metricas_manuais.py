import unittest

from metricas_manuais import coeficiente_local_manual, ccdf_graus_todos_vertices


class GrafoPequeno:
    def __init__(self, adjacencia):
        self.adjacencia = adjacencia

    def neighbors(self, vertice, mode="all"):
        return list(self.adjacencia[vertice])


class TestMetricasManuais(unittest.TestCase):
    def setUp(self):
        # Triangulo 0-1-2-0 e uma folha 3 ligada a 0.
        self.grafo = GrafoPequeno({
            0: [1, 2, 3],
            1: [0, 2],
            2: [0, 1],
            3: [0],
        })

    def test_clusterizacao_local_formula_manual(self):
        arestas, coeficiente = coeficiente_local_manual(self.grafo, 0)
        self.assertEqual(arestas, 1)
        self.assertAlmostEqual(coeficiente, 1.0 / 3.0)

    def test_clusterizacao_local_grau_menor_que_dois(self):
        self.assertEqual(coeficiente_local_manual(self.grafo, 3), (0, 0.0))

    def test_ccdf_inclui_grau_zero_no_denominador(self):
        k, ccdf, positivos, total, hist = ccdf_graus_todos_vertices([0, 0, 1, 1, 2])
        self.assertEqual(k.tolist(), [1, 2])
        self.assertEqual(positivos, 3)
        self.assertEqual(total, 5)
        self.assertAlmostEqual(ccdf[0], 3 / 5)
        self.assertAlmostEqual(ccdf[1], 1 / 5)
        self.assertEqual(hist.tolist(), [2, 2, 1])

    def test_ccdf_rejeita_grau_negativo(self):
        with self.assertRaises(ValueError):
            ccdf_graus_todos_vertices([1, -1])


if __name__ == "__main__":
    unittest.main()
