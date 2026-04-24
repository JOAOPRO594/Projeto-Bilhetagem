import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Configuração da página - deve ser a primeira linha do streamlit
st.set_page_config(page_title="Painel de Bilhetagem CPTM", page_icon="🚆", layout="wide", initial_sidebar_state="expanded")

# CSS customizado para aparência moderna
st.markdown("""
    <style>
    .kpi-card {
        background-color: #1f2633;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        margin-bottom: 20px;
        border-left: 5px solid #00E676; /* Verde moderno */
    }
    .kpi-title {
        font-size: 1.1rem;
        color: #a0aec0;
        margin-bottom: 5px;
        font-weight: 500;
    }
    .kpi-value {
        font-size: 2.2rem;
        color: #ffffff;
        font-weight: 700;
        letter-spacing: 1px;
    }
    /* Estilização da sidebar */
    [data-testid="stSidebar"] {
        background-color: #2b1216; /* Fundo escuro com tom avermelhado CPTM */
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    df = pd.read_excel('Dados_Bilhetagem.xlsx')
    # Garantir que a data está em formato datetime
    df['DT_DATA'] = pd.to_datetime(df['DT_DATA'])
    # Adicionar colunas para análises mais profundas
    df['Mes_Ano'] = df['DT_DATA'].dt.to_period('M').astype(str)
    df['Dia_Semana'] = df['DT_DATA'].dt.day_name()
    return df

with st.spinner('Construindo as visões com os dados de bilhetagem...'):
    df = load_data()

# -----------------
# MENU LATERAL E FILTROS
# -----------------
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/8144/8144674.png", width=100) # Ícone de trem
st.sidebar.title("CPTM | Bilhetagem")
st.sidebar.markdown("**Companhia Paulista de Trens Metropolitanos**")
pagina = st.sidebar.radio("Selecione a página:", ["📊 Visão Geral", "🔍 Análise Detalhada"])

st.sidebar.markdown("---")
st.sidebar.header("Filtros Globais")

# Filtros de Data
min_date = df['DT_DATA'].min().date()
max_date = df['DT_DATA'].max().date()
start_date, end_date = st.sidebar.date_input("Período de Análise:", [min_date, max_date], min_value=min_date, max_value=max_date)

# Filtro de Linha
linhas_disponiveis = sorted(df['LINHA'].dropna().unique().tolist())
linhas_selecionadas = st.sidebar.multiselect("Selecione as Linhas:", options=linhas_disponiveis, default=linhas_disponiveis)

# Filtro Tipo de Embarque
tipos_embarque_disponiveis = df['TIPO_EMBARQUE'].dropna().unique().tolist()
tipos_selecionados = st.sidebar.multiselect("Tipo de Embarque:", options=tipos_embarque_disponiveis, default=tipos_embarque_disponiveis)

# Filtro Tipo de Dia
tipos_dia_disponiveis = df['TIPO_DIA'].dropna().unique().tolist()
tipos_dia_selecionados = st.sidebar.multiselect("Perfil de Dia:", options=tipos_dia_disponiveis, default=tipos_dia_disponiveis)

# Aplicação dos Filtros Máscara
mask = (
    (df['DT_DATA'].dt.date >= start_date) & 
    (df['DT_DATA'].dt.date <= end_date) & 
    (df['LINHA'].isin(linhas_selecionadas)) &
    (df['TIPO_EMBARQUE'].isin(tipos_selecionados)) &
    (df['TIPO_DIA'].isin(tipos_dia_selecionados))
)
df_filtered = df[mask]

# -----------------
# PÁGINA 1: VISÃO GERAL
# -----------------
if pagina == "📊 Visão Geral":
    st.title("🚆 Painel de Bilhetagem CPTM - Visão Geral")
    st.markdown("Resumo executivo do movimento nas linhas e dias operacionais.")
    
    if df_filtered.empty:
        st.warning("Nenhum dado encontrado para os filtros selecionados.")
    else:
        # Seção de KPIs
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        
        total_movimento = df_filtered['TOTAL_MOVIMENTO'].sum()
        dias_distintos = df_filtered['DT_DATA'].nunique()
        media_diaria = total_movimento / dias_distintos if dias_distintos > 0 else 0
        
        linha_top = df_filtered.groupby('LINHA')['TOTAL_MOVIMENTO'].sum().idxmax()
        
        dia_pico_movimento = df_filtered.groupby('DT_DATA')['TOTAL_MOVIMENTO'].sum().max()
        dia_pico_data = df_filtered.groupby('DT_DATA')['TOTAL_MOVIMENTO'].sum().idxmax()
        dia_pico_fmt = pd.to_datetime(dia_pico_data).strftime('%d/%m/%Y')
        
        with kpi1:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Total de Movimentações</div><div class="kpi-value">{total_movimento:,.0f}</div></div>', unsafe_allow_html=True)
        with kpi2:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Média Diária</div><div class="kpi-value">{media_diaria:,.0f}</div></div>', unsafe_allow_html=True)
        with kpi3:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Linha Mais Movimentada</div><div class="kpi-value" style="font-size: 1.4rem;">{linha_top}</div></div>', unsafe_allow_html=True)
        with kpi4:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Pico Diário ({dia_pico_fmt})</div><div class="kpi-value">{dia_pico_movimento:,.0f}</div></div>', unsafe_allow_html=True)

        # Seção de Gráficos Principais
        col1, col2 = st.columns([2, 1]) # Proporção: Gráfico de linha mais largo que o de barra
        
        with col1:
            # Gráfico de Evolução Temporal
            df_evolucao = df_filtered.groupby('DT_DATA')['TOTAL_MOVIMENTO'].sum().reset_index()
            fig_linha = px.area(df_evolucao, x='DT_DATA', y='TOTAL_MOVIMENTO', 
                                title='Evolução do Volume de Passageiros no Tempo', 
                                template='plotly_dark',
                                color_discrete_sequence=['#00E676'])
            fig_linha.update_layout(xaxis_title="Data", yaxis_title="Total de Movimento")
            st.plotly_chart(fig_linha, use_container_width=True)
            
        with col2:
            # Gráfico Movimento por Linha (Top 10 para n poluir)
            df_linha_mov = df_filtered.groupby('LINHA')['TOTAL_MOVIMENTO'].sum().reset_index().sort_values('TOTAL_MOVIMENTO', ascending=False).head(10)
            df_linha_mov = df_linha_mov.sort_values('TOTAL_MOVIMENTO', ascending=True) # Para ficar maior em cima no gráfico de barras horizontal
            fig_barra = px.bar(df_linha_mov, x='TOTAL_MOVIMENTO', y='LINHA', 
                               orientation='h', 
                               title='Top 10 Linhas por Movimento', 
                               text='TOTAL_MOVIMENTO', 
                               template='plotly_dark',
                               color_discrete_sequence=['#1E88E5'])
            fig_barra.update_traces(texttemplate='%{text:.2s}', textposition='outside')
            st.plotly_chart(fig_barra, use_container_width=True)

# -----------------
# PÁGINA 2: ANÁLISE DETALHADA
# -----------------
elif pagina == "🔍 Análise Detalhada":
    st.title("🔍 Análise Detalhada e Distribuição")
    st.markdown("Aprofundamento nos perfis de embarque e visualização granular da base de dados.")
    
    if df_filtered.empty:
        st.warning("Nenhum dado encontrado para os filtros selecionados.")
    else:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Gráfico de Rosca - Tipo de Embarque
            df_embarque = df_filtered.groupby('TIPO_EMBARQUE')['TOTAL_MOVIMENTO'].sum().reset_index()
            fig_rosca = px.pie(df_embarque, values='TOTAL_MOVIMENTO', names='TIPO_EMBARQUE', 
                               hole=0.45, 
                               title='Divisão por Tipo de Embarque', 
                               template='plotly_dark', 
                               color_discrete_sequence=px.colors.qualitative.Pastel)
            fig_rosca.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_rosca, use_container_width=True)
            
        with col2:
            # Gráfico de Barras - Movimento por Tipo de Dia
            df_tipo_dia = df_filtered.groupby('TIPO_DIA')['TOTAL_MOVIMENTO'].sum().reset_index().sort_values('TOTAL_MOVIMENTO', ascending=False)
            fig_bar_dia = px.bar(df_tipo_dia, x='TIPO_DIA', y='TOTAL_MOVIMENTO', 
                                 title='Volume por Perfil de Dia', 
                                 text='TOTAL_MOVIMENTO', 
                                 template='plotly_dark', 
                                 color='TIPO_DIA', 
                                 color_discrete_sequence=px.colors.qualitative.Set2)
            fig_bar_dia.update_traces(texttemplate='%{text:.2s}', textposition='outside')
            st.plotly_chart(fig_bar_dia, use_container_width=True)
            
        with col3:
            # Gráfico de Barras - Movimento por Dia da Semana
            df_dia_semana = df_filtered.groupby('Dia_Semana')['TOTAL_MOVIMENTO'].sum().reset_index()
            # Ordenar os dias da semana corretamente
            dias_ordem = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            df_dia_semana['Dia_Semana'] = pd.Categorical(df_dia_semana['Dia_Semana'], categories=dias_ordem, ordered=True)
            df_dia_semana = df_dia_semana.sort_values('Dia_Semana')
            
            fig_semana = px.bar(df_dia_semana, x='Dia_Semana', y='TOTAL_MOVIMENTO', 
                                title='Acumulado por Dia da Semana', 
                                template='plotly_dark',
                                color_discrete_sequence=['#FFB300'])
            st.plotly_chart(fig_semana, use_container_width=True)

        st.markdown("---")
        st.subheader("📋 Tabela Analítica (Dados Filtrados Brutos)")
        
        # Renderizando a tabela formatada
        st.dataframe(df_filtered.style.format({'TOTAL_MOVIMENTO': '{:,.0f}'}), use_container_width=True, height=350)
