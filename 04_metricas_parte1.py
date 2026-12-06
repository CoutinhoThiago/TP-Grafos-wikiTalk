from pathlib import Path
import gzip
import csv
import random
import statistics
import sys
import time

import igraph as ig


ARQUIVO = Path('data/wiki-Talk.txt.gz')
PASTA_RESULTADOS = Path('resultados')
SEMENTE = 42
QUANTIDADE_FONTES_CAMINHOS = 20
TAMANHO_AMOSTRA_CLUSTER = 1000
GRAU_MAXIMO_AMOSTRA_CLUSTER = 2000
TAMANHO_VISUALIZACAO = 150


def carregar_grafo():
    if not ARQUIVO.exists():
        raise FileNotFoundError(
            f'Não encontrei {ARQUIVO}. Execute o script na pasta raiz do projeto.'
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
                raise ValueError(f'Linha inválida no arquivo de dados: {numero_linha}')
            origem, destino = int(partes[0]), int(partes[1])
            arestas.append((origem, destino))
    if vertices_declarados is None or len(arestas) != arestas_declaradas:
        raise ValueError('Contagem do arquivo difere do cabecalho SNAP.')
    return ig.Graph(n=vertices_declarados, edges=arestas, directed=True)


def salvar_csv(caminho, cabecalho, linhas):
    with open(caminho, 'w', newline='', encoding='utf-8-sig') as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)


def calcular_metricas_globais(grafo):
    print('\n[1/5] Calculando métricas globais e componentes...')
    n = grafo.vcount()
    m = grafo.ecount()

    grau_entrada = grafo.degree(mode='in')
    grau_saida = grafo.degree(mode='out')
    grau_total = grafo.degree(mode='all')
    densidade = grafo.density(loops=False)
    isolados = sum(1 for grau in grau_total if grau == 0)
    loops = sum(grafo.is_loop())
    arestas_paralelas = sum(grafo.is_multiple())

    componentes_fracas = grafo.connected_components(mode='weak')
    tamanhos_componentes = sorted(componentes_fracas.sizes(), reverse=True)
    componentes_fortes = grafo.connected_components(mode='strong')
    tamanhos_componentes_fortes = sorted(componentes_fortes.sizes(), reverse=True)

    salvar_csv(
        PASTA_RESULTADOS / 'tamanhos_componentes_fracas.csv',
        ['componente', 'quantidade_vertices'],
        [(i + 1, tamanho) for i, tamanho in enumerate(tamanhos_componentes)]
    )

    salvar_csv(
        PASTA_RESULTADOS / 'tamanhos_componentes_fortes.csv',
        ['componente', 'quantidade_vertices'],
        [(i + 1, tamanho) for i, tamanho in enumerate(tamanhos_componentes_fortes)]
    )

    frequencias = {}
    for grau in grau_total:
        frequencias[grau] = frequencias.get(grau, 0) + 1
    salvar_csv(
        PASTA_RESULTADOS / 'distribuicao_graus_total.csv',
        ['grau_total', 'quantidade_vertices'],
        sorted(frequencias.items())
    )

    linhas = [
        ('vertices', n, 'Número de vértices no grafo original direcionado.'),
        ('arestas_direcionadas', m, 'Número de arestas no grafo original direcionado.'),
        ('grau_entrada_minimo', min(grau_entrada), 'Grau de entrada.'),
        ('grau_entrada_maximo', max(grau_entrada), 'Grau de entrada.'),
        ('grau_entrada_medio', statistics.mean(grau_entrada), 'Grau de entrada.'),
        ('grau_saida_minimo', min(grau_saida), 'Grau de saída.'),
        ('grau_saida_maximo', max(grau_saida), 'Grau de saída.'),
        ('grau_saida_medio', statistics.mean(grau_saida), 'Grau de saída.'),
        ('grau_total_minimo', min(grau_total), 'Grau total = entrada + saída.'),
        ('grau_total_maximo', max(grau_total), 'Grau total = entrada + saída.'),
        ('grau_total_medio', statistics.mean(grau_total), 'Grau total = entrada + saída.'),
        ('densidade_direcionada', densidade, 'E / (V * (V - 1)); sem considerar laços.'),
        ('vertices_isolados', isolados, 'Vértices com grau total igual a zero.'),
        ('componentes_fracas', len(tamanhos_componentes), 'Componentes após ignorar a direção.'),
        ('maior_componente_fraca_vertices', tamanhos_componentes[0], 'Maior componente fraca.'),
        ('componentes_fortes', len(tamanhos_componentes_fortes), 'Componentes com conectividade em ambos os sentidos.'),
        ('maior_componente_forte_vertices', tamanhos_componentes_fortes[0], 'Maior componente fortemente conexa.'),
        ('lacos_no_grafo_original', loops, 'Arestas de um vértice para ele mesmo.'),
        ('arestas_paralelas_no_grafo_original', arestas_paralelas, 'Arestas repetidas com mesma origem e destino.'),
        ('diametro_exato_grafo_total', 'não definido em grafo desconexo', 'Será estimado na maior componente fraca.'),
        ('raio_exato_grafo_total', 'não definido em grafo desconexo', 'Será estimado na maior componente fraca.'),
    ]
    salvar_csv(PASTA_RESULTADOS / 'resumo_metricas_parte1.csv', ['metrica', 'valor', 'observacao'], linhas)

    print(f'Vértices: {n:,}')
    print(f'Arestas direcionadas: {m:,}')
    print(f'Densidade direcionada: {densidade:.12f}')
    print(f'Componentes fracas: {len(tamanhos_componentes):,}')
    print(f'Maior componente fraca: {tamanhos_componentes[0]:,} vértices')
    print(f'Componentes fortes: {len(tamanhos_componentes_fortes):,}')
    print(f'Maior componente forte: {tamanhos_componentes_fortes[0]:,} vértices')
    print(f'Laços: {loops:,} | Arestas paralelas: {arestas_paralelas:,}')

    return componentes_fracas


