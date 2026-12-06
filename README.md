# Análise Estrutural, Algorítmica e de Robustez da Rede wiki-Talk (SNAP)

**Aluno:** Thiago Coutinho Sousa Silva  
**Matrícula:** 219217086  
**Instituição:** Universidade Federal da Bahia (UFBA)  
**Grafo atribuído:** G36 — wiki-Talk  
**Tipo de rede:** direcionada  

## 1. Objetivo

Este projeto analisa a rede direcionada **wiki-Talk**, disponibilizada pelo Stanford Network Analysis Project (SNAP). O objetivo é caracterizar a estrutura da rede, calcular métricas de grafos, implementar e medir algoritmos estudados na disciplina e investigar propriedades de small-world, distribuição de graus e robustez a falhas e ataques direcionados.

As análises preservam a direção das arestas quando ela é relevante. Para métricas de caminhos, clusterização, estimativa auxiliar de triângulos e robustez, utiliza-se a maior componente fracamente conexa projetada em um grafo simples não direcionado.

## 2. Links

- **Repositório GitHub:** [TP-Grafos-wikiTalk](https://github.com/CoutinhoThiago/TP-Grafos-wikiTalk)
- **Projeto e artigo no Overleaf:** [Abrir projeto compartilhado](https://www.overleaf.com/project/6b02f1cae12d6bb92552f5ba/share#006f69c3fd3dad3c84416afb7e8d6cae247919afb1706f79)
- **Página oficial do dataset:** [SNAP — Wikipedia Talk Network (wiki-Talk)](https://snap.stanford.edu/data/wiki-Talk.html)

> O professor precisa conseguir abrir o repositório. Antes da entrega, confirme que o GitHub está público ou que o professor recebeu permissão de leitura.

## 3. Dataset e seleção do grafo

O arquivo utilizado é `data/wiki-Talk.txt.gz`, distribuído pelo SNAP. Cada vértice representa um usuário da Wikipedia e uma aresta direcionada `u -> v` representa uma interação em uma página de discussão, conforme a descrição do dataset.

| Propriedade | Valor |
|---|---:|
| Identificador atribuído | G36 |
| Vértices | 2.394.385 |
| Arestas direcionadas | 5.021.410 |
| Maior componente fracamente conexa | 2.388.953 vértices |
| Maior componente fortemente conexa | 111.881 vértices |

### Cálculo da matrícula

A regra utilizada no trabalho é `f(M) = ((soma dos dígitos da matrícula) × (dois últimos dígitos + 1)) mod 129`, em que `m₂` corresponde aos dois últimos dígitos.

Para a matrícula `219217086`, a soma dos dígitos é 36 e os dois últimos dígitos são 86:

```text
f(M) = (36 × (86 + 1)) mod 129
     = 3132 mod 129
     = 36
```

Portanto, o grafo atribuído é **G36 — wiki-Talk**.

## 4. Estrutura do repositório

```text
.
├── data/
│   └── wiki-Talk.txt.gz
├── resultados/
│   ├── arquivos CSV com métricas e resultados experimentais
│   ├── tamanhos completos das componentes fracas e fortes
│   ├── manifesto_resultados.json
│   └── figuras PNG produzidas pelas análises
├── tests/
│   ├── test_algoritmos_manuais.py
│   ├── test_buscas_manuais.py
│   └── test_metricas_manuais.py
├── 00_inspecionar_arquivo.py
├── 01_carregar_grafo.py
├── 02_analise_estrutural.py
├── 03_identificar_vertices.py
├── 04_metricas_parte1.py
├── 04b_contar_triangulos.py
├── 05_algoritmos_parte2.py
├── 06_small_world_powerlaw.py
├── 07_robustez.py
├── 08_consolidar_resultados.py
├── 09_validar_resultados.py
├── algoritmos_manuais.py
├── buscas_manuais.py
├── metricas_manuais.py
├── referencias.bib
├── relatorio_webmedia.tex
├── requirements.txt
├── README.md
└── .gitignore
```

O PDF enviado ao Moodle deve ser exportado do Overleaf depois da última atualização do arquivo `.tex`. O pacote de fontes não deve conter uma cópia antiga do PDF que possa divergir dos resultados atuais.

## 5. Ambiente e dependências

O ambiente virtual que acompanhou a execução original registra as seguintes versões:

| Componente | Versão registrada |
|---|---:|
| Python | 3.15.2 |
| igraph | 1.0.0 |
| NumPy | 2.5.5 |
| SciPy | 1.18.1 |
| Matplotlib | 3.11.2 |
| Numba | 0.68.1 |

As dependências estão declaradas em `requirements.txt`. Para reproduzir os resultados com maior proximidade, utilize as mesmas versões de Python e bibliotecas. O arquivo `requirements.txt` fixa as versões das bibliotecas principais, mas não substitui o registro da versão do interpretador Python.

**Não versione nem envie a pasta `.venv`.** Ela contém executáveis e bibliotecas específicas da máquina em que foi criada. O ambiente deve ser recriado pelo usuário que for reproduzir o projeto.

### Instalação no Windows (PowerShell)

Execute os comandos na pasta raiz do projeto:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Se o comando `py -3.15` não estiver disponível, verifique as versões instaladas com `py --list` e crie o ambiente com a versão compatível disponível. Para reprodução fiel dos benchmarks, prefira Python 3.15.2.

Caso a ativação seja bloqueada pela política do PowerShell, é possível ativar pelo Prompt de Comando (CMD):

```bat
.venv\Scripts\activate.bat
```

### Instalação no Linux/macOS

```bash
python3.15 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confira o ambiente antes de executar:

```bash
python --version
python -m pip show igraph numpy scipy matplotlib numba
```

## 6. Como executar o projeto

Execute os comandos a partir da **pasta raiz** do repositório. Os scripts são independentes e cada etapa carrega o dataset quando necessário; a execução de um script não mantém o grafo carregado para o próximo.

```powershell
python 00_inspecionar_arquivo.py
python 01_carregar_grafo.py
python 02_analise_estrutural.py
python 03_identificar_vertices.py
python 04_metricas_parte1.py
python 04b_contar_triangulos.py
python 05_algoritmos_parte2.py
python 06_small_world_powerlaw.py
python 07_robustez.py
python 08_consolidar_resultados.py
python 09_validar_resultados.py
```

As etapas 02 a 07 podem demandar tempo e memória consideráveis, pois carregam e processam uma rede com mais de 2,3 milhões de vértices. Não interrompa um script antes de ele concluir a gravação dos arquivos. O script 05 também compila rotinas com Numba na primeira execução; a execução de aquecimento não é incluída nas 30 medições de cada algoritmo.

### Descrição dos scripts

| Script | Finalidade principal |
|---|---|
| `00_inspecionar_arquivo.py` | Confere a presença do arquivo GZIP, seu tamanho e as primeiras linhas do dataset. Não altera o arquivo. |
| `01_carregar_grafo.py` | Lê o dataset, verifica as contagens do cabeçalho SNAP e mostra V, E e a orientação do grafo. |
| `02_analise_estrutural.py` | Calcula graus, densidade, vértices isolados e componentes fracas/fortes; grava a distribuição de graus. |
| `03_identificar_vertices.py` | Conta vértices com grau de entrada/saída zero, componentes fortes unitárias e os 20 maiores graus de entrada, saída e total. |
| `04_metricas_parte1.py` | Calcula métricas estruturais, componentes, amostra de distâncias, clusterização manual e visualização reduzida do vértice 3215. |
| `04b_contar_triangulos.py` | Calcula triplas conectadas e transitividade global para produzir uma **estimativa auxiliar** de triângulos; não é uma contagem exata independente. |
| `05_algoritmos_parte2.py` | Executa e mede BFS, DFS, Tarjan, Dijkstra, Bellman–Ford, Floyd–Warshall, Prim, Kruskal e verificação de eulerianidade. |
| `06_small_world_powerlaw.py` | Calcula a comparação com Erdős–Rényi, a CCDF dos graus e ajustes descritivos da cauda em escala log-log. |
| `07_robustez.py` | Executa 30 falhas aleatórias de 5% e um ataque direcionado aos vértices de maior grau, calculando métricas residuais. |
| `08_consolidar_resultados.py` | Sincroniza tabelas derivadas, consolida métricas e regenera figuras de CCDF, small-world e robustez. |
| `09_validar_resultados.py` | Verifica consistência do dataset e dos resultados, gerando CSV de validação e manifesto JSON. |

## 7. Metodologia e decisões experimentais

- **Grafo original:** direcionado; a orientação é preservada para graus, componentes fortes, buscas e algoritmos direcionados.
- **Projeção não direcionada:** para caminhos, clusterização, triângulos e robustez, utiliza-se a maior componente fracamente conexa; arestas recíprocas são colapsadas e laços/arestas paralelas são removidos.
- **Caminhos:** distância média estimada por BFS manual a partir de 20 fontes, com semente 42. O diâmetro reportado é um limite inferior amostral; o raio é um limite superior amostral.
- **Clusterização:** coeficiente local calculado manualmente em amostra uniforme de 1.000 vértices, com semente 42.
- **Triângulos:** a quantidade indicada é reconstruída a partir da transitividade global e das triplas conectadas; não é uma contagem exata independente.
- **BFS/DFS:** implementações próprias em CSR compiladas por Numba, executadas no grafo original completo a partir do vértice 3215.
- **Tarjan, Dijkstra e Bellman–Ford:** executados em uma amostra direcionada de 600 vértices e 781 arestas.
- **Floyd–Warshall:** executado em uma amostra direcionada de 80 vértices e 153 arestas, devido ao custo cúbico.
- **Prim e Kruskal:** executados em projeção não direcionada com 2.500 vértices e 3.177 arestas.
- **Pesos:** o dataset não fornece pesos; os algoritmos de caminho mínimo e árvore geradora utilizam peso unitário, interpretado como custo de um passo.
- **Benchmarks:** uma execução de aquecimento descartada e 30 medições por algoritmo; são apresentados média, desvio-padrão e IC de 95%, calculado com a aproximação normal `Z=1,96`.
- **Robustez:** 30 repetições de remoção aleatória de 5% dos vértices e uma execução determinística de ataque direcionado por grau total. Empates no ataque são resolvidos pelo índice local crescente.

Os tempos de algoritmos que usam instâncias de tamanhos diferentes não devem ser comparados como se tivessem sido executados sobre o mesmo grafo.

## 8. Arquivos de resultados

A pasta `resultados/` inclui, entre outros:

- `resumo_metricas_parte1.csv`: resumo das métricas estruturais.
- `distribuicao_graus.csv` e `distribuicao_graus_total.csv`: distribuições de graus.
- `tamanhos_componentes_fracas.csv` e `tamanhos_componentes_fortes.csv`: tamanhos das componentes.
- `top_20_grau_entrada.csv`, `top_20_grau_saida.csv` e `top_20_grau_total.csv`: vértices de maior grau.
- `tempos_algoritmos_parte2.csv` e `resultados_algoritmos_parte2.csv`: tempos e resultados dos algoritmos.
- `small_world_comparacao.csv` e `ajuste_lei_potencia_ccdf.csv`: resultados de small-world e ajustes da CCDF.
- `robustez_baseline.csv`, `robustez_resultados.csv` e `robustez_resumo.csv`: resultados dos experimentos de robustez.
- `validacao_integridade.csv` e `manifesto_resultados.json`: verificações de integridade.
- `visualizacao_subgrafo_3215.png`, `ccdf_graus_loglog.png`, `small_world_comparacao.png` e `boxplot_robustez.png`: figuras do relatório.

## 9. Testes e validação

Para executar os testes unitários das implementações próprias:

```bash
python -m unittest discover -s tests -v
```

Para executar a validação dos resultados já gerados:

```bash
python 09_validar_resultados.py
```

O validador confere, entre outros itens, os números de vértices/arestas, o SHA-256 do dataset, somas de histogramas de graus, tamanhos de componentes, coeficientes de clusterização, CCDF, quantidade de repetições de robustez e presença dos nove algoritmos.

O manifesto registra o total de verificações, falhas e o estado final. A validação dos CSVs **não substitui** a conferência de que as tabelas do artigo foram atualizadas com os mesmos CSVs.

## 10. Limitações conhecidas

1. A distância média, o diâmetro e o raio são estimados por amostragem de fontes; não são medidas exatas de todos os vértices.
2. A clusterização média é calculada em amostra de 1.000 vértices.
3. A quantidade de triângulos é estimada pela transitividade global, sem algoritmo independente de contagem exata.
4. O ajuste log-log da CCDF é descritivo. R² elevado não comprova lei de potência; não foram aplicados ajuste por máxima verossimilhança e teste formal de aderência, como KS.
5. Algoritmos diferentes foram medidos em instâncias de tamanhos diferentes por restrições computacionais; os tempos não são uma comparação direta de desempenho em uma mesma instância.
6. Os pesos unitários permitem testar algoritmos, mas não representam custos reais das interações.
7. O experimento de falhas aleatórias tem 30 repetições; o ataque direcionado determinístico foi executado uma vez.
8. O modelo do processador e a memória RAM usados na execução original não foram registrados. Assim, não são declarados como parte dos metadados experimentais.

## 11. Relatório científico

O artigo está escrito em `relatorio_webmedia.tex`, com referências em `referencias.bib` e figuras na pasta `resultados/`. Para obter o PDF final, abra o projeto no Overleaf, recompile após quaisquer alterações nas fontes e confira se as tabelas correspondem aos CSVs incluídos nesta versão.

O PDF de entrega deve ser exportado do Overleaf com o nome `219217086.pdf` e submetido no Moodle, conforme as instruções da disciplina.

## 12. Referências

- SNAP. *Wikipedia Talk Network (wiki-Talk).* https://snap.stanford.edu/data/wiki-Talk.html
- Newman, M. E. J. *Networks: An Introduction.* Oxford University Press, 2010.
- Cormen, T. H. et al. *Introduction to Algorithms.* 4. ed. MIT Press, 2022.
- Erdős, P.; Rényi, A. *On Random Graphs. I.* 1959.
- Watts, D. J.; Strogatz, S. H. *Collective Dynamics of Small-World Networks.* Nature, 1998.
- Barabási, A.-L.; Albert, R. *Emergence of Scaling in Random Networks.* Science, 1999.
