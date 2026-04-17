"""
Frontend Streamlit — DB_DFImóveis
Tabelas + Gráficos dos imóveis raspados do DFImóveis.com.br
"""
import os
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ─── Configuração ───────────────────────────────────────────────────────────
API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="DB_DFImóveis",
    page_icon="🏠",
    layout="wide",
)

st.title("🏠 DB_DFImóveis — Painel de Imóveis do DF")
st.caption("Dados coletados via webscraping do site DFImóveis.com.br")


# ─── Funções de chamada ao backend ──────────────────────────────────────────
@st.cache_data(ttl=300)
def buscar_imoveis(params: dict) -> pd.DataFrame:
    try:
        resp = requests.get(f"{API_URL}/imoveis", params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if not data:
            return pd.DataFrame()
        rows = []
        for d in data:
            rows.append({
                "ID": d["id"],
                "Endereço": d.get("endereco", ""),
                "Bairro": d.get("bairro", ""),
                "Cidade": d.get("cidade", ""),
                "Preço (R$)": d.get("preco"),
                "Tamanho (m²)": d.get("tamanho_m2"),
                "Quartos": d.get("quartos"),
                "Suítes": d.get("suites"),
                "Vagas": d.get("vagas"),
                "Tipo Operação": d["tipo_operacao"]["nome_operacao"],
                "Tipo Imóvel": d["tipo_imovel"]["nome_tipo_imovel"],
                "Imobiliária": d["imobiliaria"]["nome_imobiliaria"] if d.get("imobiliaria") else "",
                "Link": d.get("link", ""),
                "Data Coleta": d.get("data_coleta", ""),
            })
        return pd.DataFrame(rows)
    except Exception as e:
        st.error(f"Erro ao buscar imóveis: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=300)
def buscar_resumo() -> dict:
    try:
        resp = requests.get(f"{API_URL}/imoveis/resumo", timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        st.error(f"Erro ao buscar resumo: {e}")
        return {}


def executar_scraping(params: dict) -> dict:
    try:
        resp = requests.post(f"{API_URL}/scraping/run", json=params, timeout=300)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"mensagem": f"Erro: {e}", "registros_coletados": 0, "registros_salvos": 0, "erros": 0}


# ─── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Filtros de Consulta")

    tipo_operacao = st.selectbox("Tipo de Operação", ["", "ALUGUEL", "VENDA"])
    tipo_imovel = st.selectbox(
        "Tipo de Imóvel",
        ["", "APARTAMENTO", "CASA", "KITNET", "STUDIO", "COBERTURA", "SOBRADO"],
    )
    bairro = st.text_input("Bairro (opcional)")
    preco_min = st.number_input("Preço mínimo (R$)", min_value=0, value=0, step=500)
    preco_max = st.number_input(
        "Preço máximo (R$)", min_value=0, value=0, step=500,
        help="0 = sem limite",
    )
    quartos_min = st.number_input("Quartos (mínimo)", min_value=0, value=0, step=1)
    limit = st.slider("Máx. registros", 10, 500, 100, 10)

    st.divider()
    st.header("🤖 Executar Scraping")
    sc_operacao = st.selectbox("Operação", ["ALUGUEL", "VENDA"], key="sc_op")
    sc_imovel = st.selectbox("Tipo Imóvel", ["APARTAMENTO", "CASA"], key="sc_im")
    sc_cidade = st.text_input("Cidade", value="PLANO PILOTO", key="sc_cid")
    sc_bairro = st.text_input("Bairro (vazio = todos)", key="sc_bairro")

    if st.button("▶️ Iniciar Scraping", type="primary"):
        with st.spinner("Rodando scraping... isso pode levar alguns minutos."):
            res = executar_scraping({
                "tipo_operacao": sc_operacao,
                "tipo_imovel": sc_imovel,
                "estado": "DF",
                "cidade": sc_cidade,
                "bairro": sc_bairro,
            })
        st.success(res.get("mensagem", "Concluído"))
        st.metric("Coletados", res.get("registros_coletados", 0))
        st.metric("Salvos", res.get("registros_salvos", 0))
        if res.get("erros", 0):
            st.warning(f"Erros: {res['erros']}")
        st.cache_data.clear()


# ─── Parâmetros de consulta ──────────────────────────────────────────────────
params = {"limit": limit, "offset": 0}
if tipo_operacao:
    params["tipo_operacao"] = tipo_operacao
if tipo_imovel:
    params["tipo_imovel"] = tipo_imovel
if bairro:
    params["bairro"] = bairro
if preco_min > 0:
    params["preco_min"] = preco_min
if preco_max > 0:
    params["preco_max"] = preco_max
if quartos_min > 0:
    params["quartos_min"] = quartos_min


# ─── KPIs ────────────────────────────────────────────────────────────────────
resumo = buscar_resumo()
if resumo:
    st.subheader("📊 Resumo Geral")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total de Imóveis", resumo.get("total_registros", 0))
    c2.metric(
        "Preço Médio",
        f"R$ {resumo.get('preco_medio', 0):,.0f}" if resumo.get("preco_medio") else "—",
    )
    c3.metric(
        "Preço Mínimo",
        f"R$ {resumo.get('preco_minimo', 0):,.0f}" if resumo.get("preco_minimo") else "—",
    )
    c4.metric(
        "Preço Máximo",
        f"R$ {resumo.get('preco_maximo', 0):,.0f}" if resumo.get("preco_maximo") else "—",
    )
    c5.metric(
        "Média m²",
        f"{resumo.get('media_m2', 0):.1f} m²" if resumo.get("media_m2") else "—",
    )

st.divider()

# ─── Tabela de Imóveis ───────────────────────────────────────────────────────
st.subheader("📋 Tabela de Imóveis")
df = buscar_imoveis(params)

if df.empty:
    st.info("Nenhum imóvel encontrado com os filtros selecionados.")
else:
    st.caption(f"{len(df)} registros encontrados")

    # Formata colunas numéricas
    df_exib = df.copy()
    df_exib["Preço (R$)"] = df_exib["Preço (R$)"].apply(
        lambda x: f"R$ {x:,.2f}" if pd.notna(x) else "—"
    )
    df_exib["Tamanho (m²)"] = df_exib["Tamanho (m²)"].apply(
        lambda x: f"{x:.0f} m²" if pd.notna(x) else "—"
    )

    colunas_exib = [
        "ID", "Tipo Operação", "Tipo Imóvel", "Bairro", "Cidade",
        "Preço (R$)", "Tamanho (m²)", "Quartos", "Suítes", "Vagas",
        "Imobiliária", "Data Coleta",
    ]
    st.dataframe(
        df_exib[colunas_exib],
        use_container_width=True,
        hide_index=True,
    )

    # Download CSV
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Baixar CSV",
        data=csv,
        file_name="dfimoveis_dados.csv",
        mime="text/csv",
    )

st.divider()

# ─── Gráficos ────────────────────────────────────────────────────────────────
if not df.empty and resumo:
    st.subheader("📈 Gráficos")

    col1, col2 = st.columns(2)

    # Distribuição de preços
    with col1:
        df_preco = df.dropna(subset=["Preço (R$)"])
        # Reconverte se necessário
        df_num = df.copy()
        if df_num["Preço (R$)"].dtype == object:
            df_num["Preço (R$)"] = pd.to_numeric(
                df_num["Preço (R$)"].str.replace(r"[R$\s,]", "", regex=True).str.replace(".", "", regex=False),
                errors="coerce",
            )
        fig = px.histogram(
            df_num.dropna(subset=["Preço (R$)"]),
            x="Preço (R$)",
            nbins=30,
            title="Distribuição de Preços",
            color_discrete_sequence=["#1f77b4"],
        )
        fig.update_layout(xaxis_title="Preço (R$)", yaxis_title="Quantidade")
        st.plotly_chart(fig, use_container_width=True)

    # Imóveis por tipo de operação
    with col2:
        por_op = resumo.get("por_tipo_operacao", {})
        if por_op:
            fig2 = px.pie(
                values=list(por_op.values()),
                names=list(por_op.keys()),
                title="Imóveis por Tipo de Operação",
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)

    # Top bairros por quantidade
    with col3:
        por_bairro = resumo.get("por_bairro", {})
        if por_bairro:
            df_bairro = pd.DataFrame(
                list(por_bairro.items()), columns=["Bairro", "Quantidade"]
            ).sort_values("Quantidade", ascending=True)
            fig3 = px.bar(
                df_bairro,
                x="Quantidade",
                y="Bairro",
                orientation="h",
                title="Top 10 Bairros por Quantidade de Imóveis",
                color="Quantidade",
                color_continuous_scale="Blues",
            )
            st.plotly_chart(fig3, use_container_width=True)

    # Preço médio por número de quartos
    with col4:
        df_num2 = df.copy()
        if df_num2["Preço (R$)"].dtype == object:
            df_num2["Preço (R$)"] = pd.to_numeric(
                df_num2["Preço (R$)"].str.replace(r"[R$\s,]", "", regex=True),
                errors="coerce",
            )
        df_qtos = (
            df_num2.dropna(subset=["Preço (R$)", "Quartos"])
            .groupby("Quartos")["Preço (R$)"]
            .mean()
            .reset_index()
            .rename(columns={"Preço (R$)": "Preço Médio (R$)"})
        )
        if not df_qtos.empty:
            fig4 = px.bar(
                df_qtos,
                x="Quartos",
                y="Preço Médio (R$)",
                title="Preço Médio por Nº de Quartos",
                color="Preço Médio (R$)",
                color_continuous_scale="Oranges",
                text_auto=".2s",
            )
            st.plotly_chart(fig4, use_container_width=True)

    # Scatter: Preço x Tamanho (m²)
    st.subheader("💡 Preço vs Tamanho (m²)")
    df_scatter = df.copy()
    if df_scatter["Preço (R$)"].dtype == object:
        df_scatter["Preço (R$)"] = pd.to_numeric(
            df_scatter["Preço (R$)"].str.replace(r"[R$\s,]", "", regex=True),
            errors="coerce",
        )
    if df_scatter["Tamanho (m²)"].dtype == object:
        df_scatter["Tamanho (m²)"] = pd.to_numeric(
            df_scatter["Tamanho (m²)"].str.replace(r"[m²\s]", "", regex=True),
            errors="coerce",
        )
    df_scatter = df_scatter.dropna(subset=["Preço (R$)", "Tamanho (m²)"])
    if not df_scatter.empty:
        fig5 = px.scatter(
            df_scatter,
            x="Tamanho (m²)",
            y="Preço (R$)",
            color="Tipo Imóvel",
            hover_data=["Bairro", "Quartos"],
            title="Relação entre Tamanho e Preço",
            trendline="ols",
        )
        st.plotly_chart(fig5, use_container_width=True)

st.caption("Desenvolvido como projeto acadêmico — Projetos II · 2026")
