from __future__ import annotations

import csv
import math
import statistics
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent
RES = BASE / "resultados"


def ler_csv(nome: str) -> list[dict[str, str]]:
    with (RES / nome).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def gravar_csv(nome: str, linhas: list[dict], campos: list[str] | None = None) -> None:
    if not linhas:
        raise ValueError(f"Sem linhas para gravar: {nome}")
    campos = campos or list(linhas[0].keys())
    with (RES / nome).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas)


def atualizar_clustering_e_small_world() -> float:
    amostra = ler_csv("clusterizacao_manual_amostra.csv")
    valores = [
        float(x["coeficiente_local"])
        for x in amostra
        if x.get("status") == "calculado_manualmente"
        and x.get("coeficiente_local") not in (None, "", "nan")
    ]
    if not valores:
        raise ValueError(
            "A amostra ainda nao contem coeficientes calculados manualmente. "
            "Execute 06_small_world_powerlaw.py novamente."
        )
    c_real = statistics.mean(valores)

    metricas = ler_csv("metricas_caminhos_clusterizacao.csv")
    for row in metricas:
        if row["metrica"] == "clusterizacao_media_amostral":
            row["valor"] = repr(c_real)
            row["observacao"] = (
                f"Media local na mesma amostra uniforme fixa de {len(valores)} vertices, "
                "semente 42; sincronizada com clusterizacao_manual_amostra.csv e Parte III."
            )
        elif row["metrica"] == "tamanho_amostra_clusterizacao":
            row["valor"] = str(len(amostra))
        elif row["metrica"] == "vertices_excluidos_amostra_clusterizacao":
            row["valor"] = str(sum(x.get("status") == "excluido_limite_grau" for x in amostra))
        elif row["metrica"] == "triangulos_totais":
            row["valor"] = "nao calculado exatamente"
            row["observacao"] = (
                "Nao foi realizada contagem independente exata; a estimativa auxiliar "
                "por transitividade esta documentada em triangulos_parte1.csv."
            )
    gravar_csv("metricas_caminhos_clusterizacao.csv", metricas)

    sw = ler_csv("small_world_comparacao.csv")
    valores_sw = {x["metrica"]: x for x in sw}
    l_real = float(valores_sw["L_real_estimado"]["valor"])
    l_er = float(valores_sw["L_ER_aproximado"]["valor"])
    p_er = float(valores_sw["C_ER_aproximado"]["valor"])
    valores_sw["C_real_estimado"]["valor"] = repr(c_real)
    valores_sw["C_real_estimado"]["observacao"] = (
        f"Media local calculada manualmente em {len(valores)} vertices, semente 42; "
        "mesma amostra da Parte I."
    )
    valores_sw["L_real_estimado"]["observacao"] = (
        "Media das distancias medias de 20 fontes por BFS manual em CSR; "
        "estimativa amostral, nao valor exato global."
    )
    razao_l = l_real / l_er
    razao_c = c_real / p_er
    valores_sw["L_real_sobre_L_ER"]["valor"] = repr(razao_l)
    valores_sw["L_real_sobre_L_ER"]["observacao"] = (
        "Razao observada/ER; menor que 1 indica caminhos observados mais curtos que a aproximacao ER."
    )
    valores_sw["C_real_sobre_C_ER"]["valor"] = repr(razao_c)
    valores_sw["C_real_sobre_C_ER"]["observacao"] = (
        "Razao entre clustering observado e esperado no ER aproximado."
    )
    valores_sw["indice_sigma_heuristico"]["valor"] = repr(razao_c / razao_l)
    valores_sw["indice_sigma_heuristico"]["observacao"] = (
        "Indicador auxiliar (C/C_ER)/(L/L_ER); interpretado com cautela devido a amostragens e aproximacoes."
    )
    gravar_csv("small_world_comparacao.csv", sw)
    return c_real


def rotular_estimativa_triangulos() -> None:
    linhas = ler_csv("triangulos_parte1.csv")
    for row in linhas:
        if row["metrica"] == "triangulos":
            row["metrica"] = "triangulos_estimados_reconstruidos"
            row["observacao"] = (
                "Estimativa numerica reconstruida de C_global=3*T/triplas conectadas; "
                "nao e contagem independente exata de triangulos."
            )
    gravar_csv("triangulos_parte1.csv", linhas)


