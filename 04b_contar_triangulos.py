from pathlib import Path
import csv
import gzip
import time

import igraph as ig

ARQUIVO = Path('data/wiki-Talk.txt.gz')
PASTA_RESULTADOS = Path('resultados')


def carregar_grafo_direcionado():
    if not ARQUIVO.exists():
        raise FileNotFoundError(
            f'Arquivo nao encontrado: {ARQUIVO}. Execute na raiz do projeto.'
        )
    arestas = []
    vertices_declarados = None
    arestas_declaradas = None
    with gzip.open(ARQUIVO, 'rt', encoding='utf-8') as arquivo:
        for numero_linha, linha in enumerate(arquivo, start=1):
            if linha.startswith('# Nodes:'):
                partes = linha.replace('#', '').split()
                vertices_declarados = int(partes[1])
                arestas_declaradas = int(partes[3])
                continue
            if not linha.strip() or linha.startswith('#'):
                continue
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(f'Linha invalida {numero_linha}: {linha!r}')
            origem, destino = map(int, partes)
            arestas.append((origem, destino))
    if vertices_declarados is None or len(arestas) != arestas_declaradas:
        raise ValueError('Contagem do arquivo difere do cabecalho SNAP.')
    return ig.Graph(n=vertices_declarados, edges=arestas, directed=True)


def main():
    PASTA_RESULTADOS.mkdir(exist_ok=True)
    inicio = time.perf_counter()

    print('Carregando o grafo direcionado...', flush=True)
    direcionado = carregar_grafo_direcionado()
    print(
        f'Original: {direcionado.vcount():,} vertices e '
        f'{direcionado.ecount():,} arestas direcionadas.',
        flush=True
    )

    print('Extraindo a maior componente fracamente conexa...', flush=True)
    maior_fraca = direcionado.connected_components(mode='weak').giant()
    print(
        f'Maior componente fraca: {maior_fraca.vcount():,} vertices.',
        flush=True
    )

    print('Criando projecao nao direcionada simples da maior componente...', flush=True)
    nao_direcionado = maior_fraca.as_undirected(mode='collapse')
    nao_direcionado.simplify(multiple=True, loops=True)
    print(
        f'Projecao: {nao_direcionado.vcount():,} vertices e '
        f'{nao_direcionado.ecount():,} arestas nao direcionadas.',
        flush=True
    )

    print('Contando triplas conectadas e calculando transitivity...', flush=True)
    graus = nao_direcionado.degree(mode='all')
    quantidade_triplas = sum(grau * (grau - 1) // 2 for grau in graus)
    transitivity = nao_direcionado.transitivity_undirected(mode='zero')

    if quantidade_triplas == 0:
        triangulos = 0
    else:
        triangulos_estimados = transitivity * quantidade_triplas / 3.0
        triangulos = round(triangulos_estimados)

    linhas = [
        ['vertices_projecao_nao_direcionada', nao_direcionado.vcount(),
         'Maior componente fracamente conexa do grafo original.'],
        ['arestas_projecao_nao_direcionada', nao_direcionado.ecount(),
         'Projecao da maior componente fraca; reciprocas colapsadas e laços/paralelas removidos.'],
        ['triplas_conectadas', quantidade_triplas,
         'Soma de grau(v)*(grau(v)-1)/2 na projecao simples.'],
        ['coeficiente_transitividade_global', transitivity,
         'Calculado pelo igraph na projecao nao direcionada simples.'],
        ['triangulos_estimados_por_transitividade', triangulos,
         'Estimativa reconstruida por C=3*T/triplas conectadas; nao e contagem exata independente.'],
        ['tempo_segundos', time.perf_counter() - inicio,
         'Inclui leitura, projecao e calculo.'],
    ]

    caminho = PASTA_RESULTADOS / 'triangulos_parte1.csv'
    with open(caminho, 'w', newline='', encoding='utf-8-sig') as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(['metrica', 'valor', 'observacao'])
        escritor.writerows(linhas)

    print('\n========== RESULTADO ==========', flush=True)
    print(f'Triplas conectadas: {quantidade_triplas:,}', flush=True)
    print(f'Transitividade global: {transitivity:.12f}', flush=True)
    print(f'Triangulos estimados pela transitividade: {triangulos:,}', flush=True)
    print(f'Arquivo salvo: {caminho}', flush=True)
    print(
        'IMPORTANTE: valor reconstruido por coeficiente em ponto flutuante; trate como estimativa, nao contagem exata. '
        'Base: maior componente fracamente conexa, projetada como grafo nao direcionado simples.',
        flush=True
    )


if __name__ == '__main__':
    main()
