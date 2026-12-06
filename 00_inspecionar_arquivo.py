from pathlib import Path
import gzip
import sys

ARQUIVO = Path("data/wiki-Talk.txt.gz")


def main() -> None:
    if not ARQUIVO.exists():
        print(f"Arquivo nao encontrado: {ARQUIVO.resolve()}")
        print("Coloque wiki-Talk.txt.gz dentro da pasta data do projeto.")
        sys.exit(1)

    print(f"Arquivo: {ARQUIVO.resolve()}")
    print(f"Tamanho compactado: {ARQUIVO.stat().st_size / (1024 ** 2):.2f} MB")
    print("\nPrimeiras 15 linhas (lidas diretamente do .gz):")

    try:
        with gzip.open(ARQUIVO, "rt", encoding="utf-8", errors="replace") as entrada:
            for numero, linha in enumerate(entrada, start=1):
                print(f"{numero:02d}: {linha.rstrip()}" )
                if numero >= 15:
                    break
    except (OSError, EOFError) as erro:
        print(f"Nao foi possivel ler o arquivo gzip: {erro}")
        sys.exit(2)

    print("\nInspecao concluida. Nenhum arquivo foi alterado ou descompactado.")


if __name__ == "__main__":
    main()
