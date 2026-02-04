"""
SLOTTY - Application Web Interactive Yield Management
Avec graphiques, calculs en temps réel et Analyse IA
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import io

# ============================================================
# PROTECTION PAR MOT DE PASSE
# ============================================================

def check_password():
    """Gère l'authentification par mot de passe."""
    try:
        correct_password = st.secrets.get("password", "slotty2024")
    except:
        correct_password = "slotty2024"
    
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    if not st.session_state.authenticated:
        st.markdown("""
        <style>
        .login-container {
            max-width: 400px;
            margin: 100px auto;
            padding: 40px;
            background-color: #f0f2f6;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        </style>
        """, unsafe_allow_html=True)
        
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.title("🔐 Slotty - Accès protégé")
        st.markdown("### Veuillez vous connecter")
        
        password = st.text_input(
            "Mot de passe :",
            type="password",
            placeholder="Entrez votre mot de passe",
            key="password_input"
        )
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            login_button = st.button("🔓 Se connecter", use_container_width=True)
        
        if login_button:
            if password == correct_password:
                st.session_state.authenticated = True
                st.success("✅ Connexion réussie !")
                st.rerun()
            else:
                st.error("❌ Mot de passe incorrect")
        
        with st.expander("ℹ️ Informations de connexion"):
            st.info("""
            **Mot de passe par défaut (local) :** `slotty2024`
            
            Pour changer le mot de passe sur Streamlit Cloud :
            1. Va dans Settings de ton app
            2. Secrets → Ajoute `password = "ton_nouveau_mdp"`
            """)
        
        st.markdown('</div>', unsafe_allow_html=True)
        st.stop()
    
    return True

check_password()

# ============================================================
# CONSTANTES
# ============================================================
TAUX_ULTRA_PROMO = 15
JOUEURS_PAR_TERRAIN = 4
SEMAINES_PAR_MOIS = 4.33
JOURS_ORDRE_FR = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
JOURS_ORDRE_EN = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

JOURS_EN_TO_FR = {
    'Monday': 'Lundi', 'Tuesday': 'Mardi', 'Wednesday': 'Mercredi',
    'Thursday': 'Jeudi', 'Friday': 'Vendredi', 'Saturday': 'Samedi', 'Sunday': 'Dimanche'
}

# ============================================================
# FONCTIONS UTILITAIRES
# ============================================================

def detecter_et_convertir_jours(df, colonne_jour='jour_semaine'):
    """Détecte la langue des jours (FR/EN) et convertit en français si nécessaire."""
    premier_jour = df[colonne_jour].iloc[0]
    
    if premier_jour in JOURS_ORDRE_EN:
        langue = 'EN'
        df = df.copy()
        df[colonne_jour] = df[colonne_jour].map(JOURS_EN_TO_FR)
    elif premier_jour in JOURS_ORDRE_FR:
        langue = 'FR'
    else:
        premier_jour_title = premier_jour.capitalize()
        if premier_jour_title in JOURS_ORDRE_EN:
            langue = 'EN'
            df = df.copy()
            df[colonne_jour] = df[colonne_jour].str.capitalize().map(JOURS_EN_TO_FR)
        elif premier_jour_title in JOURS_ORDRE_FR:
            langue = 'FR'
            df = df.copy()
            df[colonne_jour] = df[colonne_jour].str.capitalize()
        else:
            langue = 'UNKNOWN'
    
    return df, langue


