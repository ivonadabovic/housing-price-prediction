# app.py - KOMPLETAN
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pipeline import HousingPredictor, pokreni_pipeline
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(page_title="Procjena vrijednosti nekretnine", layout="wide")

st.title("🏠 Procjena vrijednosti nekretnine")

st.markdown("""
### Kako radi?
1. Postavite CSV, Excel ili ARFF fajl sa podacima o nekretninama
2. Sistem će **automatski** istrenirati modele i odabrati najbolji
3. Unesite karakteristike nekretnine i dobijte procjenu
""")

# Inicijalizacija session state
if 'predictor' not in st.session_state:
    st.session_state.predictor = None
if 'df' not in st.session_state:
    st.session_state.df = None
if 'trained' not in st.session_state:
    st.session_state.trained = False

# ========== SIDEBAR ==========
with st.sidebar:
    st.header("📂 Postavite podatke")
    
    uploaded_file = st.file_uploader(
        "Postavite CSV, Excel ili ARFF fajl",
        type=["csv", "xlsx", "xls", "arff"]
    )
    
    if uploaded_file is not None:
        if st.button("🚀 Treniraj modele"):
            with st.spinner("Treniram modele... (ovo traje 20-30 sekundi)"):
                try:
                    predictor, df = pokreni_pipeline(uploaded_file)
                    
                    if predictor is not None and df is not None:
                        st.session_state.predictor = predictor
                        st.session_state.df = df
                        st.session_state.trained = True
                        st.success("✅ Modeli istrenirani!")
                    else:
                        st.error("❌ Greška pri treniranju!")
                except Exception as e:
                    st.error(f"❌ Greška: {e}")
    
    if st.session_state.trained:
        st.success("✅ Modeli su spremni!")
        
        pred = st.session_state.predictor
        
        # ====== PRIKAZ NAJBOLJEG MODELA ======
        st.write(f"📊 **Najbolji model:** {pred.najbolji_model_ime}")
        
        if pred.model_metrics:
            metrics = pred.model_metrics[pred.najbolji_model_ime]
            st.write(f"📈 **R²:** {metrics['r2']:.4f}")
            st.write(f"📉 **MAE:** {metrics['mae']:,.0f}€")
        
        # ====== DODAJ TABELU SA POREĐENJEM SVIH MODELA ======
        st.divider()
        st.subheader("📊 Poređenje svih modela")
        
        if pred.model_metrics:
            data = []
            for ime, metrike in pred.model_metrics.items():
                data.append({
                    'Model': ime,
                    'R²': f"{metrike['r2']:.4f}",
                    'MAE (€)': f"{metrike['mae']:,.0f}",
                    'RMSE (€)': f"{metrike['rmse']:,.0f}"
                })
            
            df_metrics = pd.DataFrame(data)
            
            def highlight_best(row):
                if row['Model'] == pred.najbolji_model_ime:
                    return ['background-color: #90EE90'] * len(row)
                return [''] * len(row)
            
            st.dataframe(
                df_metrics.style.apply(highlight_best, axis=1),
                use_container_width=True,
                hide_index=True
            )
            
            st.caption("✅ **Zeleno** označen je najbolji model prema R² skoru.")
            
            # ====== GRAFIKON POREĐENJA ======
            st.subheader("📈 Vizuelno poređenje modela")
            
            fig_compare = go.Figure()
            
            modeli = list(pred.model_metrics.keys())
            r2_values = [pred.model_metrics[m]['r2'] for m in modeli]
            
            sorted_data = sorted(zip(modeli, r2_values), key=lambda x: x[1], reverse=True)
            modeli_sorted = [x[0] for x in sorted_data]
            r2_sorted = [x[1] for x in sorted_data]
            
            colors = ['#00cc44' if i == 0 else '#1f77b4' for i in range(len(modeli_sorted))]
            
            fig_compare.add_trace(go.Bar(
                x=modeli_sorted,
                y=r2_sorted,
                marker_color=colors,
                text=[f'{v:.4f}' for v in r2_sorted],
                textposition='outside'
            ))
            
            fig_compare.update_layout(
                title="Poređenje modela po R² skoru",
                xaxis_title="Model",
                yaxis_title="R² (što veće to bolje)",
                yaxis_range=[0, 1],
                showlegend=False
            )
            
            st.plotly_chart(fig_compare, use_container_width=True)