def calcular_caminhos_e_clusterizacao(grafo, componentes_fracas):
    print('\n[2/5] Preparando a maior componente fraca como grafo não direcionado...')
    maior_componente = componentes_fracas.giant()
    maior_nao_direcionado = maior_componente.as_undirected(mode='collapse')
    maior_nao_direcionado.simplify(multiple=True, loops=True)

    n = maior_nao_direcionado.vcount()
    print(f'Vértices na componente analisada: {n:,}')
    print('A direção foi ignorada somente para as métricas de caminhos e clusterização.')

    print('\n[3/5] Estimando caminhos por amostragem de fontes...')
    rng_caminhos = random.Random(SEMENTE)
    rng_cluster = random.Random(SEMENTE)
    quantidade_fontes = min(QUANTIDADE_FONTES_CAMINHOS, n)
    fontes = rng_caminhos.sample(range(n), quantidade_fontes)
    resultados_fontes = []
    medias_por_fonte = []
    excentricidades = []

    inicio = time.perf_counter()
    for indice, fonte in enumerate(fontes, start=1):
        distancias = maior_nao_direcionado.distances(source=[fonte], mode='all')[0]
        distancias_validas = [d for d in distancias if d != float('inf')]
        if len(distancias_validas) > 1:
            media = sum(distancias_validas) / (len(distancias_validas) - 1)
            excentricidade = max(distancias_validas)
            medias_por_fonte.append(media)
            excentricidades.append(excentricidade)
            resultados_fontes.append((fonte, media, excentricidade, len(distancias_validas)))
        print(f'  Fonte {indice}/{quantidade_fontes} processada.')

    tempo_caminhos = time.perf_counter() - inicio
    if not medias_por_fonte:
        raise RuntimeError('Não foi possível obter distâncias na maior componente.')

    media_caminhos = statistics.mean(medias_por_fonte)
    diametro_amostral = max(excentricidades)
    raio_amostral = min(excentricidades)

    salvar_csv(
        PASTA_RESULTADOS / 'medidas_caminhos_amostra.csv',
        ['indice_vertice_na_componente', 'distancia_media_aos_demais', 'excentricidade', 'vertices_alcancados'],
        resultados_fontes
    )

    print('\n[4/5] Estimando o coeficiente médio de clusterização...')
    tamanho_amostra = min(TAMANHO_AMOSTRA_CLUSTER, n)
    amostra = rng_cluster.sample(range(n), tamanho_amostra)
    graus_amostra = maior_nao_direcionado.degree(amostra)
    vertices_elegiveis = [v for v, grau in zip(amostra, graus_amostra)
                          if grau <= GRAU_MAXIMO_AMOSTRA_CLUSTER]
    vertices_excluidos = tamanho_amostra - len(vertices_elegiveis)

    if vertices_elegiveis:
        coeficientes = maior_nao_direcionado.transitivity_local_undirected(
            vertices=vertices_elegiveis,
            mode='zero'
        )
        clusterizacao_media_amostral = statistics.mean(coeficientes)
    else:
        clusterizacao_media_amostral = 'não calculada'

    observacoes = [
        ('distancia_media_amostral', media_caminhos,
         f'Média das distâncias médias de {len(medias_por_fonte)} fontes sorteadas na maior componente fraca.'),
        ('diametro_amostral_limite_inferior', diametro_amostral,
         'Maior excentricidade encontrada na amostra; é limite inferior para o diâmetro real da componente.'),
        ('raio_amostral_limite_superior', raio_amostral,
         'Menor excentricidade encontrada na amostra; é limite superior para o raio real da componente.'),
        ('quantidade_fontes_caminhos', len(medias_por_fonte), 'Fontes sorteadas com semente fixa 42.'),
        ('tempo_calculo_caminhos_segundos', tempo_caminhos, 'Tempo total das buscas de distâncias.'),
        ('clusterizacao_media_amostral', clusterizacao_media_amostral,
         f'Média local em amostra uniforme e reprodutível de {len(vertices_elegiveis)} vértices; semente {SEMENTE}; vértices com grau > {GRAU_MAXIMO_AMOSTRA_CLUSTER} seriam excluídos.'),
        ('tamanho_amostra_clusterizacao', tamanho_amostra, 'Amostra uniforme inicial na maior componente.'),
        ('vertices_excluidos_amostra_clusterizacao', vertices_excluidos, 'Excluídos pelo limite de grau documentado.'),
        ('triangulos_totais', 'não calculado',
         'O enunciado permite justificar quando não for viável; não confundir ausência de cálculo com zero triângulos.'),
    ]
    salvar_csv(PASTA_RESULTADOS / 'metricas_caminhos_clusterizacao.csv',
               ['metrica', 'valor', 'observacao'], observacoes)

    print(f'Distância média estimada: {media_caminhos:.6f}')
    print(f'Diâmetro amostral (limite inferior): {diametro_amostral}')
    print(f'Raio amostral (limite superior): {raio_amostral}')
    print(f'Clusterização média amostral: {clusterizacao_media_amostral}')
    print('A amostra de clustering usa semente independente 42 e coincide com a usada no script 06.')
    print(f'Triângulos totais: não calculados neste script (justificativa salva no CSV).')

    return maior_nao_direcionado


