import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
import seaborn as sns
import base64

st.set_page_config(page_title="Dashboard PRF", layout="wide")

# Carregar e converter a imagem para base64 para que o HTML consiga exibir
with open("prf.png", "rb") as f:
    img_base64 = base64.b64encode(f.read()).decode()

# ── Estilos globais ──────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stMetric"] {
    background: #1e2130;
    border-radius: 10px;
    padding: 16px;
}
.metric-card {
    display: flex;
    align-items: center;
    gap: 16px;
    background: #1e2130;
    border-radius: 10px;
    padding: 18px 20px;
}
.metric-icon {
    font-size: 2rem;
    width: 52px;
    height: 52px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.metric-label {
    font-size: 13px;
    opacity: 0.65;
    margin-bottom: 2px;
}
.metric-value {
    font-size: 26px;
    font-weight: 700;
}
.metric-sub {
    font-size: 12px;
    opacity: 0.55;
}
</style>
""", unsafe_allow_html=True)


# ── Dados ────────────────────────────────────────────────────────────────────
@st.cache_data
def carregar_dados():
    df_2025 = pd.read_csv("dados/acidentes_2025.csv", encoding="latin1", sep=";")
    df_2026 = pd.read_csv("dados/acidentes_2026.csv", encoding="latin1", sep=";")
    df = pd.concat([df_2025, df_2026], ignore_index=True)

    df["data_inversa"] = pd.to_datetime(df["data_inversa"])

    for col in ("latitude", "longitude"):
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "."), errors="coerce")

    for col in ("mortos", "feridos_graves"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    return df

df_raw = carregar_dados()


# ── Sidebar — Filtros ────────────────────────────────────────────────────────
with st.sidebar:
    st.title("Filtros")

    # Período
    st.markdown("**PERÍODO**")
    data_min = df_raw["data_inversa"].min().date()
    data_max = df_raw["data_inversa"].max().date()
    periodo = st.slider(
        label="",
        min_value=data_min,
        max_value=data_max,
        value=(data_min, data_max),
        format="DD/MM/YYYY",
    )
    data_inicio, data_fim = periodo
    st.caption(f"{data_inicio.strftime('%d/%m/%Y')} — {data_fim.strftime('%d/%m/%Y')}")

    # UF
    ufs = sorted(df_raw["uf"].dropna().unique())
    uf_sel = st.selectbox("UF", ["Todos"] + ufs)

    # Tipo de veículo
    veiculos = sorted(df_raw["tipo_veiculo"].dropna().unique())
    veiculo_sel = st.selectbox("Tipo de Veículo", ["Todos"] + veiculos)

    # Tipo de acidente
    tipos = sorted(df_raw["tipo_acidente"].dropna().unique())
    tipo_sel = st.selectbox("Tipo de Acidente", ["Todos"] + tipos)

    # Causa
    causas = sorted(df_raw["causa_acidente"].dropna().unique())
    causa_sel = st.selectbox("Causa do Acidente", ["Todos"] + causas)

    if st.button("🔄 Limpar filtros"):
        st.rerun()


# ── Aplicar filtros ──────────────────────────────────────────────────────────
df = df_raw[
    (df_raw["data_inversa"].dt.date >= data_inicio)
    & (df_raw["data_inversa"].dt.date <= data_fim)
].copy()

if uf_sel != "Todos":
    df = df[df["uf"] == uf_sel]
if veiculo_sel != "Todos":
    df = df[df["tipo_veiculo"] == veiculo_sel]
if tipo_sel != "Todos":
    df = df[df["tipo_acidente"] == tipo_sel]
if causa_sel != "Todos":
    df = df[df["causa_acidente"] == causa_sel]


# ── Cabeçalho ────────────────────────────────────────────────────────────────
st.markdown(f"""
<h1 style='text-align:center; margin-bottom:2px;'>
    <img src="data:image/png;base64,{img_base64}" alt="PRF Badge" width="65" style="vertical-align: middle; margin-right: 10px;">  Dashboard de Acidentes Rodoviários
</h1>
<p style='text-align:center; font-size:17px; opacity:0.6; margin-top:0;'>
    Brasil • Dados da Polícia Rodoviária Federal • 2025-2026
</p>
""", unsafe_allow_html=True)


# ── Métricas com ícones ──────────────────────────────────────────────────────
def metric_card(icon, bg, label, value, sub=""):
    st.markdown(f"""
    <div class="metric-card"> 
        <div>
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
with c1:
    metric_card("📋", "#2563eb", "Total de Registros",
                f"{len(df):,}".replace(",", "."), "acidentes registrados")
with c2:
    metric_card("💀", "#dc2626", "Mortes",
                f"{int(df['mortos'].sum()):,}".replace(",", "."), "pessoas")
with c3:
    metric_card("🏥", "#d97706", "Feridos Graves",
                f"{int(df['feridos_graves'].sum()):,}".replace(",", "."), "pessoas")
with c4:
    metric_card("📍", "#16a34a", "Municípios",
                f"{df['municipio'].nunique():,}".replace(",", "."), "municípios alcançados")

st.markdown("<br>", unsafe_allow_html=True)


# ── Acidentes por Estado e por Mês ──────────────────────────────────────────
acidentes_uf = (
    df.groupby("uf").size()
    .reset_index(name="total_acidentes")
    .sort_values("total_acidentes", ascending=False)
)

fig_estado = px.bar(
    acidentes_uf, x="uf", y="total_acidentes",
    text="total_acidentes",
    color="total_acidentes",
    color_continuous_scale="Blues",
    height=420,
)
fig_estado.update_layout(
    title="Acidentes por Estado (UF)",
    coloraxis_showscale=False,
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)

acidentes_mes = (
    df.groupby(df["data_inversa"].dt.to_period("M"))
    .size()
    .reset_index(name="total_acidentes")
)
acidentes_mes["data_inversa"] = acidentes_mes["data_inversa"].astype(str)

fig_mes = px.line(
    acidentes_mes, x="data_inversa", y="total_acidentes",
    markers=True, height=420,
)
fig_mes.update_layout(
    title="Acidentes por Mês",
    xaxis_title="Mês", yaxis_title="Quantidade",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(fig_estado, use_container_width=True)
with col2:
    st.plotly_chart(fig_mes, use_container_width=True)


# ── Classificação do acidente por mês ────────────────────────────────────────
classif_df = df.copy()
classif_df["mes"] = classif_df["data_inversa"].dt.to_period("M").astype(str)

classif_mes = (
    classif_df.groupby(["mes", "classificacao_acidente"])
    .size()
    .reset_index(name="total")
)

fig_classif = px.bar(
    classif_mes,
    x="mes",
    y="total",
    color="classificacao_acidente",
    barmode="stack",
    height=480,
    color_discrete_map={
        "Com Vítimas Feridas": "#f97316",
        "Com Vítimas Fatais":  "#dc2626",
        "Sem Vítimas":         "#3b82f6",
    },
)
fig_classif.update_layout(
    title="Classificação dos Acidentes por Mês",
    xaxis_title="Mês",
    yaxis_title="Quantidade de Acidentes",
    legend_title="Classificação",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)

st.plotly_chart(fig_classif, use_container_width=True)
# ── Heatmap mortalidade ──────────────────────────────────────────────────────
analise_df = df.copy()
analise_df["idade"] = pd.to_numeric(analise_df["idade"], errors="coerce")
analise_df = analise_df.dropna(subset=["idade", "tipo_veiculo"])
analise_df = analise_df[analise_df["idade"].between(18, 90)]

top_veiculos = analise_df["tipo_veiculo"].value_counts().nlargest(4).index
analise_df["tipo_veiculo"] = analise_df["tipo_veiculo"].apply(
    lambda x: x if x in top_veiculos else "Outros"
)
analise_df["faixa_etaria"] = pd.cut(
    analise_df["idade"],
    bins=[18, 25, 35, 45, 60, 90],
    labels=["18-25", "26-35", "36-45", "46-60", "60+"],
)

heatmap_df = (
    analise_df.groupby(["tipo_veiculo", "faixa_etaria"], observed=True)
    .agg(acidentes=("id", "count"), mortos=("mortos", "sum"))
    .reset_index()
)
heatmap_df["taxa_mortalidade"] = (heatmap_df["mortos"] / heatmap_df["acidentes"]) * 100

pivot_df = heatmap_df.pivot_table(
    index="tipo_veiculo", columns="faixa_etaria",
    values="taxa_mortalidade", fill_value=0,
)

# ── Causas ───────────────────────────────────────────────────────────────────
causas_df = (
    df.groupby("causa_acidente").size()
    .reset_index(name="total_acidentes")
    .sort_values("total_acidentes", ascending=False)
)
top9 = causas_df.head(9)
outros_causas = pd.DataFrame({
    "causa_acidente": ["Outros"],
    "total_acidentes": [causas_df.iloc[9:]["total_acidentes"].sum()],
})
causas_df = pd.concat([top9, outros_causas], ignore_index=True)

fig_causas = px.bar(
    causas_df, x="total_acidentes", y="causa_acidente",
    orientation="h", text="total_acidentes",
    color="total_acidentes", color_continuous_scale="Viridis",
    height=480,
)
fig_causas.update_layout(
    title="Principais Causas de Acidentes",
    xaxis_title="Quantidade", yaxis_title="",
    coloraxis_showscale=False,
    yaxis={"categoryorder": "total ascending"},
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)

# ── Letalidade por tipo ──────────────────────────────────────────────────────
agrupado = (
    df.groupby("tipo_acidente")
    .agg(acidentes=("id", "count"), mortos=("mortos", "sum"))
    .reset_index()
)
agrupado["taxa_letalidade"] = (agrupado["mortos"] / agrupado["acidentes"]) * 100
agrupado = agrupado.sort_values("taxa_letalidade", ascending=False).head(10)

fig_letalidade = px.bar(
    agrupado, x="taxa_letalidade", y="tipo_acidente",
    orientation="h", text="taxa_letalidade",
    color="taxa_letalidade", color_continuous_scale="Reds",
    height=480,
)
fig_letalidade.update_traces(texttemplate="%{text:.2f}%")
fig_letalidade.update_layout(
    title="Letalidade por Tipo de Acidente",
    xaxis_title="Taxa de Letalidade (%)", yaxis_title="",
    coloraxis_showscale=False,
    yaxis={"categoryorder": "total ascending"},
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(fig_causas, use_container_width=True)
with col2:
    st.plotly_chart(fig_letalidade, use_container_width=True)


# ── Heatmap ──────────────────────────────────────────────────────────────────
fig_heat, ax = plt.subplots(figsize=(12, 4))
fig_heat.patch.set_alpha(0)
ax.set_facecolor("none")
sns.heatmap(
    pivot_df, annot=True, fmt=".1f", cmap="Reds",
    linewidths=.5, cbar_kws={"label": "Taxa de Mortalidade (%)"},
    ax=ax,
)
ax.set_title("Taxa de Mortalidade (%) por Tipo de Veículo e Faixa Etária", fontsize=14, pad=16)
ax.set_xlabel("Faixa Etária")
ax.set_ylabel("Tipo de Veículo")


# ── Acidentes por horário ────────────────────────────────────────────────────
horario_df = df.copy()
horario_df["hora"] = pd.to_numeric(
    horario_df["horario"].astype(str).str[:2], errors="coerce"
)
horario_df = horario_df.dropna(subset=["hora"])

acidentes_hora = (
    horario_df.groupby("hora").size()
    .reset_index(name="total_acidentes")
    .sort_values("hora")
)

fig_hora = px.line(
    acidentes_hora, x="hora", y="total_acidentes",
    markers=True, height=420,
)
fig_hora.update_layout(
    title="Acidentes por Horário do Dia",
    xaxis_title="Hora do Dia", yaxis_title="Quantidade de Acidentes",
    xaxis_dtick=1,
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)



col1, col2 = st.columns(2)
with col1:
    st.pyplot(fig_heat)
with col2:
    st.plotly_chart(fig_hora, use_container_width=True)

# ── Mortes por tipo de acidente ──────────────────────────────────────────────
agrupado2 = (
    df.groupby("tipo_acidente")
    .agg(acidentes=("id", "count"), mortos=("mortos", "sum"))
    .reset_index()
    .sort_values("mortos", ascending=False)
)
top9m = agrupado2.head(9)
outros_m = pd.DataFrame({
    "tipo_acidente": ["Outros"],
    "acidentes": [agrupado2.iloc[9:]["acidentes"].sum()],
    "mortos": [agrupado2.iloc[9:]["mortos"].sum()],
})
agrupado2 = pd.concat([top9m, outros_m], ignore_index=True)

fig_mortes = px.bar(
    agrupado2, x="mortos", y="tipo_acidente",
    orientation="h", text="mortos",
    color="mortos", color_continuous_scale="Reds",
    height=480,
)
fig_mortes.update_layout(
    title="Tipo de Acidente × Mortes",
    xaxis_title="Quantidade de Mortes", yaxis_title="",
    coloraxis_showscale=False,
    yaxis={"categoryorder": "total ascending"},
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)
st.plotly_chart(fig_mortes, use_container_width=True)