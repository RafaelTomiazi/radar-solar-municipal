# TP5 - sumarizacao automatica em lote das noticias da ANEEL (caminho 2 do TP5)
#
# Pega as noticias coletadas por web scraping (data/external/noticias_aneel.csv),
# roda o LLM local (Qwen2.5-0.5B, o mesmo do TP4) em cada uma e salva:
#   - resumo em linguagem simples (3 frases)
#   - classe de impacto (afeta_gd / afeta_consumidor / nao_afeta)
#   - validacao: numeros que o modelo escreveu e que nao estao no texto original
# No fim junta os resumos das noticias que afetam GD/consumidor num "boletim do
# periodo" (map-reduce: resume cada uma, depois resume os resumos).
#
# Uso: python Code/LLM/resumo_lote_noticias.py [--limite-min 25]
# Roda em lote (offline) porque no CPU cada noticia leva uns segundos; o
# dashboard so le o CSV pronto e fica rapido.
import argparse
import os
import sys
import time

import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "Code", "API"))
import llm_local  # noqa: E402
from api import INSTRUCAO_IMPACTO, INSTRUCAO_RESUMO, conferir_numeros, extrair_classe  # noqa: E402

ENTRADA = os.path.join(RAIZ, "data", "external", "noticias_aneel.csv")
SAIDA = os.path.join(RAIZ, "data", "processed", "noticias_resumidas.csv")
SAIDA_BOLETIM = os.path.join(RAIZ, "data", "processed", "boletim_periodo.md")

# o modelo de 0,5B tem contexto curto e no CPU texto grande demora, entao
# mando so o comeco da noticia (o lide quase sempre tem o principal)
MAX_CARACTERES = 1500

INSTRUCAO_BOLETIM = (
    "Você escreve um boletim para gestores de prefeituras. Abaixo estão resumos de "
    "notícias da ANEEL do período. Escreva um parágrafo de no máximo 4 frases dizendo "
    "o que mudou para quem tem ou quer instalar energia solar e para a conta de luz. "
    "Use só o que está nos resumos, não invente números nem datas."
)


def ja_processadas():
    # permite rodar de novo e continuar de onde parou
    if os.path.exists(SAIDA):
        return pd.read_csv(SAIDA)
    return pd.DataFrame()


def processar_noticia(linha):
    texto = f"{linha['titulo']}. {linha['texto']}"[:MAX_CARACTERES]
    inicio = time.time()
    # gerar devolve (texto, segundos)
    resumo, _ = llm_local.gerar(INSTRUCAO_RESUMO, texto, max_tokens=160)
    resposta_classe, _ = llm_local.gerar(INSTRUCAO_IMPACTO, texto, max_tokens=60)
    return {
        "data": linha["data"],
        "categoria": linha["categoria"],
        "titulo": linha["titulo"],
        "url": linha["url"],
        "tema_gd_palavras": linha["tema_gd"],  # regra de palavras-chave do TP2
        "resumo": resumo.strip(),
        "classe_llm": extrair_classe(resposta_classe),
        "numeros_nao_conferem": ";".join(conferir_numeros(resumo, texto)),
        "palavras_original": len(str(linha["texto"]).split()),
        "palavras_resumo": len(resumo.split()),
        "segundos": round(time.time() - inicio, 1),
    }


def gerar_boletim(tabela):
    relevantes = tabela[tabela["classe_llm"].isin(["afeta_gd", "afeta_consumidor"])]
    if relevantes.empty:
        relevantes = tabela
    # pego as mais recentes pra caber no contexto do modelo pequeno
    relevantes = relevantes.sort_values("data", ascending=False).head(8)
    juntos = "\n".join(f"- ({r.data}) {r.resumo}" for r in relevantes.itertuples())
    boletim, _ = llm_local.gerar(INSTRUCAO_BOLETIM, juntos, max_tokens=200)
    boletim = boletim.strip()
    periodo = f"{tabela['data'].min()} a {tabela['data'].max()}"
    with open(SAIDA_BOLETIM, "w", encoding="utf-8") as f:
        f.write(f"periodo: {periodo}\nnoticias_base: {len(relevantes)}\n\n{boletim}\n")
    return boletim


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limite-min", type=float, default=25, help="para depois de X minutos")
    args = parser.parse_args()

    noticias = pd.read_csv(ENTRADA).sort_values("data", ascending=False)
    feitas = ja_processadas()
    urls_feitas = set(feitas["url"]) if not feitas.empty else set()
    llm_local.carregar_modelo()

    novas, comeco = [], time.time()
    for _, linha in noticias.iterrows():
        if linha["url"] in urls_feitas:
            continue
        if time.time() - comeco > args.limite_min * 60:
            print("Tempo limite atingido, o resto fica pra proxima rodada")
            break
        try:
            novas.append(processar_noticia(linha))
            print(f"[{len(novas)}] {novas[-1]['classe_llm']:16} {novas[-1]['segundos']:5}s  {linha['titulo'][:60]}", flush=True)
        except Exception as erro:  # uma noticia com problema nao derruba o lote
            print("Falhou:", linha["titulo"][:60], "-", erro, flush=True)
        # salvo a cada noticia pra nao perder nada se cair
        tabela = pd.concat([feitas, pd.DataFrame(novas)], ignore_index=True)
        tabela.to_csv(SAIDA, index=False)

    tabela = pd.read_csv(SAIDA)
    print(f"Total resumidas: {len(tabela)} de {len(noticias)}")
    print("Boletim:", gerar_boletim(tabela))


if __name__ == "__main__":
    main()