def gerar_visualizacao(grafo):
    print('\n[5/5] Gerando visualização reduzida do grafo...')
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print('Matplotlib não está instalado. Instale com: pip install matplotlib')
        return

    graus_totais = grafo.degree(mode='all')
    vertice_central = max(range(grafo.vcount()), key=graus_totais.__getitem__)
    vizinhos = grafo.neighbors(vertice_central, mode='all')
    rng = random.Random(SEMENTE)
    limite_vizinhos = TAMANHO_VISUALIZACAO - 1
    if len(vizinhos) > limite_vizinhos:
        vizinhos = rng.sample(vizinhos, limite_vizinhos)

    vertices = [vertice_central] + [v for v in vizinhos if v != vertice_central]
    subgrafo = grafo.induced_subgraph(vertices)
    layout = subgrafo.layout_fruchterman_reingold(niter=250)
    coordenadas = layout.coords

    figura, eixo = plt.subplots(figsize=(12, 9))
    for origem, destino in subgrafo.get_edgelist():
        x1, y1 = coordenadas[origem]
        x2, y2 = coordenadas[destino]
        eixo.annotate(
            '', xy=(x2, y2), xytext=(x1, y1),
            arrowprops={'arrowstyle': '->', 'alpha': 0.28, 'linewidth': 0.6}
        )

    graus_subgrafo = subgrafo.degree(mode='all')
    tamanhos = [18 + min(grau, 100) * 1.2 for grau in graus_subgrafo]
    eixo.scatter([p[0] for p in coordenadas], [p[1] for p in coordenadas], s=tamanhos)
    eixo.set_title(
        f'Subgrafo direcionado reduzido em torno do vértice {vertice_central}\n'
        f'{subgrafo.vcount()} vértices e {subgrafo.ecount()} arestas'
    )
    eixo.axis('off')
    figura.tight_layout()
    caminho = PASTA_RESULTADOS / f'visualizacao_subgrafo_{vertice_central}.png'
    figura.savefig(caminho, dpi=180, bbox_inches='tight')
    plt.close(figura)
    print(f'Imagem salva em: {caminho}')


def main():
    PASTA_RESULTADOS.mkdir(exist_ok=True)
    print('========== PARTE I: MÉTRICAS COMPLEMENTARES ==========')
    print('Carregando o grafo direcionado...')
    inicio = time.perf_counter()
    grafo = carregar_grafo()
    print(f'Grafo carregado: {grafo.vcount():,} vértices e {grafo.ecount():,} arestas.')

    componentes_fracas = calcular_metricas_globais(grafo)
    calcular_caminhos_e_clusterizacao(grafo, componentes_fracas)
    gerar_visualizacao(grafo)

    print('\n========== CONCLUÍDO ==========' )
    print(f'Tempo total: {time.perf_counter() - inicio:.2f} segundos')
    print(f'Resultados gravados em: {PASTA_RESULTADOS.resolve()}')
    print('Leia as observações dos CSVs antes de transcrever estimativas para o relatório.')


if __name__ == '__main__':
    try:
        main()
    except Exception as erro:
        print(f'ERRO: {erro}', file=sys.stderr)
        raise