def create_heatmap(pivot_data, title, colorscale, hover_text=None, text_suffix="%", 
                   zmin=0, zmax=100, colorbar_title="Valeur", show_text=True):
    """Crée un heatmap Plotly standardisé."""
    pivot_display = pivot_data.fillna(0)
    
    if show_text:
        text_display = []
        for i in range(len(pivot_data.index)):
            row_text = []
            for j in range(len(pivot_data.columns)):
                val = pivot_data.iloc[i, j]
                if pd.notna(val) and val > 0:
                    row_text.append(f"{val:.0f}")
                else:
                    row_text.append("")
            text_display.append(row_text)
    else:
        text_display = None
    
    if hover_text is None:
        hover_text = []
        for i in range(len(pivot_data.index)):
            row_hover = []
            for j in range(len(pivot_data.columns)):
                val = pivot_data.iloc[i, j]
                if pd.notna(val) and val > 0:
                    row_hover.append(
                        f"{pivot_data.index[i]}<br>"
                        f"{pivot_data.columns[j]}<br>"
                        f"Valeur: {val:.1f}{text_suffix}"
                    )
                else:
                    row_hover.append("Pas de données")
            hover_text.append(row_hover)
    
    fig = go.Figure(data=go.Heatmap(
        z=pivot_display.values,
        x=pivot_data.columns,
        y=pivot_data.index,
        colorscale=colorscale,
        text=text_display,
        texttemplate=f'%{{text}}{text_suffix}' if show_text else None,
        textfont={"size": 10, "color": "white"},
        hovertext=hover_text,
        hoverinfo='text',
        colorbar=dict(title=colorbar_title),
        zmin=zmin,
        zmax=zmax,
        showscale=True
    ))
    
    fig.update_layout(
        title=title,
        height=500,
        xaxis_title="Heure",
        yaxis_title="Jour",
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    return fig


# Configuration de la page
st.set_page_config(
    page_title="Slotty - Yield Management",
    page_icon="🎾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personnalisé
st.markdown("""
    <style>
    .main { padding: 0rem 1rem; }
    .stMetric { background-color: #f0f2f6; padding: 10px; border-radius: 5px; }
    </style>
    """, unsafe_allow_html=True)

# Titre
st.title("🎾 Slotty - Yield Management Interactif")
st.markdown("---")

# Sidebar - Paramètres
st.sidebar.header("⚙️ Paramètres")

# Upload fichier
uploaded_file = st.sidebar.file_uploader("📁 Charger fichier CSV", type=['csv'])

if uploaded_file is not None:
    # Charger les données
    df = pd.read_csv(uploaded_file)
    
    # Ajouter colonnes nécessaires
    df['date'] = pd.to_datetime(df['date'])
    df['jour_semaine'] = df['date'].dt.day_name()
    df['jour_semaine_num'] = df['date'].dt.dayofweek
    df['semaine'] = df['date'].dt.isocalendar().week
    
    # Conversion automatique des jours
    df, langue_detectee = detecter_et_convertir_jours(df, 'jour_semaine')
    
    st.sidebar.success(f"✅ Fichier chargé : {len(df)} lignes")
    if langue_detectee == 'EN':
        st.sidebar.info("🌐 Jours convertis de l'anglais vers le français")
    elif langue_detectee == 'FR':
        st.sidebar.info("🇫🇷 Jours détectés en français")
    
    # Paramètres de pricing
    st.sidebar.markdown("### 🎯 Paramètres de Pricing")
    
    seuil_remplissage = st.sidebar.slider(
        "Seuil de remplissage pour promo (%)",
        min_value=0, max_value=100, value=40, step=5,
        help="Créneaux avec < X% de remplissage auront des prix promo"
    )
    
    prix_plancher = st.sidebar.slider(
        "Prix plancher (€/joueur)",
        min_value=3.0, max_value=12.0, value=6.0, step=0.5,
        help="Prix minimum en promotion"
    )
    
    st.sidebar.markdown("---")
    
    # Info sur les données
    st.sidebar.markdown("### 📊 Informations")
    st.sidebar.metric("Terrains", df['terrain'].nunique())
    st.sidebar.metric("Période", f"{df['date'].min().date()} au {df['date'].max().date()}")
    st.sidebar.metric("Taux de remplissage global", f"{(df['statut']=='réservé').sum() / len(df) * 100:.1f}%")
    
    # Fonction de calcul du prix dynamique
    def get_prix_dynamique(taux, prix_base):
        """Calcule le prix dynamique selon le taux de remplissage."""
        if taux >= seuil_remplissage:
            return prix_base
        if taux <= TAUX_ULTRA_PROMO:
            return prix_plancher
        if seuil_remplissage <= TAUX_ULTRA_PROMO:
            return prix_plancher
        ratio = (taux - TAUX_ULTRA_PROMO) / (seuil_remplissage - TAUX_ULTRA_PROMO)
        return prix_plancher + (prix_base - prix_plancher) * ratio
    
    # Calcul du taux de remplissage par créneau
    remplissage = df.groupby(['jour_semaine', 'heure_debut']).agg({
        'statut': lambda x: (x == 'réservé').sum() / len(x) * 100,
        'prix_par_joueur': 'first'
    }).reset_index()
    remplissage.columns = ['jour', 'heure', 'taux', 'prix_base']
    
    # Calcul des prix dynamiques
    remplissage['prix_dynamique'] = remplissage.apply(
        lambda row: get_prix_dynamique(row['taux'], row['prix_base']), axis=1
    )
    remplissage['reduction'] = ((remplissage['prix_base'] - remplissage['prix_dynamique']) / 
                                remplissage['prix_base'] * 100)
    
    # Créneaux éligibles aux promos
    creneaux_promo = remplissage[remplissage['taux'] < seuil_remplissage].copy()
    
    if len(remplissage) == 0:
        st.error("❌ Impossible de calculer les taux de remplissage")
        st.info("Vérifiez que votre CSV contient les colonnes requises")
        st.stop()
    
    # ============================================================
    # ONGLETS
    # ============================================================
    
    tab_reco, tab_ia, tab0, tab1, tab2, tab3, tab_prix, tab4 = st.tabs([
        "🎯 Recommandations",
        "🤖 Analyse IA",
        "🏟️ Terrains", 
        "📊 Vue d'ensemble", 
        "💰 Revenues", 
        "📅 Impact Yield", 
        "💵 Grille Prix",
        "📈 Détails"
    ])
    
    # ============================================================
    # TAB RECOMMANDATIONS
    # ============================================================
    with tab_reco:
        st.header("🎯 Recommandations de Pricing")
        st.markdown("### Aide à la décision pour optimiser vos revenus")
        
        # Initialiser les validations
        if 'prix_valides' not in st.session_state:
            st.session_state.prix_valides = {}
        
        # Préparer les données pour le heatmap
        df_heatmap = remplissage.copy()
        df_heatmap['intensite_promo'] = df_heatmap['reduction'].clip(0, 100)
        
        pivot_prix = df_heatmap.pivot(index='jour', columns='heure', values='prix_dynamique')
        pivot_prix = pivot_prix.reindex(JOURS_ORDRE_FR)
        
        pivot_taux = df_heatmap.pivot(index='jour', columns='heure', values='taux')
        pivot_taux = pivot_taux.reindex(JOURS_ORDRE_FR)
        
        pivot_reduction = df_heatmap.pivot(index='jour', columns='heure', values='reduction')
        pivot_reduction = pivot_reduction.reindex(JOURS_ORDRE_FR)
        
        pivot_intensite = df_heatmap.pivot(index='jour', columns='heure', values='intensite_promo')
        pivot_intensite = pivot_intensite.reindex(JOURS_ORDRE_FR)
        
        # Créer matrices pour le heatmap
        z_colors = []
        text_display = []
        hover_text = []
        
        for i in range(len(pivot_prix.index)):
            row_colors = []
            row_text = []
            row_hover = []
            for j in range(len(pivot_prix.columns)):
                prix = pivot_prix.iloc[i, j]
                taux = pivot_taux.iloc[i, j]
                reduction = pivot_reduction.iloc[i, j]
                intensite = pivot_intensite.iloc[i, j]
                jour = pivot_prix.index[i]
                heure = pivot_prix.columns[j]
                
                if pd.notna(prix):
                    row_colors.append(intensite)
                    if (jour, heure) in st.session_state.prix_valides:
                        row_text.append(f"{prix:.1f}€ ✓")
                    else:
                        row_text.append(f"{prix:.1f}€")
                    
                    promo_text = f"🎯 PROMO -{reduction:.0f}%" if reduction > 10 else "Prix normal"
                    row_hover.append(
                        f"<b>{jour} - {heure}</b><br>"
                        f"Prix proposé: {prix:.1f}€<br>"
                        f"Taux actuel: {taux:.0f}%<br>"
                        f"{promo_text}"
                    )
                else:
                    row_colors.append(-1)
                    row_text.append("")
                    row_hover.append("Pas de données")
            
            z_colors.append(row_colors)
            text_display.append(row_text)
            hover_text.append(row_hover)
        
        # Créer le heatmap
        fig_heatmap_prix = go.Figure(data=go.Heatmap(
            z=z_colors,
            x=pivot_prix.columns,
            y=pivot_prix.index,
            colorscale=[
                [0, '#4CAF50'], [0.2, '#FFF59D'], [0.4, '#FFB74D'],
                [0.6, '#FF8A65'], [0.8, '#EF5350'], [1, '#C62828']
            ],
            text=text_display,
            texttemplate='%{text}',
            textfont={"size": 10, "color": "white", "family": "Arial Black"},
            hovertext=hover_text,
            hoverinfo='text',
            colorbar=dict(
                title="Réduction",
                tickmode='array',
                tickvals=[0, 20, 40, 60, 80, 100],
                ticktext=['0%', '-20%', '-40%', '-60%', '-80%', '-100%']
            ),
            zmin=0, zmax=100
        ))
        
        fig_heatmap_prix.update_layout(
            title="Grille de prix - Vert = Normal | Rouge = Promo",
            xaxis_title="Heure de début",
            yaxis_title="Jour de la semaine",
            height=600
        )
        
        st.plotly_chart(fig_heatmap_prix, use_container_width=True, key="heatmap_prix_reco")
        
        # Interface de validation rapide
        st.markdown("---")
        st.markdown("### ✏️ Validation rapide")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            jour_sel = st.selectbox("Jour", JOURS_ORDRE_FR, key="jour_sel")
        
        with col2:
            heures_dispo = pivot_prix.columns[pivot_prix.loc[jour_sel].notna()].tolist()
            heure_sel = st.selectbox("Heure", heures_dispo, key="heure_sel") if heures_dispo else None
        
        with col3:
            if heure_sel:
                if (jour_sel, heure_sel) not in st.session_state.prix_valides:
                    if st.button("✅ Valider", use_container_width=True, type="primary"):
                        idx_j = pivot_prix.index.get_loc(jour_sel)
                        idx_h = pivot_prix.columns.get_loc(heure_sel)
                        st.session_state.prix_valides[(jour_sel, heure_sel)] = pivot_prix.iloc[idx_j, idx_h]
                        st.rerun()
                else:
                    if st.button("🗑️ Annuler", use_container_width=True):
                        del st.session_state.prix_valides[(jour_sel, heure_sel)]
                        st.rerun()
        
        # Afficher détails créneau
        if heure_sel:
            idx_j = pivot_prix.index.get_loc(jour_sel)
            idx_h = pivot_prix.columns.get_loc(heure_sel)
            
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Prix proposé", f"{pivot_prix.iloc[idx_j, idx_h]:.1f}€")
            with c2:
                st.metric("Taux actuel", f"{pivot_taux.iloc[idx_j, idx_h]:.0f}%")
            with c3:
                st.metric("Réduction", f"-{pivot_reduction.iloc[idx_j, idx_h]:.0f}%")
            with c4:
                if (jour_sel, heure_sel) in st.session_state.prix_valides:
                    st.success("✓ Validé")
                else:
                    st.info("À valider")
        
        # Actions groupées
        st.markdown("---")
        c1, c2, c3 = st.columns(3)
        
        with c1:
            if st.button("✅ Valider toutes les promos", use_container_width=True):
                nb = 0
                for i in range(len(pivot_prix.index)):
                    for j in range(len(pivot_prix.columns)):
                        if pd.notna(pivot_reduction.iloc[i, j]) and pivot_reduction.iloc[i, j] >= 20:
                            jour = pivot_prix.index[i]
                            heure = pivot_prix.columns[j]
                            st.session_state.prix_valides[(jour, heure)] = pivot_prix.iloc[i, j]
                            nb += 1
                st.success(f"✅ {nb} promos validées !")
                st.rerun()
        
        with c2:
            if st.button("✅ Valider tous les créneaux", use_container_width=True):
                nb = 0
                for i in range(len(pivot_prix.index)):
                    for j in range(len(pivot_prix.columns)):
                        if pd.notna(pivot_prix.iloc[i, j]):
                            jour = pivot_prix.index[i]
                            heure = pivot_prix.columns[j]
                            st.session_state.prix_valides[(jour, heure)] = pivot_prix.iloc[i, j]
                            nb += 1
                st.success(f"✅ {nb} créneaux validés !")
                st.rerun()
        
        with c3:
            if st.button("🔄 Réinitialiser", use_container_width=True):
                st.session_state.prix_valides = {}
                st.rerun()
        
        # Résumé
        nb_valides = len(st.session_state.prix_valides)
        nb_total = pivot_prix.notna().sum().sum()
        nb_promos = (pivot_reduction >= 20).sum().sum()
        
        if nb_valides > 0:
            st.success(f"📊 **{nb_valides} prix validé(s)** sur {nb_total} créneaux | {nb_promos} promos disponibles")
        else:
            st.info(f"📊 **{nb_promos} créneaux en promo** sur {nb_total} créneaux analysés")
        
        st.markdown("---")
        
        # Graphique revenus
        st.subheader("💰 Revenus actuels vs potentiel")
        
        ca_actuel = df[df['statut'] == 'réservé'].groupby('terrain').agg({
            'prix_par_joueur': lambda x: (x * JOUEURS_PAR_TERRAIN).sum()
        }).reset_index()
        ca_actuel.columns = ['terrain', 'ca_actuel']
        
        df_ca_pot = df.merge(
            remplissage[['jour', 'heure', 'taux', 'prix_dynamique']],
            left_on=['jour_semaine', 'heure_debut'],
            right_on=['jour', 'heure'],
            how='left'
        )
        
        df_ca_pot['ca_potentiel_ajout'] = df_ca_pot.apply(
            lambda r: r['prix_dynamique'] * JOUEURS_PAR_TERRAIN * 0.35 
            if r['statut'] == 'libre' and r['taux'] < seuil_remplissage else 0,
            axis=1
        )
        
        ca_pot = df_ca_pot.groupby('terrain').agg({'ca_potentiel_ajout': 'sum'}).reset_index()
        ca_pot.columns = ['terrain', 'ca_ajout']
        
        ca_comp = ca_actuel.merge(ca_pot, on='terrain')
        ca_comp['ca_potentiel_total'] = ca_comp['ca_actuel'] + ca_comp['ca_ajout']
        ca_comp['gain_pct'] = (ca_comp['ca_ajout'] / ca_comp['ca_actuel'] * 100).round(1)
        ca_comp = ca_comp.sort_values('ca_actuel', ascending=False)
        
        fig_rev = go.Figure()
        fig_rev.add_trace(go.Bar(
            x=['Terrain ' + str(t) for t in ca_comp['terrain']],
            y=ca_comp['ca_actuel'],
            name='CA actuel',
            marker=dict(color='#2196F3'),
            text=ca_comp['ca_actuel'].apply(lambda x: f"{x:,.0f}€"),
            textposition='inside'
        ))
        fig_rev.add_trace(go.Scatter(
            x=['Terrain ' + str(t) for t in ca_comp['terrain']],
            y=ca_comp['ca_potentiel_total'],
            name='CA potentiel',
            mode='lines+markers+text',
            line=dict(color='#4CAF50', width=3, dash='dot'),
            text=ca_comp.apply(lambda r: f"+{r['gain_pct']:.0f}%", axis=1),
            textposition='top center'
        ))
        fig_rev.update_layout(title="Revenus par terrain", height=450, showlegend=True)
        st.plotly_chart(fig_rev, use_container_width=True, key="rev_terrain")
        
        gain_total = ca_comp['ca_ajout'].sum()
        ca_total = ca_comp['ca_actuel'].sum()
        
        st.success(f"""
        ### 🎯 Résumé des opportunités
        **CA actuel :** {ca_total:,.0f}€ | **Gain potentiel :** +{gain_total:,.0f}€ ({gain_total/ca_total*100:.1f}%)
        """)
    
    # ============================================================
    # TAB IA : ANALYSE INTELLIGENTE
    # ============================================================
    with tab_ia:
        st.header("🤖 Analyse IA du Mois Précédent")
        st.markdown("### Analyse intelligente des taux d'occupation et recommandations de promos")
        
        # Import du module d'analyse IA
        try:
            from ai_analysis import (
                prepare_data_for_ai, 
                generate_ai_analysis, 
                display_ai_analysis,
                AI_AVAILABLE
            )
        except ImportError:
            AI_AVAILABLE = False
        
        if not AI_AVAILABLE:
            st.warning("""
            ⚠️ **Module IA non disponible**
            
            Pour activer l'analyse IA, vous devez :
            1. Installer le SDK Anthropic : `pip install anthropic`
            2. Configurer votre clé API dans les secrets Streamlit :
               - Localement : créer `.streamlit/secrets.toml` avec `ANTHROPIC_API_KEY = "votre-clé"`
               - Sur Streamlit Cloud : Settings → Secrets → Ajouter `ANTHROPIC_API_KEY`
            
            En attendant, vous pouvez utiliser les autres onglets pour analyser vos données.
            """)
            
            # Afficher quand même un aperçu des données
            st.markdown("---")
            st.subheader("📊 Aperçu des données (mode sans IA)")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Période", f"{df['date'].min().strftime('%d/%m')} - {df['date'].max().strftime('%d/%m/%Y')}")
            with col2:
                taux_global = (df['statut'] == 'réservé').sum() / len(df) * 100
                st.metric("Taux occupation", f"{taux_global:.1f}%")
            with col3:
                st.metric("Créneaux éligibles promo", len(creneaux_promo))
            with col4:
                red_moy = creneaux_promo['reduction'].mean() if len(creneaux_promo) > 0 else 0
                st.metric("Réduction moyenne", f"-{red_moy:.0f}%")
            
            # Top créneaux à cibler
            st.subheader("🎯 Top 10 créneaux à cibler en priorité")
            worst = remplissage.nsmallest(10, 'taux')[['jour', 'heure', 'taux', 'prix_dynamique', 'reduction']].copy()
            worst['taux'] = worst['taux'].round(1).astype(str) + '%'
            worst['reduction'] = '-' + worst['reduction'].round(0).astype(str) + '%'
            worst['prix_dynamique'] = worst['prix_dynamique'].round(1).astype(str) + '€'
            worst.columns = ['Jour', 'Heure', 'Taux', 'Prix promo', 'Réduction']
            st.dataframe(worst, use_container_width=True, hide_index=True)
            
        else:
            # Mode IA disponible
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Période", f"{df['date'].min().strftime('%d/%m')} - {df['date'].max().strftime('%d/%m/%Y')}")
            with col2:
                taux_global = (df['statut'] == 'réservé').sum() / len(df) * 100
                st.metric("Taux occupation global", f"{taux_global:.1f}%")
            with col3:
                st.metric("Créneaux éligibles promo", len(creneaux_promo))
            with col4:
                red_moy = creneaux_promo['reduction'].mean() if len(creneaux_promo) > 0 else 0
                st.metric("Réduction moyenne suggérée", f"-{red_moy:.0f}%")
            
            st.markdown("---")
            
            # Bouton pour lancer l'analyse
            col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
            
            with col_btn2:
                if st.button("🚀 Lancer l'analyse IA", use_container_width=True, type="primary"):
                    with st.spinner("🤖 Analyse en cours... (peut prendre 30-60 secondes)"):
                        ai_data = prepare_data_for_ai(
                            df=df,
                            remplissage=remplissage,
                            creneaux_promo=creneaux_promo,
                            seuil_remplissage=seuil_remplissage,
                            prix_plancher=prix_plancher
                        )
                        
                        analysis_result = generate_ai_analysis(ai_data)
                        
                        st.session_state.ai_analysis = analysis_result
                        st.session_state.ai_data = ai_data
                        st.rerun()
            
            # Afficher les résultats
            if 'ai_analysis' in st.session_state and st.session_state.ai_analysis:
                display_ai_analysis(st.session_state.ai_analysis, st.session_state.ai_data)
            else:
                st.info("👆 Cliquez sur le bouton ci-dessus pour lancer l'analyse IA")
                
                with st.expander("📋 Aperçu des données envoyées à l'IA"):
                    st.markdown("#### Créneaux avec faible occupation (candidats aux promos)")
                    worst = remplissage.nsmallest(10, 'taux')[['jour', 'heure', 'taux', 'prix_base', 'prix_dynamique', 'reduction']]
                    worst['taux'] = worst['taux'].round(1).astype(str) + '%'
                    worst['reduction'] = '-' + worst['reduction'].round(0).astype(str) + '%'
                    st.dataframe(worst, use_container_width=True, hide_index=True)
    
    # ============================================================
    # TAB TERRAINS
    # ============================================================
    with tab0:
        st.header("🏟️ Vue d'ensemble des terrains")
        
        col_f1, col_f2 = st.columns([1, 3])
        with col_f1:
            filtre = st.selectbox("Période", ["Tous", "Semaine (Lun-Ven)", "Weekend (Sam-Dim)"])
        
        if filtre == "Semaine (Lun-Ven)":
            df_f = df[df['jour_semaine_num'] < 5]
        elif filtre == "Weekend (Sam-Dim)":
            df_f = df[df['jour_semaine_num'] >= 5]
        else:
            df_f = df
        
        if len(df_f) == 0:
            df_f = df
        
        with col_f2:
            st.info(f"📊 {len(df_f):,} créneaux analysés")
        
        # Analyse par terrain
        analyse_t = df_f.groupby('terrain').agg({
            'statut': [('total', 'count'), ('reserves', lambda x: (x == 'réservé').sum())]
        })
        analyse_t.columns = ['total', 'reserves']
        analyse_t['taux'] = (analyse_t['reserves'] / analyse_t['total'] * 100).round(1)
        analyse_t = analyse_t.reset_index()
        
        # Métriques
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Terrains", len(analyse_t))
        with c2:
            st.metric("Taux moyen", f"{analyse_t['taux'].mean():.1f}%")
        with c3:
            st.metric("Créneaux vides", f"{(analyse_t['total'] - analyse_t['reserves']).sum():,}")
        with c4:
            ca = df_f[df_f['statut']=='réservé']['prix_par_joueur'].sum() * 4
            st.metric("CA total", f"{ca:,.0f}€")
        
        # Graphiques
        c1, c2 = st.columns(2)
        
        with c1:
            fig = go.Figure()
            colors = ['#F44336' if t < 40 else '#FF9800' if t < 60 else '#4CAF50' for t in analyse_t['taux']]
            fig.add_trace(go.Bar(
                x=analyse_t['terrain'].astype(str),
                y=analyse_t['taux'],
                marker_color=colors,
                text=analyse_t['taux'].astype(str) + '%',
                textposition='outside'
            ))
            fig.add_hline(y=seuil_remplissage, line_dash="dash", line_color="orange")
            fig.update_layout(title="Taux par terrain", height=400)
            st.plotly_chart(fig, use_container_width=True, key="taux_terrain")
        
        with c2:
            remplissage_th = df_f.groupby(['terrain', 'heure_debut']).agg({
                'statut': lambda x: (x == 'réservé').sum() / len(x) * 100
            }).reset_index()
            remplissage_th.columns = ['terrain', 'heure', 'taux']
            
            pivot_t = remplissage_th.pivot(index='terrain', columns='heure', values='taux')
            pivot_t.index = ['Terrain ' + str(i) for i in pivot_t.index]
            
            fig_ht = create_heatmap(pivot_t, "Remplissage par terrain et heure", 'RdYlGn_r')
            fig_ht.update_layout(height=400, yaxis_title="Terrain")
            st.plotly_chart(fig_ht, use_container_width=True, key="heatmap_th")
    
    # ============================================================
    # TAB VUE D'ENSEMBLE
    # ============================================================
    with tab1:
        st.header("📊 Vue d'ensemble")
        
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            st.metric("Créneaux vides éligibles", len(creneaux_promo))
        
        df_avec_taux = df.merge(
            remplissage[['jour', 'heure', 'taux']], 
            left_on=['jour_semaine', 'heure_debut'],
            right_on=['jour', 'heure'],
            how='left'
        )
        nb_vides_reels = len(df_avec_taux[
            (df_avec_taux['statut'] == 'libre') & 
            (df_avec_taux['taux'] < seuil_remplissage)
        ])
        
        with c2:
            st.metric("Créneaux RÉELS vides éligibles", f"{nb_vides_reels:,}")
        
        with c3:
            pm = creneaux_promo['prix_dynamique'].mean() if len(creneaux_promo) > 0 else 0
            st.metric("Prix moyen promo", f"{pm:.1f}€")
        
        with c4:
            nb_vides = len(df[df['statut']=='libre'])
            st.metric("Créneaux vides totaux", f"{nb_vides:,}")
        
        st.markdown("---")
        
        # Courbe de prix
        taux_range = np.arange(0, 100, 1)
        prix_theo = [get_prix_dynamique(t, 12.0) for t in taux_range]
        
        fig_prix = go.Figure()
        fig_prix.add_trace(go.Scatter(
            x=taux_range, y=prix_theo,
            mode='lines', name='Prix dynamique',
            fill='tozeroy', fillcolor='rgba(33, 150, 243, 0.1)'
        ))
        fig_prix.add_hline(y=12, line_dash="dash", line_color="green", annotation_text="Prix base")
        fig_prix.add_hline(y=prix_plancher, line_dash="dash", line_color="red", annotation_text="Prix plancher")
        fig_prix.add_vline(x=seuil_remplissage, line_dash="dot", line_color="orange")
        fig_prix.update_layout(title="Prix selon le taux de remplissage", height=400)
        st.plotly_chart(fig_prix, use_container_width=True, key="courbe_prix")
        
        # Distributions
        c1, c2 = st.columns(2)
        with c1:
            fig_dist = px.histogram(remplissage, x='taux', nbins=20, title="Distribution des taux")
            fig_dist.add_vline(x=seuil_remplissage, line_dash="dash", line_color="red")
            st.plotly_chart(fig_dist, use_container_width=True, key="dist_taux")
        
        with c2:
            if len(creneaux_promo) > 0:
                fig_prix = px.histogram(creneaux_promo, x='prix_dynamique', nbins=15, title="Distribution des prix promo")
                st.plotly_chart(fig_prix, use_container_width=True, key="dist_prix")
    
    # ============================================================
    # TAB REVENUES
    # ============================================================
    with tab2:
        st.header("💰 Potentiel de Revenues Additionnels")
        
        df_avec_taux = df.merge(
            remplissage[['jour', 'heure', 'taux', 'prix_dynamique']], 
            left_on=['jour_semaine', 'heure_debut'],
            right_on=['jour', 'heure'],
            how='left'
        )
        
        creneaux_vides_elig = df_avec_taux[
            (df_avec_taux['statut'] == 'libre') & 
            (df_avec_taux['taux'] < seuil_remplissage)
        ]
        
        nb_elig = len(creneaux_vides_elig)
        pm = creneaux_vides_elig['prix_dynamique'].mean() if nb_elig > 0 else prix_plancher
        
        scenarios = {'Conservateur': 0.20, 'Modéré': 0.35, 'Optimiste': 0.50}
        results = []
        nb_sem = df['semaine'].nunique()
        
        for nom, taux in scenarios.items():
            nb_vendus = int(nb_elig * taux)
            ca_tot = nb_vendus * pm * 4
            ca_mens = ca_tot / (nb_sem / 4.33)
            results.append({
                'Scénario': nom, 'Taux': f"{int(taux*100)}%",
                'Créneaux': nb_vendus, 'CA total': ca_tot, 'CA mensuel': ca_mens
            })
        
        df_res = pd.DataFrame(results)
        
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Créneaux vides éligibles", f"{nb_elig:,}")
        with c2:
            st.metric("Conservateur", f"{df_res.iloc[0]['CA mensuel']:,.0f}€/mois")
        with c3:
            st.metric("Modéré", f"{df_res.iloc[1]['CA mensuel']:,.0f}€/mois")
        with c4:
            st.metric("Optimiste", f"{df_res.iloc[2]['CA mensuel']:,.0f}€/mois")
        
        st.markdown("---")
        
        c1, c2 = st.columns(2)
        with c1:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df_res['Scénario'], y=df_res['CA mensuel'],
                marker_color=['#4CAF50', '#2196F3', '#FF9800'],
                text=df_res['CA mensuel'].apply(lambda x: f"{x:,.0f}€"),
                textposition='outside'
            ))
            fig.update_layout(title="CA Mensuel par Scénario", height=400)
            st.plotly_chart(fig, use_container_width=True, key="ca_scenario")
        
        with c2:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df_res['Scénario'], y=df_res['Créneaux'],
                marker_color=['#4CAF50', '#2196F3', '#FF9800'],
                text=df_res['Créneaux'],
                textposition='outside'
            ))
            fig.update_layout(title="Créneaux vendus", height=400)
            st.plotly_chart(fig, use_container_width=True, key="creneaux_scenario")
        
        st.info(f"""
        **Méthodologie :** {nb_elig:,} créneaux vides éligibles × prix moyen {pm:.1f}€ × 4 joueurs
        """)
    
    # ============================================================
    # TAB IMPACT YIELD
    # ============================================================
    with tab3:
        st.header("📅 Impact du Yield Management")
        
        c1, c2 = st.columns([1, 3])
        with c1:
            scenario = st.selectbox("Scénario", ["Conservateur (20%)", "Modéré (35%)", "Optimiste (50%)"], index=1)
        
        taux_map = {"Conservateur (20%)": 0.20, "Modéré (35%)": 0.35, "Optimiste (50%)": 0.50}
        taux_vente = taux_map[scenario]
        
        with c2:
            st.info(f"Avec {scenario}, on vend {int(taux_vente*100)}% des créneaux vides éligibles")
        
        # Préparer calendrier
        cal_data = []
        for _, row in remplissage.iterrows():
            taux_act = row['taux']
            if taux_act < seuil_remplissage:
                taux_add = (100 - taux_act) * taux_vente
                taux_fin = min(taux_act + taux_add, 100)
            else:
                taux_add = 0
                taux_fin = taux_act
            
            cal_data.append({
                'jour': row['jour'], 'heure': row['heure'],
                'taux_actuel': taux_act, 'taux_add': taux_add, 'taux_final': taux_fin
            })
        
        df_cal = pd.DataFrame(cal_data)
        
        # Heatmaps côte à côte
        c1, c2 = st.columns(2)
        
        with c1:
            st.subheader("🔴 Remplissage ACTUEL")
            pivot_act = df_cal.pivot(index='jour', columns='heure', values='taux_actuel')
            pivot_act = pivot_act.reindex(JOURS_ORDRE_FR)
            fig = create_heatmap(pivot_act, "", 'RdYlGn_r')
            fig.update_layout(height=450)
            st.plotly_chart(fig, use_container_width=True, key="heatmap_actuel")
        
        with c2:
            st.subheader("🟢 Remplissage AVEC PROMOS")
            pivot_fin = df_cal.pivot(index='jour', columns='heure', values='taux_final')
            pivot_fin = pivot_fin.reindex(JOURS_ORDRE_FR)
            fig = create_heatmap(pivot_fin, "", 'RdYlGn_r')
            fig.update_layout(height=450)
            st.plotly_chart(fig, use_container_width=True, key="heatmap_final")
        
        # Heatmap gain
        st.subheader("📈 GAIN de Remplissage")
        pivot_gain = pivot_fin - pivot_act
        fig = create_heatmap(pivot_gain.fillna(0), f"Points gagnés - {scenario}", 'RdYlGn', text_suffix=' pts', zmin=0, zmax=50)
        st.plotly_chart(fig, use_container_width=True, key="heatmap_gain")
        
        # Stats
        impactes = df_cal[df_cal['taux_add'] > 0]
        if len(impactes) > 0:
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.metric("Créneaux impactés", len(impactes))
            with c2:
                st.metric("Gain moyen", f"+{impactes['taux_add'].mean():.1f} pts")
            with c3:
                st.metric("Taux actuel moyen", f"{impactes['taux_actuel'].mean():.1f}%")
            with c4:
                st.metric("Taux final moyen", f"{impactes['taux_final'].mean():.1f}%")
    
    # ============================================================
    # TAB GRILLE PRIX
    # ============================================================
    with tab_prix:
        st.header("💵 Grille des Prix Dynamiques")
        
        remp_prix = remplissage.copy()
        
        pivot_p = remp_prix.pivot(index='jour', columns='heure', values='prix_dynamique')
        pivot_p = pivot_p.reindex(JOURS_ORDRE_FR)
        
        pivot_t = remp_prix.pivot(index='jour', columns='heure', values='taux')
        pivot_t = pivot_t.reindex(JOURS_ORDRE_FR)
        
        # Créer heatmap prix
        hover = []
        text = []
        for i in range(len(pivot_p.index)):
            h_row, t_row = [], []
            for j in range(len(pivot_p.columns)):
                prix = pivot_p.iloc[i, j]
                taux = pivot_t.iloc[i, j]
                if pd.notna(prix):
                    h_row.append(f"{pivot_p.index[i]}<br>{pivot_p.columns[j]}<br>Prix: {prix:.1f}€<br>Taux: {taux:.0f}%")
                    t_row.append(f"{prix:.1f}")
                else:
                    h_row.append("N/A")
                    t_row.append("")
            hover.append(h_row)
            text.append(t_row)
        
        fig = go.Figure(data=go.Heatmap(
            z=pivot_p.fillna(0).values,
            x=pivot_p.columns, y=pivot_p.index,
            colorscale='RdYlGn_r',
            text=text, texttemplate='%{text}€',
            textfont={"size": 11, "color": "white"},
            hovertext=hover, hoverinfo='text',
            colorbar=dict(title="Prix (€)"),
            zmin=prix_plancher, zmax=15
        ))
        fig.update_layout(title=f"Prix dynamiques (Seuil: {seuil_remplissage}% | Plancher: {prix_plancher}€)", height=600)
        st.plotly_chart(fig, use_container_width=True, key="grille_prix")
        
        # Stats
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(f"🔴 **{prix_plancher:.0f}-{prix_plancher+1:.0f}€** : Ultra promo")
        with c2:
            st.markdown(f"🟡 **{prix_plancher+3:.0f}-11€** : Promo modérée")
        with c3:
            st.markdown("🟢 **12€+** : Prix normal")
    
    # ============================================================
    # TAB DÉTAILS
    # ============================================================
    with tab4:
        st.header("📈 Analyse Détaillée")
        
        st.subheader("🔥 Top 10 créneaux avec plus forte réduction")
        top = creneaux_promo.nlargest(10, 'reduction')[['jour', 'heure', 'taux', 'prix_base', 'prix_dynamique', 'reduction']].copy()
        top['taux'] = top['taux'].round(1).astype(str) + '%'
        top['prix_base'] = top['prix_base'].astype(str) + '€'
        top['prix_dynamique'] = top['prix_dynamique'].round(1).astype(str) + '€'
        top['reduction'] = top['reduction'].round(0).astype(int).astype(str) + '%'
        st.dataframe(top, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        
        st.subheader("📊 Taux de remplissage par heure")
        remp_h = remplissage.groupby('heure')['taux'].mean().reset_index()
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=remp_h['heure'], y=remp_h['taux'],
            marker_color=['#F44336' if t < seuil_remplissage else '#4CAF50' for t in remp_h['taux']],
            text=remp_h['taux'].round(1).astype(str) + '%',
            textposition='outside'
        ))
        fig.add_hline(y=seuil_remplissage, line_dash="dash", line_color="orange")
        fig.update_layout(title="Taux moyen par heure", height=400)
        st.plotly_chart(fig, use_container_width=True, key="taux_heure")
        
        # Export
        st.markdown("---")
        st.subheader("💾 Export des données")
        
        c1, c2 = st.columns(2)
        with c1:
            csv = creneaux_promo.to_csv(index=False)
            st.download_button("📥 Grille de prix (CSV)", csv, f"prix_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")
        
        with c2:
            csv2 = df_res.to_csv(index=False) if 'df_res' in dir() else ""
            st.download_button("📥 Résultats revenues (CSV)", csv2, f"revenues_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")