def regenerar_ccdf() -> list[dict]:
    dados = ler_csv("distribuicao_graus.csv")
    graus = np.asarray([int(x["grau"]) for x in dados], dtype=np.int64)
    total = {
        "entrada": np.asarray([int(x["vertices_grau_entrada"]) for x in dados], dtype=np.int64),
        "saida": np.asarray([int(x["vertices_grau_saida"]) for x in dados], dtype=np.int64),
        "total": np.asarray([int(x["vertices_grau_total"]) for x in dados], dtype=np.int64),
    }
    n_vertices = int(total["total"].sum())
    fig, ax = plt.subplots(figsize=(9.2, 6.4))
    ajustes: list[dict] = []
    for nome, counts in total.items():
        positivos = (counts > 0) & (graus > 0)
        k = graus[positivos]
        c = counts[positivos]
        ccdf = np.cumsum(c[::-1], dtype=np.int64)[::-1] / n_vertices
        ax.loglog(k, ccdf, marker=".", linestyle="none", markersize=3, alpha=0.7, label=f"Grau {nome}")

        cum = np.cumsum(c)
        alvo = math.ceil(0.90 * int(c.sum()))
        xmin = int(k[np.searchsorted(cum, alvo)])
        mascara = k >= xmin
        x = np.log(k[mascara].astype(float))
        y = np.log(ccdf[mascara])
        slope, intercept = np.polyfit(x, y, 1)
        yhat = slope * x + intercept
        ss_res = float(np.sum((y - yhat) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
        n_cauda = int(c[mascara].sum())
        ajustes.append({
            "tipo_grau": nome,
            "xmin_percentil90": xmin,
            "inclinacao_ccdf": float(slope),
            "gamma_estimado": float(1 - slope),
            "r2_linear": r2,
            "vertices_grau_positivo": int(c.sum()),
            "vertices_totais_denominador": n_vertices,
            "pontos_na_cauda": int(mascara.sum()),
            "vertices_na_cauda": n_cauda,
            "observacao": (
                "Ajuste linear descritivo log-log da CCDF; denominador inclui todos os vertices, "
                "inclusive grau zero. R2 nao comprova lei de potencia; nao foi feito teste KS/MLE formal."
            ),
        })
        k_fit = k[mascara]
        ax.loglog(k_fit, np.exp(intercept) * (k_fit.astype(float) ** slope), linestyle="--", linewidth=1)

    ax.set_xlabel("Grau k")
    ax.set_ylabel("CCDF: P(K >= k), denominador = todos os vertices")
    ax.set_title("Distribuicao acumulada complementar dos graus - wiki-Talk")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RES / "ccdf_graus_loglog.png", dpi=220)
    plt.close(fig)
    gravar_csv("ajuste_lei_potencia_ccdf.csv", ajustes)
    return ajustes


def atualizar_ataque_direcionado() -> dict:
    rows = ler_csv("robustez_resultados.csv")
    ataques = [x for x in rows if x["cenario"] == "ataque_direcionado_top_grau_5_porcento"]
    if len(ataques) != 1:
        raise ValueError("Execute 07_robustez.py antes: esperado exatamente um cenário de ataque direcionado.")
    ataque = ataques[0]
    if not ataque.get("metodo_calculo_distancia"):
        ataque["metodo_calculo_distancia"] = "metodo nao registrado no CSV de origem"
    if not ataque.get("criterio_desempate_ataque"):
        ataque["criterio_desempate_ataque"] = "ver script 07_robustez.py"
    random_rows = [x for x in rows if x["cenario"] == "aleatorio_5_porcento"]
    if len(random_rows) != 30:
        raise ValueError(f"Esperadas 30 falhas aleatorias, encontradas {len(random_rows)}. Reexecute 07_robustez.py.")
    campos = [
        "maior_componente_vertices", "maior_componente_fracao_remanescente",
        "maior_componente_fracao_original", "numero_componentes",
        "distancia_media_amostral", "vertices_isolados", "fracao_vertices_isolados",
    ]
    resumo = []
    for campo in campos:
        vals = [float(x[campo]) for x in random_rows if x.get(campo) not in (None, "", "nan")]
        resumo.append({
            "metrica": campo,
            "media": statistics.mean(vals) if vals else "",
            "desvio_padrao": statistics.stdev(vals) if len(vals) > 1 else 0.0,
            "minimo": min(vals) if vals else "",
            "maximo": max(vals) if vals else "",
            "repeticoes_validas": len(vals),
            "valor_ataque_direcionado": ataque.get(campo, ""),
            "metodo_ataque": ataque.get("metodo_calculo_distancia", ""),
        })
    gravar_csv("robustez_resumo.csv", resumo)
    return ataque


def gerar_boxplot(ataque: dict) -> None:
    rows = ler_csv("robustez_resultados.csv")
    aleatorios = [x for x in rows if x["cenario"] == "aleatorio_5_porcento"]
    configuracoes = [
        ("maior_componente_fracao_original", "Maior componente / componente inicial", False),
        ("numero_componentes", "Numero de componentes (escala simetrica log)", True),
        ("distancia_media_amostral", "Distancia media na maior componente", False),
        ("fracao_vertices_isolados", "Fracao de vertices isolados", False),
    ]
    fig, eixos = plt.subplots(2, 2, figsize=(13, 9))
    for ax, (campo, titulo, log) in zip(eixos.flat, configuracoes):
        vals = [
            float(x[campo]) for x in aleatorios
            if x.get(campo) not in (None, "", "nan") and math.isfinite(float(x[campo]))
        ]
        if not vals:
            raise ValueError(f"Sem valores validos para a metrica {campo} no boxplot.")
        at = float(ataque[campo])
        media = statistics.mean(vals)
        dp = statistics.stdev(vals)
        ax.boxplot([vals], positions=[1], widths=0.45, showmeans=False)
        ax.errorbar([1], [media], yerr=[dp], fmt="D", capsize=5, label="Media +/- desvio-padrao")
        ax.scatter([2], [at], marker="s", s=45, label="Ataque top 5% por grau")
        ax.set_xticks([1, 2])
        ax.set_xticklabels(["Aleatoria", "Ataque"])
        if log:
            ax.set_yscale("log")
        ax.set_title(titulo)
        ax.grid(True, axis="y", alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("Robustez do wiki-Talk: falhas aleatorias e ataque direcionado")
    fig.tight_layout()
    fig.savefig(RES / "boxplot_robustez.png", dpi=220)
    plt.close(fig)


def gerar_figura_small_world() -> None:
    rows = ler_csv("small_world_comparacao.csv")
    d = {x["metrica"]: float(x["valor"]) for x in rows}
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    axes[0].bar(["wiki-Talk", "ER aprox."], [d["L_real_estimado"], d["L_ER_aproximado"]])
    axes[0].set_title("Distancia media L")
    axes[0].set_ylabel("Passos (aproximacao / amostra)")
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[1].bar(["wiki-Talk", "ER aprox."], [d["C_real_estimado"], d["C_ER_aproximado"]])
    axes[1].set_yscale("log")
    axes[1].set_title("Clustering C (escala log)")
    axes[1].set_ylabel("Coeficiente médio local")
    axes[1].grid(True, axis="y", which="both", alpha=0.25)
    fig.suptitle("wiki-Talk versus modelo de Erdos-Renyi aproximado")
    fig.tight_layout()
    fig.savefig(RES / "small_world_comparacao.png", dpi=220)
    plt.close(fig)


def main() -> None:
    RES.mkdir(exist_ok=True)
    c = atualizar_clustering_e_small_world()
    rotular_estimativa_triangulos()
    ajustes = regenerar_ccdf()
    ataque = atualizar_ataque_direcionado()
    gerar_boxplot(ataque)
    gerar_figura_small_world()
    print(f"Clustering sincronizado: {c:.10f}")
    for x in ajustes:
        print(f"CCDF {x['tipo_grau']}: gamma={x['gamma_estimado']:.6f}, R2={x['r2_linear']:.6f}, xmin={x['xmin_percentil90']}")
    print("Ataque direcionado recalculado:")
    for k, v in ataque.items():
        print(f"  {k}: {v}")
    print("Graficos e tabelas consolidados em resultados/.")


if __name__ == "__main__":
    main()
