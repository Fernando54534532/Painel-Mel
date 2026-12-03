"""
Painel do Mel no Brasil (2020–2025) – ABEX VI
Dashboard em Streamlit que lê a base final gerada pelo notebook Analise_FernandoBraghini_IgorHenrique_BernardoCaciamani_WilliamMatheus_MateusBatista.ipynb.

Rodar localmente:  streamlit run app.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# Configuração e padrão visual (o mesmo dos gráficos do notebook)
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Painel do Mel no Brasil", page_icon="🍯", layout="wide")

LARANJA, CINZA, CINZA_TXT, PRETO = "#E8730C", "#C4C4C4", "#6B6B6B", "#222222"
plt.rcParams.update({
    "font.size": 11, "axes.titlesize": 14, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": CINZA, "xtick.color": CINZA_TXT, "ytick.color": CINZA_TXT,
    "text.parse_math": False, "figure.dpi": 110,
})
# pasta da base final ao lado do app (aceita qualquer nome que comece com "Base_Final")
AQUI = Path(__file__).parent
_pastas = [p for p in sorted(AQUI.rglob("fato_mel_uf_ano.csv"))]   # acha a base mesmo se a pasta tiver outro nome
if not _pastas:
    st.error("Não encontrei a base de dados (arquivo fato_mel_uf_ano.csv). Suba para o GitHub a pasta dados "
             "inteira, no mesmo lugar do app.py.")
    st.write("Arquivos encontrados ao lado do app.py:", sorted(x.name for x in AQUI.iterdir()))
    st.stop()
PASTA = _pastas[0].parent
FONTE = "Fonte: IBGE – Pesquisa da Pecuária Municipal (Tabela 74). Valores nominais. 2025: dados preliminares."


def brl(v, casas=0):
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def ler(nome):
    return pd.read_csv(PASTA / f"{nome}.csv", sep=";", decimal=",", encoding="utf-8-sig")


@st.cache_data
def carregar():
    return ler("fato_mel_uf_ano"), ler("fato_mel_municipio_2025"), ler("dim_uf")


def agrega(df, chaves):
    g = df.groupby(chaves, as_index=False)[["producao_kg", "valor_reais"]].sum()
    g["preco_rs_kg"] = g["valor_reais"] / g["producao_kg"]
    return g


def figura(altura=4.2):
    fig, ax = plt.subplots(figsize=(8, altura))
    return fig, ax


def mostrar(fig, titulo, subtitulo=""):
    ax = fig.axes[0]
    ax.set_title(titulo, loc="left", pad=24 if subtitulo else 8, color=PRETO)
    if subtitulo:
        ax.text(0, 1.02, subtitulo, transform=ax.transAxes, color=CINZA_TXT, fontsize=9.5, va="bottom")
    st.pyplot(fig)
    plt.close(fig)


def barras_h(ax, rotulos, valores, destaque, fmt):
    cores = [LARANJA if d else CINZA for d in destaque]
    ax.barh(rotulos, valores, color=cores, height=0.65)
    folga = max(valores) * 0.01 if len(valores) else 0
    for r, v, d in zip(rotulos, valores, destaque):
        ax.text(v + folga, r, fmt(v), va="center", fontsize=9,
                color=PRETO if d else CINZA_TXT, fontweight="bold" if d else "normal")
    ax.set_xticks([]); ax.tick_params(axis="y", length=0)
    for t, d in zip(ax.get_yticklabels(), destaque):
        if d: t.set_color(LARANJA); t.set_fontweight("bold")
    ax.set_xlim(0, max(valores) * 1.18 if len(valores) else 1)


fato, mun, dim_uf = carregar()
ANOS = sorted(fato.ano.unique())
REGIOES = ["Sul", "Nordeste", "Sudeste", "Centro-Oeste", "Norte"]

# ----------------------------------------------------------------------------
# Filtros
# ----------------------------------------------------------------------------
st.sidebar.header("Filtros")
ano = st.sidebar.select_slider("Ano", options=ANOS, value=ANOS[-1])
regioes = st.sidebar.multiselect("Regiões", REGIOES, default=REGIOES)
destaque = st.sidebar.selectbox("Região em destaque (laranja)", REGIOES, index=0)
st.sidebar.caption("Os filtros valem para todas as abas. A aba Municípios usa sempre 2025, o único ano com dados municipais.")
st.sidebar.markdown("---")
st.sidebar.caption(FONTE)

if not regioes:
    st.warning("Selecione ao menos uma região.")
    st.stop()

f = fato[fato.regiao.isin(regioes)]
f_ano = f[f.ano == ano]
br_ano = agrega(fato, ["ano"]).set_index("ano")          # Brasil inteiro (referência)
sel_ano = agrega(f, ["ano"]).set_index("ano")            # recorte filtrado
reg = agrega(fato, ["regiao", "ano"])

# ----------------------------------------------------------------------------
# Cabeçalho
# ----------------------------------------------------------------------------
st.title("🍯 Painel do Mel no Brasil")
st.markdown("**Onde está o valor do mel e quanto o produtor recebe por quilo?** "
            "Dados oficiais do IBGE, 2020–2025, para apoiar apicultores e cooperativas.")

aba = st.tabs(["Painel interativo", "Visão geral", "Estados", "Regiões", "Municípios (2025)", "Recomendação", "Dados e método"])

# ----------------------------------------------------------------------------
# 0. Painel interativo (HTML/JavaScript feito pelo grupo, corrigido pelo notebook)
# ----------------------------------------------------------------------------
with aba[0]:
    import streamlit.components.v1 as components
    st.caption("Painel com filtros próprios de ano e região. Os filtros da barra lateral valem para as outras abas.")
    arq_painel = AQUI / "painel_mel.html"
    if arq_painel.exists():
        components.html(arq_painel.read_text(encoding="utf-8"), height=3200, scrolling=True)
    else:
        st.warning("O arquivo painel_mel.html não foi encontrado. Suba esse arquivo para o GitHub, ao lado do app.py.")

# ----------------------------------------------------------------------------
# 1. Visão geral
# ----------------------------------------------------------------------------
with aba[1]:
    atual = sel_ano.loc[ano]
    ant = sel_ano.loc[ano - 1] if ano - 1 in sel_ano.index else None
    delta = lambda col: None if ant is None else f"{(atual[col] / ant[col] - 1) * 100:+.1f}% vs {ano - 1}".replace(".", ",")
    part = atual.valor_reais / br_ano.loc[ano, "valor_reais"] * 100

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Valor da produção", f"R$ {brl(atual.valor_reais / 1e6)} mi", delta("valor_reais"))
    c2.metric("Produção", f"{brl(atual.producao_kg / 1000)} t", delta("producao_kg"))
    c3.metric("Preço médio ao produtor", f"R$ {brl(atual.preco_rs_kg, 2)}/kg", delta("preco_rs_kg"))
    c4.metric("Participação no valor do Brasil", f"{brl(part, 1)}%")

    col_a, col_b = st.columns(2)
    with col_a:
        s = sel_ano.valor_reais / 1e6
        fig, ax = figura()
        ax.plot(s.index, s.values, color=CINZA, lw=2.5, marker="o", ms=5)
        ax.scatter([ano], [s[ano]], color=LARANJA, s=90, zorder=4)
        for x, y in s.items():
            ax.text(x, y + s.max() * 0.03, f"{brl(y)}", ha="center", fontsize=9,
                    color=LARANJA if x == ano else CINZA_TXT, fontweight="bold" if x == ano else "normal")
        ax.set_ylim(0, s.max() * 1.2); ax.set_yticks([]); ax.set_xticks(s.index); ax.tick_params(axis="x", length=0)
        cres = (s.iloc[-1] / s.iloc[0] - 1) * 100
        mostrar(fig, f"Valor da produção {'sobe' if cres >= 0 else 'cai'} {brl(abs(cres))}% de {s.index[0]} a {s.index[-1]}",
                "Valor da produção de mel no recorte selecionado (R$ milhões)")
    with col_b:
        idx = sel_ano[["valor_reais", "producao_kg"]] / sel_ano[["valor_reais", "producao_kg"]].iloc[0] * 100
        fig, ax = figura()
        ax.axhline(100, color=CINZA, lw=1, ls=":")
        ax.plot(idx.index, idx.producao_kg, color=CINZA, lw=2.5, marker="o", ms=4)
        ax.plot(idx.index, idx.valor_reais, color=LARANJA, lw=3, marker="o", ms=5)
        ax.text(idx.index[-1] + 0.1, idx.valor_reais.iloc[-1], f"Valor\n+{brl(idx.valor_reais.iloc[-1] - 100)}%",
                color=LARANJA, fontweight="bold", va="center", fontsize=9.5)
        ax.text(idx.index[-1] + 0.1, idx.producao_kg.iloc[-1], f"Volume\n+{brl(idx.producao_kg.iloc[-1] - 100)}%",
                color=CINZA_TXT, va="center", fontsize=9.5)
        ax.set_xlim(idx.index[0] - 0.2, idx.index[-1] + 0.9); ax.set_yticks([]); ax.set_xticks(idx.index)
        ax.tick_params(axis="x", length=0)
        mais = "valor" if idx.valor_reais.iloc[-1] > idx.producao_kg.iloc[-1] else "volume"
        mostrar(fig, f"O {mais} cresce mais rápido: o ganho vem do {'preço' if mais == 'valor' else 'volume'}",
                f"Índice {idx.index[0]} = 100")

# ----------------------------------------------------------------------------
# 2. Estados
# ----------------------------------------------------------------------------
with aba[2]:
    col_a, col_b = st.columns(2)
    e = f_ano.sort_values("valor_reais").tail(15)
    with col_a:
        fig, ax = figura(5.5)
        barras_h(ax, e.sigla, e.valor_reais / 1e6, e.regiao == destaque, lambda v: f"R$ {brl(v)} mi")
        lider = e.iloc[-1]
        mostrar(fig, f"{lider.uf} lidera o valor da produção em {ano}",
                f"Valor da produção por estado (R$ milhões); laranja = {destaque}")
    with col_b:
        p = f_ano.sort_values("preco_rs_kg")
        fig, ax = figura(5.5)
        barras_h(ax, p.sigla, p.preco_rs_kg, p.regiao == destaque, lambda v: f"R$ {brl(v, 2)}")
        maior = f_ano.loc[f_ano.producao_kg.idxmax()]
        rank = list(p.sigla).index(maior.sigla) + 1
        mostrar(fig, f"{maior.uf}, maior produtor, tem o {rank}º menor preço",
                f"Preço implícito ao produtor por estado em {ano} (R$/kg)")

    fig, ax = figura(4.4)
    out = f_ano[f_ano.regiao != destaque]; den = f_ano[f_ano.regiao == destaque]
    ax.scatter(out.producao_kg / 1000, out.preco_rs_kg, color=CINZA, s=40)
    ax.scatter(den.producao_kg / 1000, den.preco_rs_kg, color=LARANJA, s=70)
    for _, r in den.iterrows():
        ax.annotate(r.sigla, (r.producao_kg / 1000, r.preco_rs_kg), xytext=(5, 4), textcoords="offset points",
                    color=LARANJA, fontweight="bold", fontsize=9)
    ax.set_xscale("log"); ax.set_xlabel("Produção (escala logarítmica)", color=CINZA_TXT)
    ax.set_xticks([10, 100, 1000, 10000]); ax.set_xticklabels(["10 t", "100 t", "1 mil t", "10 mil t"])
    ax.minorticks_off()
    ax.set_ylabel("R$/kg", color=CINZA_TXT); ax.spines["left"].set_visible(True)
    r = np.corrcoef(np.log(f_ano.producao_kg.clip(lower=1)), f_ano.preco_rs_kg)[0, 1] if len(f_ano) > 2 else np.nan
    sentido = "menos" if r < 0 else "mais"
    mostrar(fig, f"Quanto mais o estado produz, {sentido} recebe por quilo (r = {brl(r, 2)})",
            f"Cada ponto é um estado em {ano}; laranja = {destaque}")

# ----------------------------------------------------------------------------
# 3. Regiões
# ----------------------------------------------------------------------------
with aba[3]:
    r_ano = reg[(reg.ano == ano) & reg.regiao.isin(regioes)].copy()
    tot = reg[reg.ano == ano][["producao_kg", "valor_reais"]].sum()
    r_ano["% produção"] = r_ano.producao_kg / tot.producao_kg * 100
    r_ano["% valor"] = r_ano.valor_reais / tot.valor_reais * 100
    r_ano = r_ano.sort_values("% valor")

    col_a, col_b = st.columns(2)
    with col_a:
        fig, ax = figura(3.6)
        barras_h(ax, r_ano.regiao, r_ano["% produção"], r_ano.regiao == destaque, lambda v: f"{brl(v, 1)}%")
        mostrar(fig, "Participação na produção (kg)", f"% do volume nacional em {ano}")
    with col_b:
        fig, ax = figura(3.6)
        barras_h(ax, r_ano.regiao, r_ano["% valor"], r_ano.regiao == destaque, lambda v: f"{brl(v, 1)}%")
        mostrar(fig, "Participação no valor (R$)", f"% do valor nacional em {ano}")

    pv = reg[reg.regiao.isin(regioes)].pivot(index="ano", columns="regiao", values="preco_rs_kg")
    fig, ax = figura(4.4)
    fim = pv.iloc[-1].sort_values(); ult = -1e9
    for rr in pv.columns:
        ax.plot(pv.index, pv[rr], color=LARANJA if rr == destaque else CINZA, lw=3 if rr == destaque else 2)
    for rr, v in fim.items():
        y = max(v, ult + 1.3); ult = y
        ax.text(pv.index[-1] + 0.1, y, f"{rr}  R$ {brl(pv[rr].iloc[-1], 2)}", va="center", fontsize=9,
                color=LARANJA if rr == destaque else CINZA_TXT, fontweight="bold" if rr == destaque else "normal")
    ax.set_xlim(pv.index[0] - 0.1, pv.index[-1] + 1.7); ax.set_xticks(pv.index); ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    if destaque in pv.columns:
        preco_ano = reg[reg.ano == ano].set_index("regiao").preco_rs_kg   # todas as regiões, não só as filtradas
        topo = preco_ano.idxmax()
        if topo == destaque:
            titulo = f"{destaque} tem o maior preço ao produtor em {ano}"
        else:
            titulo = f"{destaque} recebe {brl(pv.loc[ano, destaque] / preco_ano.max() * 100)}% do preço pago no {topo} em {ano}"
    else:
        titulo = "Preço ao produtor por região"
    mostrar(fig, titulo, "Preço implícito ao produtor por região (R$/kg), 2020–2025")

# ----------------------------------------------------------------------------
# 4. Municípios
# ----------------------------------------------------------------------------
with aba[4]:
    m = mun[mun.regiao.isin(regioes)].copy()
    ufs = sorted(m.sigla.unique())
    c1, c2, c3 = st.columns([1, 1, 2])
    uf_sel = c1.selectbox("Estado", ["Todos"] + ufs)
    top_n = c2.slider("Quantos municípios no ranking", 5, 30, 10)
    busca = c3.text_input("Procurar município", "")
    if uf_sel != "Todos":
        m = m[m.sigla == uf_sel]
    prod = m.dropna(subset=["producao_kg"]).query("producao_kg > 0").sort_values("producao_kg", ascending=False)

    k1, k2, k3 = st.columns(3)
    k1.metric("Municípios produtores", brl(len(prod)))
    k2.metric("Produção total", f"{brl(prod.producao_kg.sum() / 1000)} t")
    if len(prod) >= 10:
        conc = prod.head(max(1, int(len(prod) * 0.1))).producao_kg.sum() / prod.producao_kg.sum() * 100
        k3.metric("Produção nos 10% maiores municípios", f"{brl(conc)}%")

    t = prod.head(top_n).iloc[::-1]
    if len(t):
        fig, ax = figura(max(3.5, 0.32 * len(t) + 1))
        rot = t.municipio + " (" + t.sigla + ")"
        barras_h(ax, rot, t.producao_kg / 1000, t.regiao == destaque, lambda v: f"{brl(v)} t")
        n_dest = (t.regiao == destaque).sum()
        mostrar(fig, f"{n_dest} dos {len(t)} maiores municípios do recorte estão no {destaque}",
                "Produção de mel em 2025 (toneladas)")

    tabela = m.copy()
    if busca:
        tabela = tabela[tabela.municipio.str.contains(busca, case=False, na=False)]
    tabela = tabela.sort_values("producao_kg", ascending=False)
    tabela["situação"] = np.where(tabela.producao_kg.isna(), "não informado (IBGE)",
                                  np.where(tabela.producao_kg > 0, "produtor", "sem produção"))
    st.dataframe(tabela[["municipio", "sigla", "regiao", "producao_kg", "situação"]]
                 .rename(columns={"municipio": "Município", "sigla": "UF", "regiao": "Região", "producao_kg": "Produção (kg)"}),
                 hide_index=True, height=320)

# ----------------------------------------------------------------------------
# 5. Recomendação
# ----------------------------------------------------------------------------
with aba[5]:
    sul = reg[(reg.regiao == "Sul") & (reg.ano == ano)].iloc[0]
    reg_a = reg[reg.ano == ano].set_index("regiao")
    top_reg = reg_a.preco_rs_kg.idxmax()
    gap = reg_a.loc[top_reg, "preco_rs_kg"] - sul.preco_rs_kg
    meta = 0.10 * sul.producao_kg * gap   # cenário: 10% do volume vendido com o preço da região mais bem paga

    st.subheader("Agregar valor, não só volume")
    c1, c2, c3 = st.columns(3)
    c1.metric(f"Preço do Sul em {ano}", f"R$ {brl(sul.preco_rs_kg, 2)}/kg")
    c2.metric(f"Preço no {top_reg}", f"R$ {brl(reg_a.loc[top_reg, 'preco_rs_kg'], 2)}/kg")
    c3.metric("Receita extra se 10% do volume do Sul alcançasse esse preço", f"R$ {brl(meta / 1e6)} mi/ano")

    st.markdown(f"""
