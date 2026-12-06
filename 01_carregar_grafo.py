
from pathlib import Path
import gzip
import igraph as ig

ARQUIVO = Path("data/wiki-Talk.txt.gz")


def carregar_grafo():
    print("Iniciando carregamento do grafo...")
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
    print(f"Quantidade de conexoes lidas: {len(arestas):,}")
    return ig.Graph(n=vertices_declarados, edges=arestas, directed=True)


def main():
    if not ARQUIVO.exists():
        print(f"Arquivo não encontrado: {ARQUIVO.resolve()}")
        return

    grafo = carregar_grafo()

    print("\n========== RESULTADO ==========")
    print(f"Vértices: {grafo.vcount():,}")
    print(f"Arestas: {grafo.ecount():,}")
    print(f"Direcionado: {grafo.is_directed()}")
    print("===============================")


if __name__ == "__main__":
    main()