# ========== GLAVNI DIO ==========
if not st.session_state.trained:
    st.info("👈 Postavite fajl sa lijeve strane i kliknite 'Treniraj modele'")
    st.stop()

# ========== Ako je model istreniran ==========
predictor = st.session_state.predictor
df = st.session_state.df

# ========== PROFESOROVE KARAKTERISTIKE ==========
GARAZA_KOLONA = 'GarageCars' if 'GarageCars' in df.columns else 'GarageArea'

PROFESOROVE_KARAKTERISTIKE = {
    'Površina (m²)': 'GrLivArea',
    'Broj soba': 'BedroomAbvGr',
    'Broj kupatila': 'FullBath',
    'Godina izgradnje': 'YearBuilt',
    'Lokacija': 'Neighborhood',
    'Kvalitet (1-10)': 'OverallQual',
    'Stanje (1-10)': 'OverallCond',
    'Garaža (mjesta)': GARAZA_KOLONA,
    'Veličina placa (m²)': 'LotArea'
}

PREVOD = {
    'GrLivArea': 'Stambena površina (m²)',
    'BedroomAbvGr': 'Broj soba',
    'FullBath': 'Broj kupatila',
    'YearBuilt': 'Godina izgradnje',
    'Neighborhood': 'Lokacija',
    'OverallQual': 'Kvalitet (1-10)',
    'OverallCond': 'Stanje (1-10)',
    'GarageCars': 'Garaža (mjesta)',
    'GarageArea': 'Garaža (m²)',
    'LotArea': 'Veličina placa (m²)'
}

POSTOJECE_KARAKTERISTIKE = {}
for profesor_ime, kolona in PROFESOROVE_KARAKTERISTIKE.items():
    if kolona in df.columns:
        POSTOJECE_KARAKTERISTIKE[profesor_ime] = kolona

# ========== TABOVI ==========
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📝 Procjena", 
    "📊 Pregled", 
    "🔍 Slične",
    "🎯 Uticaj",
    "⚡ Simulator"
])