else:
    # Page d'accueil
    st.info("👈 Chargez un fichier CSV dans la sidebar pour commencer")
    
    st.markdown("""
    ### 🎯 Comment utiliser cette application ?
    
    1. **Chargez votre fichier CSV** avec les colonnes :
       - `date`, `heure_debut`, `terrain`, `prix_par_joueur`, `statut`
    
    2. **Ajustez les paramètres** dans la sidebar
    
    3. **Explorez les résultats** dans les onglets :
       - 🎯 Recommandations : Aide à la décision
       - 🤖 **Analyse IA** : Analyse intelligente du mois
       - 🏟️ Terrains : Vue par terrain
       - 📊 Vue d'ensemble : Métriques globales
       - 💰 Revenues : Scénarios de CA
       - 📅 Impact Yield : Calendrier avant/après
       - 💵 Grille Prix : Prix dynamiques
       - 📈 Détails : Exports
    """)
    
    st.markdown("### 📄 Exemple de structure CSV :")
    ex = pd.DataFrame({
        'date': ['2025-07-01', '2025-07-01', '2025-07-01'],
        'heure_debut': ['09:00', '10:30', '12:00'],
        'terrain': [1, 1, 1],
        'prix_par_joueur': [12, 12, 12],
        'statut': ['libre', 'réservé', 'libre']
    })
    st.dataframe(ex, use_container_width=True, hide_index=True)