**Diagnóstico.** O Sul responde por {brl(sul.valor_reais / reg_a.valor_reais.sum() * 100, 1)}% do valor do mel no país,
mas recebe R$ {brl(sul.preco_rs_kg, 2)}/kg, R$ {brl(gap, 2)} a menos que o {top_reg}. O produtor do Sul vende
**volume a preço de commodity**.

**Recomendação para apicultores e cooperativas do Sul**
1. **Inspeção sanitária (SIF/SISBI):** permite vender fora do município e do estado, inclusive para redes de supermercado.
2. **Selos e certificação:** orgânico e indicação geográfica (por exemplo, mel de florada típica da região) diferenciam o produto da commodity.
3. **Venda fracionada com marca própria:** potes e sachês no lugar do balde ou tambor a granel capturam a margem do varejo.
4. **Organização em cooperativas:** a produção está espalhada por milhares de municípios, então a certificação e a marca precisam de escala coletiva.

*O cenário de receita extra é ilustrativo: aplica a diferença de preço entre regiões a 10% do volume do Sul e não desconta custos de certificação e embalagem.*
""")

# ----------------------------------------------------------------------------
# 6. Dados e método
# ----------------------------------------------------------------------------
with aba[6]:
    st.markdown("""
**Fonte.** IBGE, Pesquisa da Pecuária Municipal (PPM), Tabela 74, via SIDRA: produção (kg) e valor da produção (mil R$)
de mel de abelha por UF (2020–2025) e por município (2025). Os dados de 2025 são preliminares.

**Preço implícito** = valor da produção ÷ produção. É o preço médio recebido pelo produtor, em valores nominais (sem correção pela inflação).

**Tratamento.** Símbolos do IBGE: `-` vira 0; `...`, `..` e `X` viram nulos. A linha "Guanabara" foi removida. O passo a passo completo está no notebook `Analise_FernandoBraghini_IgorHenrique_BernardoCaciamani_WilliamMatheus_MateusBatista.ipynb`.
""")
    st.dataframe(f_ano.drop(columns=["valor_reais"]).rename(columns={
        "ano": "Ano", "regiao": "Região", "uf": "UF", "sigla": "Sigla", "producao_kg": "Produção (kg)",
        "valor_mil_reais": "Valor (mil R$)", "preco_rs_kg": "Preço (R$/kg)"}),
        hide_index=True)
    st.download_button("Baixar dados filtrados (CSV)", f.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="mel_filtrado.csv", mime="text/csv")
