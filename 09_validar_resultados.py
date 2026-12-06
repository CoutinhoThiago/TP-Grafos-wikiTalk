from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
RES = BASE / "resultados"
DATA = BASE / "data" / "wiki-Talk.txt.gz"


def ler_csv(nome: str) -> list[dict[str, str]]:
    caminho = RES / nome
    if not caminho.exists():
        raise FileNotFoundError(f"Resultado obrigatorio ausente: {caminho}")
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def numero(valor: str) -> float:
    return float(valor)


def main() -> None:
    verificacoes: list[dict] = []

    def registrar(nome: str, ok: bool, detalhe) -> None:
        verificacoes.append({
            "verificacao": nome,
            "status": "OK" if ok else "FALHA",
            "detalhe": str(detalhe),
        })

    if not DATA.exists():
        raise FileNotFoundError(f"Dataset nao encontrado: {DATA}")
    with gzip.open(DATA, "rt", encoding="utf-8") as arquivo:
        cabecalho = next((linha for linha in arquivo if linha.startswith("# Nodes:")), None)
    if cabecalho is None:
        raise ValueError("Cabecalho '# Nodes:' ausente no arquivo SNAP.")
    partes = cabecalho.replace("#", "").split()
    n = int(partes[1])
    m = int(partes[3])
    registrar("Cabecalho SNAP e grafo G36", n == 2_394_385 and m == 5_021_410, f"N={n}; M={m}")
    sha = hashlib.sha256(DATA.read_bytes()).hexdigest()
    registrar("Arquivo de entrada presente e SHA-256 calculado", DATA.stat().st_size > 0, sha)

    metricas = {x["metrica"]: x["valor"] for x in ler_csv("resumo_metricas_parte1.csv")}
    registrar(
        "V e E em resumo estrutural",
        int(metricas["vertices"]) == n and int(metricas["arestas_direcionadas"]) == m,
        f"V={metricas['vertices']}; E={metricas['arestas_direcionadas']}",
    )

    distribuicao = ler_csv("distribuicao_graus.csv")
    for coluna in ("vertices_grau_entrada", "vertices_grau_saida", "vertices_grau_total"):
        soma = sum(int(x[coluna]) for x in distribuicao)
        registrar(f"Soma do histograma {coluna}", soma == n, soma)
    for coluna, esperado in (
        ("vertices_grau_entrada", m),
        ("vertices_grau_saida", m),
        ("vertices_grau_total", 2 * m),
    ):
        soma_ponderada = sum(int(x["grau"]) * int(x[coluna]) for x in distribuicao)
        registrar(f"Soma ponderada de graus {coluna}", soma_ponderada == esperado, soma_ponderada)

    for nome, esperado in (
        ("tamanhos_componentes_fracas.csv", 2555),
        ("tamanhos_componentes_fortes.csv", 2_281_879),
    ):
        linhas = ler_csv(nome)
        soma_vertices = sum(int(x["quantidade_vertices"]) for x in linhas)
        registrar(
            f"Componentes em {nome}",
            len(linhas) == esperado and soma_vertices == n,
            f"quantidade={len(linhas)}; soma_vertices={soma_vertices}",
        )

    amostra_cluster = ler_csv("clusterizacao_manual_amostra.csv")
    validos = [x for x in amostra_cluster if x.get("status") == "calculado_manualmente"]
    excluidos = [x for x in amostra_cluster if x.get("status") == "excluido_limite_grau"]
    formula_ok = True
    for linha in validos:
        k = int(linha["grau"])
        e = int(linha["arestas_entre_vizinhos"])
        c = float(linha["coeficiente_local"])
        esperado = 0.0 if k < 2 else (2.0 * e) / (k * (k - 1))
        if e < 0 or e > (k * (k - 1) // 2) or abs(c - esperado) > 1e-12:
            formula_ok = False
            break
    registrar(
        "Coeficientes locais conferem com formula manual",
        bool(validos) and formula_ok and len(validos) + len(excluidos) == len(amostra_cluster),
        f"calculados={len(validos)}; excluidos={len(excluidos)}; amostra={len(amostra_cluster)}",
    )

    caminhos = {x["metrica"]: x["valor"] for x in ler_csv("metricas_caminhos_clusterizacao.csv")}
    media_cluster = float(np.mean([float(x["coeficiente_local"]) for x in validos]))
    cluster_parte1 = float(caminhos["clusterizacao_media_amostral"])
    registrar(
        "Clustering sincronizado entre amostra e Parte I",
        abs(media_cluster - cluster_parte1) < 1e-12,
        f"amostra={media_cluster:.12f}; Parte I={cluster_parte1:.12f}",
    )
    small_world = {x["metrica"]: x["valor"] for x in ler_csv("small_world_comparacao.csv")}
    cluster_sw = float(small_world["C_real_estimado"])
    registrar(
        "Clustering sincronizado com small-world",
        abs(media_cluster - cluster_sw) < 1e-12,
        f"amostra={media_cluster:.12f}; small-world={cluster_sw:.12f}",
    )
    registrar(
        "Small-world usa metricas manuais",
        "BFS manual" in small_world["L_real_estimado"] or "BFS manual" in next(
            x["observacao"] for x in ler_csv("small_world_comparacao.csv") if x["metrica"] == "L_real_estimado"
        ),
        "L(G) deve indicar BFS manual; C(G) deve derivar da amostra de coeficientes manuais.",
    )

    lei = ler_csv("ajuste_lei_potencia_ccdf.csv")
    registrar(
        "Ajustes CCDF para entrada, saida e total",
        {x["tipo_grau"] for x in lei} == {"entrada", "saida", "total"},
        f"linhas={len(lei)}",
    )
    ccdf_denominador_ok = all(int(x["vertices_totais_denominador"]) == n for x in lei)
    registrar(
        "CCDF utiliza todos os vertices no denominador",
        ccdf_denominador_ok,
        "; ".join(f"{x['tipo_grau']}={x['vertices_totais_denominador']}" for x in lei),
    )

    robustez = ler_csv("robustez_resultados.csv")
    aleatorias = [x for x in robustez if x["cenario"] == "aleatorio_5_porcento"]
    ataques = [x for x in robustez if x["cenario"] == "ataque_direcionado_top_grau_5_porcento"]
    registrar("Robustez com 30 falhas aleatorias", len(aleatorias) == 30, len(aleatorias))
    criterio_ok = (
        len(ataques) == 1
        and "grau decrescente" in ataques[0].get("criterio_desempate_ataque", "")
    )
    registrar(
        "Um ataque direcionado top 5% por grau com criterio documentado",
        criterio_ok,
        ataques[0].get("criterio_desempate_ataque", "ausente") if ataques else "ausente",
    )
    distancia_ataque_ok = False
    if ataques:
        metodo = ataques[0].get("metodo_calculo_distancia", "")
        fontes = int(float(ataques[0].get("fontes_distancia_utilizadas", "0")))
        distancia_ataque_ok = (
            math.isfinite(float(ataques[0]["distancia_media_amostral"]))
            and fontes > 0
            and ("exata" in metodo or "estimativa" in metodo)
        )
    registrar(
        "Distancia do ataque acompanhada de metodo e amostra",
        distancia_ataque_ok,
        ataques[0].get("metodo_calculo_distancia", "ataque ausente") if ataques else "ataque ausente",
    )

    tempos = ler_csv("tempos_algoritmos_parte2.csv")
    algoritmos_esperados = {
        "BFS manual (CSR/Numba)",
        "DFS manual (CSR/Numba)",
        "Verificacao de Eulerianidade",
        "Tarjan (implementacao propria)",
        "Dijkstra (peso unitario)",
        "Bellman-Ford (peso unitario)",
        "Floyd-Warshall (implementacao propria)",
        "Prim (implementacao propria; peso unitario)",
        "Kruskal (implementacao propria; peso unitario)",
    }
    nomes_algoritmos = {x["algoritmo"] for x in tempos}
    registrar(
        "Nove algoritmos da Parte II medidos",
        nomes_algoritmos == algoritmos_esperados and len(tempos) == 9,
        f"encontrados={len(nomes_algoritmos)}; faltantes={sorted(algoritmos_esperados - nomes_algoritmos)}",
    )
    ic_ok = True
    for linha in tempos:
        media = float(linha["tempo_medio_s"])
        inferior = float(linha["ic95_inferior_s"])
        superior = float(linha["ic95_superior_s"])
        if not (math.isfinite(media) and math.isfinite(inferior) and math.isfinite(superior)
                and inferior <= media <= superior and superior >= inferior):
            ic_ok = False
            break
    registrar(
        "IC95 calculados e ordenados em torno da media",
        ic_ok,
        "Intervalos podem ter limite inferior negativo pela aproximacao normal; isso nao representa tempo negativo observado.",
    )
    repeticoes_ok = all(int(x["repeticoes"]) == 30 for x in tempos)
    registrar("30 repeticoes por algoritmo", repeticoes_ok, "; ".join(f"{x['algoritmo']}={x['repeticoes']}" for x in tempos))

    resultados_algoritmos = ler_csv("resultados_algoritmos_parte2.csv")
    registrar("Nove resumos de algoritmos", len(resultados_algoritmos) == 9, len(resultados_algoritmos))

    caminho_saida = RES / "validacao_integridade.csv"
    with caminho_saida.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=["verificacao", "status", "detalhe"])
        escritor.writeheader()
        escritor.writerows(verificacoes)

    falhas = [x for x in verificacoes if x["status"] != "OK"]
    manifesto = {
        "matricula": "219217086",
        "dataset": "G36 wiki-Talk",
        "vertices": n,
        "arestas_direcionadas": m,
        "sha256_dataset": sha,
        "verificacoes": len(verificacoes),
        "falhas": len(falhas),
        "status": "APROVADO" if not falhas else "PENDENTE_CORRECOES",
    }
    (RES / "manifesto_resultados.json").write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(manifesto, indent=2, ensure_ascii=False))
    for item in verificacoes:
        print(f"[{item['status']}] {item['verificacao']}: {item['detalhe']}")
    if falhas:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
