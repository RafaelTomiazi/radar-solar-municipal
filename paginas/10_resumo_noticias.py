# Pagina nova no TP5 (caminho 2: sumarizacao automatica com LLM).
# O LLM local resumiu e classificou em lote as noticias da ANEEL coletadas por
# web scraping (script Code/LLM/resumo_lote_noticias.py). Aqui so leio o CSV
# pronto, entao a pagina abre rapido mesmo sem a API/modelo no ar.

import os

import pandas as pd
import streamlit as st

import comum

CAMINHO = os.path.join(comum.PASTA_PROCESSED, "noticias_resumidas.csv")
CAMINHO_BOLETIM = os.path.join(comum.PASTA_PROCESSED, "boletim_periodo.md")

NOMES_CLASSE = {
    "afeta_gd": "Muda algo para energia solar (GD)",
    "afeta_consumidor": "Afeta a conta de luz em geral",
    "nao_afeta": "Não afeta nenhum dos dois",
    "indefinida": "Modelo não soube classificar",
}

st.header("Resumo automático das notícias da ANEEL")
st.write(
    "Um gestor de prefeitura não tem tempo de ler dezenas de notícias da ANEEL. Aqui o LLM local "
    "(**Qwen2.5-0.5B-Instruct**) leu cada notícia coletada por web scraping e devolveu um **resumo de "
    "3 frases** e se ela **muda algo para quem tem ou quer energia solar**. Tudo é texto gerado por IA: "
    "abra a notícia original antes de tomar decisão."
)


@st.cache_data
def carregar_resumos():
    if not os.path.exists(CAMINHO):
        return None
    tabela = pd.read_csv(CAMINHO, parse_dates=["data"])
    tabela["classe_nome"] = tabela["classe_llm"].map(NOMES_CLASSE).fillna("Modelo não soube classificar")
    tabela["numeros_nao_conferem"] = tabela["numeros_nao_conferem"].fillna("")
    return tabela


resumos = carregar_resumos()
if resumos is None or resumos.empty:
    st.warning("Ainda não há resumos. Rode `python Code/LLM/resumo_lote_noticias.py`.")
    st.stop()

total_noticias = len(comum.carregar_noticias())

# ---- numeros do lote (o ciclo: coleta -> LLM -> conferencia)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Notícias resumidas", f"{len(resumos)} de {total_noticias}")
relevantes = resumos["classe_llm"].isin(["afeta_gd", "afeta_consumidor"]).sum()
c2.metric("Importam para o gestor", int(relevantes))
compressao = 1 - resumos["palavras_resumo"].sum() / resumos["palavras_original"].sum()
c3.metric("Texto a menos para ler", f"{compressao:.0%}".replace(".", ","))
sem_invencao = (resumos["numeros_nao_conferem"] == "").mean()
c4.metric("Resumos sem número inventado", f"{sem_invencao:.0%}")

# ---- boletim do periodo (resumo dos resumos)
if os.path.exists(CAMINHO_BOLETIM):
    with open(CAMINHO_BOLETIM, encoding="utf-8") as f:
        cabecalho, _, boletim = f.read().partition("\n\n")
    st.subheader("Boletim do período (gerado por IA)")
    st.info(boletim.strip())
    st.caption("Resumo dos resumos das notícias mais recentes marcadas como relevantes. " + cabecalho.replace("\n", " · "))

# ---- graficos
g1, g2 = st.columns(2)
with g1:
    st.subheader("O que o LLM encontrou")
    comum.grafico_barras(resumos["classe_nome"].value_counts(), "notícias")
with g2:
    st.subheader("LLM x regra de palavras-chave")
    # tema_gd veio do TP2 (palavras como 'geração distribuída', 'solar'). comparo
    # com a classe do LLM pra ver onde os dois concordam
    llm_diz_gd = resumos["classe_llm"] == "afeta_gd"
    regra_diz_gd = resumos["tema_gd_palavras"].astype(str).str.lower().isin(["true", "1", "sim"])
    concordancia = (llm_diz_gd == regra_diz_gd).mean()
    cruzada = pd.crosstab(
        regra_diz_gd.map({True: "Regra: é GD", False: "Regra: não é GD"}),
        llm_diz_gd.map({True: "LLM: afeta GD", False: "LLM: não afeta GD"}),
    )
    cruzada.index.name = None
    cruzada.columns.name = None
    st.dataframe(cruzada, width="stretch")
    st.caption(
        f"Concordância entre o LLM e a regra de palavras-chave: **{concordancia:.0%}**. "
        "Onde discordam vale ler a notícia: a regra só vê palavras, o LLM tenta entender o assunto."
    )

# ---- interacao: filtrar e ler
st.subheader("Ler os resumos")
f1, f2 = st.columns([1, 2])
classes = f1.multiselect("Impacto", list(NOMES_CLASSE.values()), default=[NOMES_CLASSE["afeta_gd"], NOMES_CLASSE["afeta_consumidor"]])
busca = f2.text_input("Buscar no título ou resumo", placeholder="ex.: tarifa, bandeira, compensação")

filtradas = resumos[resumos["classe_nome"].isin(classes)] if classes else resumos
if busca:
    termo = busca.lower()
    filtradas = filtradas[filtradas["titulo"].str.lower().str.contains(termo) | filtradas["resumo"].str.lower().str.contains(termo)]

st.caption(f"{len(filtradas)} notícia(s)")
for linha in filtradas.sort_values("data", ascending=False).itertuples():
    with st.expander(f"{linha.data:%d/%m/%Y} · {linha.titulo}"):
        st.markdown(f"**{linha.classe_nome}**")
        st.write(linha.resumo)
        if linha.numeros_nao_conferem:
            st.warning(f"Números que não aparecem na notícia original (conferir): {linha.numeros_nao_conferem}")
        st.markdown(f"[Abrir a notícia original]({linha.url}) · {linha.palavras_original} palavras → {linha.palavras_resumo} no resumo")

st.divider()
st.caption(
    "Para resumir um texto novo na hora, use a página **IA local (LLM)**. Lá o modelo roda em tempo real pela API."
)