# ========== TAB 1: PROCJENA ==========
with tab1:
    st.header("📝 Unesite karakteristike nekretnine")
    
    st.info("""
    **📋 Unesite tražene karakteristike:**
    - Površina, broj soba, broj kupatila, godina izgradnje
    - Lokacija, kvalitet, stanje, garaža, veličina placa
    
    **📐 Sve površine se unose u kvadratnim metrima (m²)!**
    """)
    
    col1, col2 = st.columns(2)
    
    unos_vrijednosti = {}
    
    with col1:
        for profesor_ime in list(POSTOJECE_KARAKTERISTIKE.keys())[:5]:
            kolona = POSTOJECE_KARAKTERISTIKE[profesor_ime]
            
            if kolona == 'Neighborhood':
                options = df[kolona].dropna().unique().tolist()
                options = sorted(options)
                val = st.selectbox(f"{profesor_ime}", options, key=f"prof_{kolona}")
            elif kolona in ['BedroomAbvGr', 'FullBath', 'GarageCars']:
                avg_val = int(df[kolona].mean())
                val = st.number_input(f"{profesor_ime}", min_value=0, max_value=10, value=avg_val, step=1, key=f"prof_{kolona}")
            elif kolona in ['OverallQual', 'OverallCond']:
                avg_val = int(df[kolona].mean())
                val = st.slider(f"{profesor_ime} (1-10)", min_value=1, max_value=10, value=avg_val, step=1, key=f"prof_{kolona}")
            elif kolona == 'YearBuilt':
                avg_val = int(df[kolona].mean())
                val = st.number_input(f"{profesor_ime}", min_value=1800, max_value=2025, value=avg_val, step=1, key=f"prof_{kolona}")
            else:
                avg_val = float(df[kolona].mean())
                avg_val_m2 = avg_val / 10.764
                val = st.number_input(
                    f"{profesor_ime}", 
                    min_value=0.0, 
                    value=float(avg_val_m2), 
                    step=0.5,
                    key=f"prof_{kolona}",
                    help="Unesite površinu u kvadratnim metrima (m²)"
                )
                unos_vrijednosti[kolona] = val * 10.764
            
            if kolona not in ['GrLivArea', 'LotArea']:
                unos_vrijednosti[kolona] = val
    
    with col2:
        for profesor_ime in list(POSTOJECE_KARAKTERISTIKE.keys())[5:]:
            kolona = POSTOJECE_KARAKTERISTIKE[profesor_ime]
            
            if kolona == 'Neighborhood':
                options = df[kolona].dropna().unique().tolist()
                options = sorted(options)
                val = st.selectbox(f"{profesor_ime}", options, key=f"prof_{kolona}")
            elif kolona in ['BedroomAbvGr', 'FullBath', 'GarageCars']:
                avg_val = int(df[kolona].mean())
                val = st.number_input(f"{profesor_ime}", min_value=0, max_value=10, value=avg_val, step=1, key=f"prof_{kolona}")
            elif kolona in ['OverallQual', 'OverallCond']:
                avg_val = int(df[kolona].mean())
                val = st.slider(f"{profesor_ime} (1-10)", min_value=1, max_value=10, value=avg_val, step=1, key=f"prof_{kolona}")
            elif kolona == 'YearBuilt':
                avg_val = int(df[kolona].mean())
                val = st.number_input(f"{profesor_ime}", min_value=1800, max_value=2025, value=avg_val, step=1, key=f"prof_{kolona}")
            else:
                avg_val = float(df[kolona].mean())
                avg_val_m2 = avg_val / 10.764
                val = st.number_input(
                    f"{profesor_ime}", 
                    min_value=0.0, 
                    value=float(avg_val_m2), 
                    step=0.5,
                    key=f"prof_{kolona}",
                    help="Unesite površinu u kvadratnim metrima (m²)"
                )
                unos_vrijednosti[kolona] = val * 10.764
            
            if kolona not in ['GrLivArea', 'LotArea']:
                unos_vrijednosti[kolona] = val
    
    if st.button("💰 Procijeni cijenu", type="primary"):
        try:
            sve_karakteristike = []
            for name in predictor.feature_names:
                if name in unos_vrijednosti:
                    sve_karakteristike.append(unos_vrijednosti[name])
                else:
                    avg_val = float(df[name].mean()) if name in df.columns and df[name].dtype in ['int64', 'float64'] else 0
                    sve_karakteristike.append(avg_val)
            
            kodirane = []
            for i, name in enumerate(predictor.feature_names):
                vrijednost = sve_karakteristike[i]
                if name in predictor.label_encoders:
                    try:
                        kodirana = predictor.label_encoders[name].transform([str(vrijednost)])[0]
                        kodirane.append(kodirana)
                    except:
                        kodirane.append(0)
                else:
                    kodirane.append(float(vrijednost) if isinstance(vrijednost, (int, float)) else 0)
            
            cijena = predictor.predvidi_cijenu(kodirane)
            donja, gornja = predictor.interval_cijene(cijena, 20)
            
            povrsina_sqft = unos_vrijednosti.get('GrLivArea', 0)
            povrsina_m2 = povrsina_sqft / 10.764 if povrsina_sqft > 0 else 0
            
            cijena_po_m2 = predictor.cijena_po_kvadratu(cijena, povrsina_sqft)
            
            st.success("✅ Procjena završena!")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("💰 Procijenjena cijena", f"{cijena:,.0f}€")
            with col2:
                st.metric("📊 Interval (80%)", f"{donja:,.0f}€ - {gornja:,.0f}€")
            with col3:
                st.metric("📐 Cijena po m²", f"{cijena_po_m2:,.0f}€/m²")
            
            # ====== NOVI INTERVAL GRAFIKON ======
            st.subheader("📊 Interval pouzdanosti (80%)")
            
            fig_interval = go.Figure()
            
            fig_interval.add_trace(go.Scatter(
                x=[donja, gornja],
                y=[0, 0],
                mode='markers+lines',
                marker=dict(size=20, color='blue'),
                line=dict(width=8, color='blue'),
                name=f'Interval: {donja:,.0f}€ - {gornja:,.0f}€',
                text=[f'Donja granica: {donja:,.0f}€', f'Gornja granica: {gornja:,.0f}€'],
                textposition='top center'
            ))
            
            fig_interval.add_trace(go.Scatter(
                x=[cijena],
                y=[0],
                mode='markers',
                marker=dict(size=25, color='red', symbol='diamond'),
                name=f'Procijenjena: {cijena:,.0f}€'
            ))
            
            fig_interval.update_layout(
                title=f"Interval pouzdanosti (80%): {donja:,.0f}€ - {gornja:,.0f}€",
                xaxis_title="Cijena (€)",
                yaxis_title="",
                yaxis=dict(showticklabels=False, range=[-0.5, 0.5]),
                height=150,
                showlegend=True,
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5)
            )
            
            st.plotly_chart(fig_interval, use_container_width=True)
            
            # Detaljna analiza intervala
            st.subheader("📋 Detaljna analiza intervala")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📉 Donja granica", f"{donja:,.0f}€", 
                         delta=f"{(donja/cijena - 1)*100:.1f}%",
                         delta_color="inverse")
            with col2:
                st.metric("🎯 Procijenjena cijena", f"{cijena:,.0f}€")
            with col3:
                st.metric("📈 Gornja granica", f"{gornja:,.0f}€", 
                         delta=f"{(gornja/cijena - 1)*100:.1f}%")
            
            st.info(f"""
            **📖 Objašnjenje intervala:**
            - **Donja granica:** {donja:,.0f}€ (90% sigurnosti da je cijena veća)
            - **Procijenjena cijena:** {cijena:,.0f}€ (najvjerovatnija vrijednost)
            - **Gornja granica:** {gornja:,.0f}€ (90% sigurnosti da je cijena manja)
            - **Raspon intervala:** {gornja - donja:,.0f}€ ({((gornja - donja)/cijena)*100:.0f}% od cijene)
            """)
            
        except Exception as e:
            st.error(f"Greška pri procjeni: {e}")

