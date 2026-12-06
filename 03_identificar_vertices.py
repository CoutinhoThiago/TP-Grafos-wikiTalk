
from pathlib import Path
import gzip
import csv
import heapq
import igraph as ig

ARQUIVO = Path("data/wiki-Talk.txt.gz")
PASTA = Path("resultados")


def carregar_grafo():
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


def salvar_top_vertices(grafo):
    graus_entrada = grafo.degree(mode="in")
    graus_saida = grafo.degree(mode="out")
    graus_total = grafo.degree(mode="all")

    tipos = {
        "entrada": graus_entrada,
        "saida": graus_saida,
        "total": graus_total
    }

    for tipo, graus in tipos.items():
        indices = heapq.nlargest(
            20, range(len(graus)), key=lambda i: (graus[i], -i)
        )

        caminho = PASTA / f"top_20_grau_{tipo}.csv"

        with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
            escritor = csv.writer(arquivo)
            escritor.writerow(["usuario_id", "grau"])

            for indice in indices:
                escritor.writerow([indice, graus[indice]])

        print(f"\nTop 20 por grau de {tipo}:")
        for indice in indices[:10]:
            print(f"Usuario {indice}: {graus[indice]} conexoes")


def analisar_vertices(grafo):
    entrada = grafo.degree(mode="in")
    saida = grafo.degree(mode="out")

    print("\n========== ANALISE DOS VERTICES ==========")

    print(f"Vertices com grau de entrada zero: {entrada.count(0):,}")
    print(f"Vertices com grau de saida zero: {saida.count(0):,}")

    print("\nCalculando componentes fortemente conexas...")
    componentes = grafo.connected_components(mode="strong")
    tamanhos = componentes.sizes()

    quantidade_unitarias = sum(
        1 for tamanho in tamanhos if tamanho == 1
    )

    print(
        "Componentes fortemente conexas com apenas um vertice: "
        f"{quantidade_unitarias:,}"
    )

    salvar_top_vertices(grafo)

    print("\nAnalise concluida.")


def main():
    PASTA.mkdir(exist_ok=True)

    print("Carregando grafo...")
    grafo = carregar_grafo()

    analisar_vertices(grafo)


if __name__ == "__main__":
    main()
