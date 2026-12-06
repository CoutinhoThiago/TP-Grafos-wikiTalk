
from pathlib import Path
import gzip
import csv
import igraph as ig
from collections import Counter

ARQUIVO = Path("data/wiki-Talk.txt.gz")
PASTA_RESULTADOS = Path("resultados")


def carregar_grafo():
    print("Carregando grafo...")
    if not ARQUIVO.exists():
        raise FileNotFoundError(f"Arquivo nao encontrado: {ARQUIVO.resolve()}")
    arestas = []
    vertices_declarados = None
    arestas_declaradas = None
    with gzip.open(ARQUIVO, "rt", encoding="utf-8") as arquivo:
        for numero, linha in enumerate(arquivo, start=1):
            if linha.startswith("# Nodes:"):
                partes = linha.replace("#", "").split()
                vertices_declarados = int(partes[1])
                arestas_declaradas = int(partes[3])
                continue
            if not linha.strip() or linha.startswith("#"):
                continue
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(f"Linha {numero} invalida: {linha!r}")
            arestas.append((int(partes[0]), int(partes[1])))
    if vertices_declarados is None or len(arestas) != arestas_declaradas:
        raise ValueError("Contagem do arquivo difere do cabecalho SNAP.")
    return ig.Graph(n=vertices_declarados, edges=arestas, directed=True)


def salvar_distribuicao(graus_entrada, graus_saida, graus_total):
    arquivo_saida = PASTA_RESULTADOS / "distribuicao_graus.csv"

    contagem_entrada = Counter(graus_entrada)
    contagem_saida = Counter(graus_saida)
    contagem_total = Counter(graus_total)

    todos_os_graus = sorted(
        set(contagem_entrada) |
        set(contagem_saida) |
        set(contagem_total)
    )

    with open(arquivo_saida, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)

        escritor.writerow([
            "grau",
            "vertices_grau_entrada",
            "vertices_grau_saida",
            "vertices_grau_total"
        ])

        for grau in todos_os_graus:
            escritor.writerow([
                grau,
                contagem_entrada[grau],
                contagem_saida[grau],
                contagem_total[grau]
            ])

    print(f"Distribuicao salva em: {arquivo_saida}")


def analisar_grafo(grafo):
    numero_vertices = grafo.vcount()
    numero_arestas = grafo.ecount()

    print("\n========== ANALISE ESTRUTURAL ==========")

    # Graus de entrada saida e total
    graus_entrada = grafo.degree(mode="in")
    graus_saida = grafo.degree(mode="out")
    graus_total = grafo.degree(mode="all")

    print("\n--- Graus ---")

    print(
        f"Grau de entrada: minimo={min(graus_entrada)}, "
        f"maximo={max(graus_entrada)}, "
        f"medio={sum(graus_entrada) / numero_vertices:.4f}"
    )

    print(
        f"Grau de saida: minimo={min(graus_saida)}, "
        f"maximo={max(graus_saida)}, "
        f"medio={sum(graus_saida) / numero_vertices:.4f}"
    )

    print(
        f"Grau total: minimo={min(graus_total)}, "
        f"maximo={max(graus_total)}, "
        f"medio={sum(graus_total) / numero_vertices:.4f}"
    )

    # Densidade do grafo direcionado
    densidade = numero_arestas / (
        numero_vertices * (numero_vertices - 1)
    )

    print("\n--- Densidade ---")
    print(f"Densidade: {densidade:.12f}")

    # Vertices isolados
    isolados = sum(
        1 for entrada, saida in zip(graus_entrada, graus_saida)
        if entrada == 0 and saida == 0
    )

    print("\n--- Vertices isolados ---")
    print(f"Quantidade: {isolados:,}")
    print(f"Percentual: {isolados / numero_vertices * 100:.4f}%")

    # Componentes conexas fracas
    print("\nCalculando componentes conexas fracas...")
    componentes_fracas = grafo.connected_components(mode="weak")

    tamanhos_fracas = sorted(
        componentes_fracas.sizes(),
        reverse=True
    )

    print(f"Quantidade de componentes fracas: {len(tamanhos_fracas):,}")
    print(f"Maior componente fraca: {tamanhos_fracas[0]:,} vertices")

    # Componentes conexas fortes
    print("\nCalculando componentes fortemente conexas...")
    componentes_fortes = grafo.connected_components(mode="strong")

    tamanhos_fortes = sorted(
        componentes_fortes.sizes(),
        reverse=True
    )

    print(f"Quantidade de componentes fortes: {len(tamanhos_fortes):,}")
    print(f"Maior componente forte: {tamanhos_fortes[0]:,} vertices")

    # Distribuicao
    print("\nSalvando distribuicao dos graus...")
    salvar_distribuicao(
        graus_entrada,
        graus_saida,
        graus_total
    )

    print("\n========== FIM DA ANALISE ==========")


def main():
    PASTA_RESULTADOS.mkdir(exist_ok=True)

    if not ARQUIVO.exists():
        print(f"Arquivo nao encontrado: {ARQUIVO.resolve()}")
        return

    grafo = carregar_grafo()

    print(f"Vertices carregados: {grafo.vcount():,}")
    print(f"Arestas carregadas: {grafo.ecount():,}")

    analisar_grafo(grafo)


if __name__ == "__main__":
    main()