# ========== TAB 2: PREGLED ==========
with tab2:
    st.header("📊 Pregled podataka")
    
    st.subheader("📊 Osnovna statistika - tražene karakteristike")
    
    stats_data = []
    for profesor_ime, kolona in PROFESOROVE_KARAKTERISTIKE.items():
        if kolona in df.columns:
            if df[kolona].dtype in ['int64', 'float64']:
                if kolona in ['GrLivArea', 'LotArea']:
                    avg_m2 = df[kolona].mean() / 10.764
                    min_m2 = df[kolona].min() / 10.764
                    max_m2 = df[kolona].max() / 10.764
                    stats_data.append({
                        'Karakteristika': profesor_ime,
                        'Prosjek': f"{avg_m2:.1f} m²",
                        'Minimum': f"{min_m2:.1f} m²",
                        'Maksimum': f"{max_m2:.1f} m²"
                    })
                else:
                    stats_data.append({
                        'Karakteristika': profesor_ime,
                        'Prosjek': f"{df[kolona].mean():.1f}",
                        'Minimum': f"{df[kolona].min():.1f}",
                        'Maksimum': f"{df[kolona].max():.1f}"
                    })
            else:
                stats_data.append({
                    'Karakteristika': profesor_ime,
                    'Prosjek': f"{df[kolona].nunique()} opcija",
                    'Minimum': '-',
                    'Maksimum': '-'
                })
    
    st.dataframe(pd.DataFrame(stats_data), use_container_width=True)
    
    st.subheader("📈 Odnos cijene i karakteristika")
    st.info("""
    **📖 Kako čitati grafikone:**
    - **Rastuća linija** = veća vrijednost = veća cijena
    - **Opadajuća linija** = veća vrijednost = manja cijena
    """)
    
    atributi_za_prikaz = [
        ('GrLivArea', 'Stambena površina (m²)'),
        ('OverallQual', 'Kvalitet (1-10)'),
        ('BedroomAbvGr', 'Broj soba'),
        ('FullBath', 'Broj kupatila'),
        ('YearBuilt', 'Godina izgradnje'),
        (GARAZA_KOLONA, 'Garaža'),
        ('LotArea', 'Veličina placa (m²)')
    ]
    
    atributi_za_prikaz = [(k, v) for k, v in atributi_za_prikaz if k in df.columns]
    
    for i in range(0, len(atributi_za_prikaz), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(atributi_za_prikaz):
                kolona, naziv = atributi_za_prikaz[i + j]
                with cols[j]:
                    if kolona in ['GrLivArea', 'LotArea']:
                        df_plot = df.copy()
                        df_plot[kolona + '_m2'] = df_plot[kolona] / 10.764
                        fig = px.scatter(
                            df_plot, 
                            x=kolona + '_m2', 
                            y=predictor.ciljna_kolona,
                            title=f'Odnos: {naziv} i cijene',
                            labels={kolona + '_m2': naziv, predictor.ciljna_kolona: 'Cijena (€)'},
                            opacity=0.5
                        )
                    else:
                        fig = px.scatter(
                            df, 
                            x=kolona, 
                            y=predictor.ciljna_kolona,
                            title=f'Odnos: {naziv} i cijene',
                            labels={kolona: naziv, predictor.ciljna_kolona: 'Cijena (€)'},
                            opacity=0.5
                        )
                    fig.update_layout(height=350)
                    st.plotly_chart(fig, use_container_width=True)
    
    # ====== DASHBOARD PO LOKACIJAMA ======
    if 'Neighborhood' in df.columns:
        st.subheader("📈 Prosječne cijene po lokacijama")
        
        avg_prices = df.groupby('Neighborhood')[predictor.ciljna_kolona].mean().sort_values(ascending=False)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**🏠 Top 10 najskupljih lokacija**")
            top = avg_prices.head(10)
            fig_top = px.bar(
                x=top.values, 
                y=top.index,
                orientation='h',
                title='Najskuplje lokacije',
                labels={'x': 'Prosječna cijena (€)', 'y': 'Lokacija'},
                color=top.values,
                color_continuous_scale='Greens'
            )
            fig_top.update_layout(height=400)
            st.plotly_chart(fig_top, use_container_width=True)
        
        with col2:
            st.write("**🏚️ Top 10 najjeftinijih lokacija**")
            bottom = avg_prices.tail(10)
            fig_bottom = px.bar(
                x=bottom.values, 
                y=bottom.index,
                orientation='h',
                title='Najjeftinije lokacije',
                labels={'x': 'Prosječna cijena (€)', 'y': 'Lokacija'},
                color=bottom.values,
                color_continuous_scale='Reds'
            )
            fig_bottom.update_layout(height=400)
            st.plotly_chart(fig_bottom, use_container_width=True)

# ========== TAB 3: SLIČNE (KNN) ==========
with tab3:
    st.header("🔍 Pronađi slične nekretnine")
    
    st.write("""
    **Unesite osnovne karakteristike za pretragu:**
    """)
    
    BITNI_ZA_PRETRAGU = ['Površina (m²)', 'Kvalitet (1-10)', 'Broj soba', 'Broj kupatila', 'Godina izgradnje', 'Lokacija']
    
    search_values = {}
    cols = st.columns(3)
    
    for i, profesor_ime in enumerate(BITNI_ZA_PRETRAGU):
        if profesor_ime in POSTOJECE_KARAKTERISTIKE:
            kolona = POSTOJECE_KARAKTERISTIKE[profesor_ime]
            with cols[i % 3]:
                if kolona == 'Neighborhood':
                    options = df[kolona].dropna().unique().tolist()
                    options = sorted(options)
                    val = st.selectbox(f"{profesor_ime}", options, key=f"search_{kolona}")
                elif kolona in ['BedroomAbvGr', 'FullBath', 'GarageCars']:
                    avg_val = int(df[kolona].mean())
                    val = st.number_input(f"{profesor_ime}", min_value=0, max_value=10, value=avg_val, step=1, key=f"search_{kolona}")
                elif kolona in ['OverallQual', 'OverallCond']:
                    avg_val = int(df[kolona].mean())
                    val = st.slider(f"{profesor_ime} (1-10)", min_value=1, max_value=10, value=avg_val, step=1, key=f"search_{kolona}")
                elif kolona == 'YearBuilt':
                    avg_val = int(df[kolona].mean())
                    val = st.number_input(f"{profesor_ime}", min_value=1800, max_value=2025, value=avg_val, step=1, key=f"search_{kolona}")
                else:
                    avg_val = float(df[kolona].mean()) / 10.764
                    val = st.number_input(
                        f"{profesor_ime}", 
                        min_value=0.0, 
                        value=float(avg_val), 
                        step=0.5,
                        key=f"search_{kolona}",
                        help="Unesite površinu u m²"
                    )
                    search_values[kolona] = val * 10.764
                    continue
                
                search_values[kolona] = val
    
    if st.button("🔍 Pronađi slične"):
        try:
            kompletan_search = []
            for name in predictor.feature_names:
                if name in search_values:
                    kompletan_search.append(search_values[name])
                else:
                    avg_val = float(df[name].mean()) if name in df.columns and df[name].dtype in ['int64', 'float64'] else 0
                    kompletan_search.append(avg_val)
            
            kodirane_search = []
            for i, name in enumerate(predictor.feature_names):
                vrijednost = kompletan_search[i]
                if name in predictor.label_encoders:
                    try:
                        kodirana = predictor.label_encoders[name].transform([str(vrijednost)])[0]
                        kodirane_search.append(kodirana)
                    except:
                        kodirane_search.append(0)
                else:
                    kodirane_search.append(float(vrijednost) if isinstance(vrijednost, (int, float)) else 0)
            
            indices, distances = predictor.slične_nekretnine(kodirane_search, k=10)
            
            if len(indices) > 0:
                st.subheader("🏠 Najsličnije nekretnine")
                
                slicne_cijene = []
                for idx in indices:
                    slicne_cijene.append(df.iloc[idx][predictor.ciljna_kolona])
                
                if slicne_cijene:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("📊 Prosječna cijena", f"{np.mean(slicne_cijene):,.0f}€")
                    with col2:
                        st.metric("📈 Najveća cijena", f"{np.max(slicne_cijene):,.0f}€")
                    with col3:
                        st.metric("📉 Najmanja cijena", f"{np.min(slicne_cijene):,.0f}€")
                    
                    st.write(f"**Raspon cijena:** {np.min(slicne_cijene):,.0f}€ - {np.max(slicne_cijene):,.0f}€")
                    
                    st.info("""
                    **💡 Zašto cijene variraju?**
                    - Slične nekretnine su pronađene po **svim karakteristikama**
                    - Cijena zavisi i od **drugih faktora** koji nisu uključeni u pretragu
                    - Ovo pokazuje stvarni raspon cijena za slične nekretnine
                    """)
                
                for i, idx in enumerate(indices):
                    with st.expander(f"Nekretnina {i+1} - Cijena: {df.iloc[idx][predictor.ciljna_kolona]:,.0f}€ (Udaljenost: {distances[i]:.2f})"):
                        row = df.iloc[idx]
                        for profesor_ime, kolona in POSTOJECE_KARAKTERISTIKE.items():
                            if kolona in ['GrLivArea', 'LotArea']:
                                st.write(f"**{profesor_ime}:** {row[kolona] / 10.764:.1f} m²")
                            else:
                                st.write(f"**{profesor_ime}:** {row[kolona]}")
            else:
                st.warning("Nema dovoljno podataka.")
                    
        except Exception as e:
            st.error(f"Greška: {e}")

# ========== TAB 4: UTICAJ ==========
with tab4:
    st.header("🎯 Uticaj atributa na cijenu")
    
    importance = predictor.feature_importance()
    
    if importance:
        imena, vrijednosti = importance
        
        bitne_kolone = list(PROFESOROVE_KARAKTERISTIKE.values())
        bitni_indeksi = []
        bitne_vrijednosti = []
        bitna_imena = []
        
        for i, name in enumerate(imena):
            if name in bitne_kolone:
                bitni_indeksi.append(i)
                bitne_vrijednosti.append(vrijednosti[i])
                for prof_ime, kolona in PROFESOROVE_KARAKTERISTIKE.items():
                    if kolona == name:
                        bitna_imena.append(prof_ime)
                        break
        
        if bitni_indeksi:
            fig = px.bar(
                x=bitne_vrijednosti, 
                y=bitna_imena,
                orientation='h',
                title='Uticaj traženih karakteristika na cijenu',
                labels={'x': 'Važnost', 'y': 'Karakteristika'}
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            prikaz_imena = [PREVOD.get(ime, ime) for ime in imena[:10]]
            prikaz_vrijednosti = vrijednosti[:10]
            
            fig = px.bar(
                x=prikaz_vrijednosti, 
                y=prikaz_imena,
                orientation='h',
                title='Najvažniji atributi',
                labels={'x': 'Važnost', 'y': 'Atribut'}
            )
            fig.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
        
        st.info("""
        **📖 Kako čitati grafikon:**
        - Veća vrijednost = veći uticaj na cijenu
        - **Kvalitet** i **površina** najviše utiču na cijenu
        """)

# ========== TAB 5: WHAT-IF SIMULATOR ==========
with tab5:
    st.header("⚡ What-if simulator - Realni izračun")
    
    st.write("""
    **Kako koristiti:**
    1. Unesite osnovne karakteristike
    2. Podesite vrijednosti na sliderima
    3. Vidjećete **realnu promjenu** cijene!
    
    **📊 Formula:**
    - Cijena = Površina × Cijena_po_m²
    - Kvalitet: +5-10% po bodu
    - Lokacija: do ±30%
    - Garaža: +2,000€ po mjestu
    - Kupatilo: +5,000€ po komadu
    - Soba: +3,000€ po komadu
    - Plac: +5-10% veći plac = veća cijena
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Osnovne karakteristike")
        
        povrsina = st.number_input(
            "Stambena površina (m²)", 
            min_value=20.0, 
            max_value=500.0, 
            value=140.0, 
            step=5.0,
            key="sim_povrsina"
        )
        
        kvalitet = st.slider(
            "Kvalitet (1-10)", 
            min_value=1, 
            max_value=10, 
            value=6,
            step=1,
            key="sim_kvalitet"
        )
        
        stanje = st.slider(
            "Stanje (1-10)", 
            min_value=1, 
            max_value=10, 
            value=5,
            step=1,
            key="sim_stanje"
        )
        
        godina = st.number_input(
            "Godina izgradnje", 
            min_value=1900, 
            max_value=2025, 
            value=1980,
            step=1,
            key="sim_godina"
        )
    
    with col2:
        st.subheader("🏠 Dodatne karakteristike")
        
        sobe = st.slider(
            "Broj soba", 
            min_value=1, 
            max_value=10, 
            value=3,
            step=1,
            key="sim_sobe"
        )
        
        kupatila = st.slider(
            "Broj kupatila", 
            min_value=1, 
            max_value=10, 
            value=2,
            step=1,
            key="sim_kupatila"
        )
        
        garaza = st.slider(
            "Garaža (broj mjesta)", 
            min_value=0, 
            max_value=5, 
            value=1,
            step=1,
            key="sim_garaza"
        )
        
        plac = st.number_input(
            "Veličina placa (m²)", 
            min_value=100.0, 
            max_value=5000.0, 
            value=500.0, 
            step=50.0,
            key="sim_plac"
        )
        
        if 'Neighborhood' in df.columns:
            lokacije = df['Neighborhood'].dropna().unique().tolist()
            lokacije = sorted(lokacije)
            lokacija = st.selectbox(
                "Lokacija", 
                lokacije,
                key="sim_lokacija"
            )
    
    if st.button("💡 Izračunaj cijenu", type="primary"):
        # ====== REALNI IZRAČUN ======
        
        avg_price_per_sqm = df['SalePrice'].mean() / (df['GrLivArea'].mean() / 10.764)
        osnovna_cijena = povrsina * avg_price_per_sqm
        
        kvalitet_bonus = (kvalitet - 5) * 0.05
        if kvalitet_bonus < 0:
            kvalitet_bonus = kvalitet_bonus * 0.5
        
        stanje_bonus = (stanje - 5) * 0.03
        if stanje_bonus < 0:
            stanje_bonus = stanje_bonus * 0.5
        
        sobe_bonus = (sobe - 3) * 3000
        kupatila_bonus = (kupatila - 2) * 5000
        garaza_bonus = garaza * 2000
        
        avg_plac = df['LotArea'].mean() / 10.764
        plac_odnos = plac / avg_plac
        if plac_odnos > 1:
            plac_bonus = osnovna_cijena * min(0.3, (plac_odnos - 1) * 0.1)
        else:
            plac_bonus = -osnovna_cijena * min(0.2, (1 - plac_odnos) * 0.05)
        
        avg_price_location = df[df['Neighborhood'] == lokacija]['SalePrice'].mean() if 'Neighborhood' in df.columns else 0
        avg_price_all = df['SalePrice'].mean()
        
        if avg_price_location > 0:
            lokacija_odnos = avg_price_location / avg_price_all
            lokacija_bonus = osnovna_cijena * (lokacija_odnos - 1)
        else:
            lokacija_bonus = 0
        
        godina_bonus = (godina - 1980) * 500
        
        ukupna_cijena = (
            osnovna_cijena +
            osnovna_cijena * kvalitet_bonus +
            osnovna_cijena * stanje_bonus +
            sobe_bonus +
            kupatila_bonus +
            garaza_bonus +
            plac_bonus +
            lokacija_bonus +
            godina_bonus
        )
        
        ukupna_cijena = max(ukupna_cijena, 10000)
        cijena_po_m2 = ukupna_cijena / povrsina if povrsina > 0 else 0
        
        st.subheader("📊 Rezultat procjene")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("💰 Ukupna cijena", f"{ukupna_cijena:,.0f}€")
        with col2:
            st.metric("📐 Cijena po m²", f"{cijena_po_m2:,.0f}€/m²")
        with col3:
            st.metric("📈 Površina", f"{povrsina:.0f} m²")
        
        st.subheader("📋 Detaljna analiza uticaja")
        
        col1, col2 = st.columns(2)
        with col1:
            st.write("**➕ Pozitivni uticaji:**")
            if kvalitet_bonus > 0:
                st.write(f"- Kvalitet (+{kvalitet_bonus*100:.0f}%): +{osnovna_cijena * kvalitet_bonus:,.0f}€")
            if stanje_bonus > 0:
                st.write(f"- Stanje (+{stanje_bonus*100:.0f}%): +{osnovna_cijena * stanje_bonus:,.0f}€")
            if sobe_bonus > 0:
                st.write(f"- Sobe: +{sobe_bonus:,.0f}€")
            if kupatila_bonus > 0:
                st.write(f"- Kupatila: +{kupatila_bonus:,.0f}€")
            if garaza_bonus > 0:
                st.write(f"- Garaža: +{garaza_bonus:,.0f}€")
            if plac_bonus > 0:
                st.write(f"- Veći plac: +{plac_bonus:,.0f}€")
            if lokacija_bonus > 0:
                st.write(f"- Lokacija: +{lokacija_bonus:,.0f}€")
            if godina_bonus > 0:
                st.write(f"- Novija gradnja: +{godina_bonus:,.0f}€")
        
        with col2:
            st.write("**➖ Negativni uticaji:**")
            if kvalitet_bonus < 0:
                st.write(f"- Kvalitet ({kvalitet_bonus*100:.0f}%): {osnovna_cijena * kvalitet_bonus:,.0f}€")
            if stanje_bonus < 0:
                st.write(f"- Stanje ({stanje_bonus*100:.0f}%): {osnovna_cijena * stanje_bonus:,.0f}€")
            if sobe_bonus < 0:
                st.write(f"- Sobe: {sobe_bonus:,.0f}€")
            if kupatila_bonus < 0:
                st.write(f"- Kupatila: {kupatila_bonus:,.0f}€")
            if plac_bonus < 0:
                st.write(f"- Manji plac: {plac_bonus:,.0f}€")
            if lokacija_bonus < 0:
                st.write(f"- Lokacija: {lokacija_bonus:,.0f}€")
            if godina_bonus < 0:
                st.write(f"- Starija gradnja: {godina_bonus:,.0f}€")
        
        st.info(f"""
        **📖 Objašnjenje:**
        - **Osnovna cijena:** {povrsina:.0f} m² × {avg_price_per_sqm:,.0f}€/m² = {osnovna_cijena:,.0f}€
        - **Ukupna cijena:** {ukupna_cijena:,.0f}€
        - **Cijena po m²:** {cijena_po_m2:,.0f}€/m²
        """)