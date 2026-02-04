"""
Module d'analyse IA pour Slotty
Utilise l'API Claude pour analyser les taux d'occupation et recommander des promos
"""

import streamlit as st
import pandas as pd
import json
from datetime import datetime
from typing import Dict, Any, Optional

# Vérifier si le SDK Anthropic est disponible
try:
    import anthropic
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False


def get_anthropic_client() -> Optional[Any]:
    """
    Récupère le client Anthropic avec la clé API depuis les secrets.
    
    Returns:
        Client Anthropic ou None si non configuré
    """
    if not AI_AVAILABLE:
        return None
    
    try:
        api_key = st.secrets.get("ANTHROPIC_API_KEY")
        if not api_key:
            return None
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        return None


def prepare_data_for_ai(
    df: pd.DataFrame,
    remplissage: pd.DataFrame,
    creneaux_promo: pd.DataFrame,
    seuil_remplissage: float,
    prix_plancher: float
) -> Dict[str, Any]:
    """
    Prépare les données pour l'analyse IA.
    
    Args:
        df: DataFrame avec toutes les réservations
        remplissage: DataFrame avec les taux de remplissage par créneau
        creneaux_promo: DataFrame avec les créneaux éligibles aux promos
        seuil_remplissage: Seuil pour déclencher les promos (%)
        prix_plancher: Prix minimum en promo (€)
    
    Returns:
        Dictionnaire structuré pour l'IA
    """
    # Période analysée
    date_debut = df['date'].min()
    date_fin = df['date'].max()
    nb_jours = (date_fin - date_debut).days + 1
    nb_semaines = df['semaine'].nunique()
    
    # Métriques globales
    taux_global = (df['statut'] == 'réservé').sum() / len(df) * 100
    nb_terrains = df['terrain'].nunique()
    
    # Analyse par jour de la semaine
    jours_stats = []
    for jour in ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']:
        df_jour = remplissage[remplissage['jour'] == jour]
        if len(df_jour) > 0:
            jours_stats.append({
                'jour': jour,
                'taux_moyen': round(df_jour['taux'].mean(), 1),
                'nb_creneaux_promo': len(df_jour[df_jour['taux'] < seuil_remplissage]),
                'pire_creneau': df_jour.loc[df_jour['taux'].idxmin(), 'heure'] if len(df_jour) > 0 else None,
                'pire_taux': round(df_jour['taux'].min(), 1) if len(df_jour) > 0 else None
            })
    
    # Analyse par heure
    heures_stats = remplissage.groupby('heure').agg({
        'taux': ['mean', 'min', 'max']
    }).round(1)
    heures_stats.columns = ['taux_moyen', 'taux_min', 'taux_max']
    heures_stats = heures_stats.reset_index()
    
    heures_list = []
    for _, row in heures_stats.iterrows():
        heures_list.append({
            'heure': row['heure'],
            'taux_moyen': row['taux_moyen'],
            'taux_min': row['taux_min'],
            'taux_max': row['taux_max'],
            'eligible_promo': row['taux_moyen'] < seuil_remplissage
        })
    
    # Top 10 pires créneaux
    pires_creneaux = remplissage.nsmallest(10, 'taux')[
        ['jour', 'heure', 'taux', 'prix_base', 'prix_dynamique', 'reduction']
    ].to_dict('records')
    
    # Top 10 meilleurs créneaux
    meilleurs_creneaux = remplissage.nlargest(10, 'taux')[
        ['jour', 'heure', 'taux', 'prix_base']
    ].to_dict('records')
    
    # Analyse par terrain (si disponible)
    terrains_stats = df.groupby('terrain').agg({
        'statut': lambda x: (x == 'réservé').sum() / len(x) * 100
    }).round(1).reset_index()
    terrains_stats.columns = ['terrain', 'taux_remplissage']
    terrains_list = terrains_stats.to_dict('records')
    
    # Heures creuses vs heures pleines
    def est_heure_creuse(heure_str):
        try:
            heure = pd.to_datetime(heure_str, format='%H:%M').time()
            hc_matin = pd.to_datetime('09:00', format='%H:%M').time() <= heure < pd.to_datetime('12:00', format='%H:%M').time()
            hc_aprem = pd.to_datetime('13:30', format='%H:%M').time() <= heure < pd.to_datetime('17:00', format='%H:%M').time()
            return hc_matin or hc_aprem
        except:
            return False
    
    remplissage_copy = remplissage.copy()
    remplissage_copy['type_heure'] = remplissage_copy['heure'].apply(
        lambda h: 'HC' if est_heure_creuse(h) else 'HP'
    )
    
    hc_stats = remplissage_copy[remplissage_copy['type_heure'] == 'HC']['taux'].mean()
    hp_stats = remplissage_copy[remplissage_copy['type_heure'] == 'HP']['taux'].mean()
    
    # Construire le résumé
    return {
        'periode': {
            'debut': date_debut.strftime('%Y-%m-%d'),
            'fin': date_fin.strftime('%Y-%m-%d'),
            'nb_jours': nb_jours,
            'nb_semaines': nb_semaines
        },
        'parametres': {
            'seuil_remplissage': seuil_remplissage,
            'prix_plancher': prix_plancher,
            'prix_normal': 12.0
        },
        'metriques_globales': {
            'taux_occupation_global': round(taux_global, 1),
            'nb_terrains': nb_terrains,
            'nb_creneaux_total': len(df),
            'nb_creneaux_reserves': int((df['statut'] == 'réservé').sum()),
            'nb_creneaux_vides': int((df['statut'] == 'libre').sum()),
            'nb_creneaux_eligibles_promo': len(creneaux_promo),
            'taux_hc': round(hc_stats, 1) if pd.notna(hc_stats) else None,
            'taux_hp': round(hp_stats, 1) if pd.notna(hp_stats) else None
        },
        'analyse_jours': jours_stats,
        'analyse_heures': heures_list,
        'analyse_terrains': terrains_list,
        'pires_creneaux': pires_creneaux,
        'meilleurs_creneaux': meilleurs_creneaux,
        'reduction_moyenne_suggeree': round(creneaux_promo['reduction'].mean(), 1) if len(creneaux_promo) > 0 else 0
    }


def build_ai_prompt(data: Dict[str, Any]) -> str:
    """
    Construit le prompt pour l'analyse IA.
    
    Args:
        data: Données préparées par prepare_data_for_ai
    
    Returns:
        Prompt formaté pour Claude
    """
    prompt = f"""
Tu es un expert en yield management pour clubs de padel. Analyse ces données d'occupation du dernier mois et fournis des recommandations actionnables.

## DONNÉES À ANALYSER

### Période
- Du {data['periode']['debut']} au {data['periode']['fin']}
- {data['periode']['nb_jours']} jours ({data['periode']['nb_semaines']} semaines)

### Paramètres actuels
- Seuil promo : {data['parametres']['seuil_remplissage']}% (créneaux en dessous = éligibles promo)
- Prix normal : {data['parametres']['prix_normal']}€/joueur
- Prix plancher : {data['parametres']['prix_plancher']}€/joueur

### Métriques globales
- Taux d'occupation global : {data['metriques_globales']['taux_occupation_global']}%
- Nombre de terrains : {data['metriques_globales']['nb_terrains']}
- Créneaux réservés : {data['metriques_globales']['nb_creneaux_reserves']:,} / {data['metriques_globales']['nb_creneaux_total']:,}
- Créneaux vides : {data['metriques_globales']['nb_creneaux_vides']:,}
- Créneaux éligibles promo : {data['metriques_globales']['nb_creneaux_eligibles_promo']}
- Taux Heures Creuses (HC) : {data['metriques_globales']['taux_hc']}%
- Taux Heures Pleines (HP) : {data['metriques_globales']['taux_hp']}%

### Analyse par jour
{chr(10).join([f"- {j['jour']}: {j['taux_moyen']}% moyen, {j['nb_creneaux_promo']} créneaux < seuil, pire: {j['pire_creneau']} ({j['pire_taux']}%)" for j in data['analyse_jours']])}

### Analyse par heure
{chr(10).join([f"- {h['heure']}: {h['taux_moyen']}% moyen (min {h['taux_min']}%, max {h['taux_max']}%) {'⚠️ PROMO' if h['eligible_promo'] else '✓'}" for h in data['analyse_heures']])}

### Analyse par terrain
{chr(10).join([f"- Terrain {t['terrain']}: {t['taux_remplissage']}%" for t in data['analyse_terrains']])}

### Top 10 pires créneaux (à cibler en priorité)
{chr(10).join([f"- {c['jour']} {c['heure']}: {c['taux']:.1f}% → prix suggéré {c['prix_dynamique']:.1f}€ (-{c['reduction']:.0f}%)" for c in data['pires_creneaux']])}

### Top 10 meilleurs créneaux (référence)
{chr(10).join([f"- {c['jour']} {c['heure']}: {c['taux']:.1f}%" for c in data['meilleurs_creneaux']])}

---

## INSTRUCTIONS

Analyse ces données et fournis une réponse JSON structurée avec :

1. **summary** : Synthèse en 3-4 phrases des points clés
2. **diagnostic** : 
   - points_forts (liste de 2-3 points positifs)
   - points_faibles (liste de 2-3 problèmes identifiés)
   - opportunites (liste de 2-3 opportunités)
3. **recommandations_promos** : Liste de 5-8 recommandations de créneaux à mettre en promo avec :
   - jour, heure, taux_actuel
   - prix_suggere (entre {data['parametres']['prix_plancher']}€ et {data['parametres']['prix_normal']}€)
   - reduction_pct
   - justification (1 phrase)
   - priorite (haute/moyenne/basse)
4. **strategie_globale** :
   - actions_immediates (cette semaine)
   - actions_moyen_terme (ce mois)
   - kpis_a_suivre (métriques à monitorer)
5. **estimation_impact** :
   - creneaux_cibles (nombre)
   - taux_conversion_estime (%)
   - ca_additionnel_estime_mensuel (€)
   - amelioration_taux_occupation (points)

Réponds UNIQUEMENT avec le JSON, sans texte avant ou après.
"""
    return prompt


def generate_ai_analysis(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Génère l'analyse IA en appelant l'API Claude.
    
    Args:
        data: Données préparées par prepare_data_for_ai
    
    Returns:
        Analyse structurée ou None en cas d'erreur
    """
    client = get_anthropic_client()
    
    if client is None:
        st.error("❌ Client Anthropic non disponible. Vérifiez votre clé API.")
        return None
    
    prompt = build_ai_prompt(data)
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        # Extraire le contenu de la réponse
        response_text = response.content[0].text
        
        # Nettoyer le JSON (enlever les backticks si présents)
        response_text = response_text.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        # Parser le JSON
        analysis = json.loads(response_text)
        
        # Ajouter métadonnées
        analysis['_metadata'] = {
            'generated_at': datetime.now().isoformat(),
            'model': 'claude-sonnet-4-20250514',
            'data_period': data['periode']
        }
        
        return analysis
        
    except json.JSONDecodeError as e:
        st.error(f"❌ Erreur de parsing JSON: {e}")
        st.text("Réponse brute de l'IA:")
        st.code(response_text[:1000] if 'response_text' in locals() else "N/A")
        return None
    except Exception as e:
        st.error(f"❌ Erreur lors de l'appel à l'API: {e}")
        return None


def display_ai_analysis(analysis: Dict[str, Any], data: Dict[str, Any]) -> None:
    """
    Affiche l'analyse IA dans Streamlit.
    
    Args:
        analysis: Résultat de generate_ai_analysis
        data: Données préparées pour contexte
    """
    if not analysis:
        st.warning("Aucune analyse disponible")
        return
    
    # Header avec timestamp
    if '_metadata' in analysis:
        st.caption(f"🕐 Analyse générée le {analysis['_metadata']['generated_at'][:16].replace('T', ' à ')}")
    
    # Synthèse
    st.subheader("📋 Synthèse")
    st.info(analysis.get('summary', 'Aucune synthèse disponible'))
    
    st.markdown("---")
    
    # Diagnostic
    st.subheader("🔍 Diagnostic")
    
    col1, col2, col3 = st.columns(3)
    
    diagnostic = analysis.get('diagnostic', {})
    
    with col1:
        st.markdown("**✅ Points forts**")
        for point in diagnostic.get('points_forts', []):
            st.markdown(f"- {point}")
    
    with col2:
        st.markdown("**⚠️ Points faibles**")
        for point in diagnostic.get('points_faibles', []):
            st.markdown(f"- {point}")
    
    with col3:
        st.markdown("**💡 Opportunités**")
        for point in diagnostic.get('opportunites', []):
            st.markdown(f"- {point}")
    
    st.markdown("---")
    
    # Recommandations de promos
    st.subheader("🎯 Créneaux recommandés pour les promos")
    
    recos = analysis.get('recommandations_promos', [])
    
    if recos:
        # Créer un DataFrame pour affichage
        df_recos = pd.DataFrame(recos)
        
        # Ajouter des icônes de priorité
        priority_icons = {'haute': '🔴', 'moyenne': '🟡', 'basse': '🟢'}
        
        for i, reco in enumerate(recos):
            priority = reco.get('priorite', 'moyenne').lower()
            icon = priority_icons.get(priority, '⚪')
            
            with st.expander(
                f"{icon} {reco.get('jour', 'N/A')} {reco.get('heure', 'N/A')} - "
                f"Taux actuel: {reco.get('taux_actuel', 'N/A')}% → "
                f"Prix suggéré: {reco.get('prix_suggere', 'N/A')}€ "
                f"(-{reco.get('reduction_pct', 'N/A')}%)",
                expanded=(i < 3)  # Ouvrir les 3 premiers
            ):
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Taux actuel", f"{reco.get('taux_actuel', 0)}%")
                with col_b:
                    st.metric("Prix suggéré", f"{reco.get('prix_suggere', 0)}€")
                with col_c:
                    st.metric("Réduction", f"-{reco.get('reduction_pct', 0)}%")
                
                st.markdown(f"**Justification:** {reco.get('justification', 'N/A')}")
                st.markdown(f"**Priorité:** {reco.get('priorite', 'N/A').capitalize()}")
    else:
        st.info("Aucune recommandation de promo générée")
    
    st.markdown("---")
    
    # Stratégie globale
    st.subheader("📈 Stratégie recommandée")
    
    strategie = analysis.get('strategie_globale', {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**🚀 Actions immédiates (cette semaine)**")
        for action in strategie.get('actions_immediates', []):
            st.markdown(f"- {action}")
    
    with col2:
        st.markdown("**📅 Actions moyen terme (ce mois)**")
        for action in strategie.get('actions_moyen_terme', []):
            st.markdown(f"- {action}")
    
    st.markdown("**📊 KPIs à suivre**")
    kpis = strategie.get('kpis_a_suivre', [])
    if kpis:
        cols = st.columns(len(kpis))
        for i, kpi in enumerate(kpis):
            with cols[i]:
                st.info(kpi)
    
    st.markdown("---")
    
    # Estimation d'impact
    st.subheader("💰 Estimation d'impact")
    
    impact = analysis.get('estimation_impact', {})
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Créneaux ciblés",
            impact.get('creneaux_cibles', 'N/A')
        )
    
    with col2:
        st.metric(
            "Taux conversion estimé",
            f"{impact.get('taux_conversion_estime', 'N/A')}%"
        )
    
    with col3:
        ca = impact.get('ca_additionnel_estime_mensuel', 0)
        st.metric(
            "CA additionnel/mois",
            f"{ca:,.0f}€" if isinstance(ca, (int, float)) else ca
        )
    
    with col4:
        st.metric(
            "Amélioration occupation",
            f"+{impact.get('amelioration_taux_occupation', 'N/A')} pts"
        )
    
    st.markdown("---")
    
    # Export de l'analyse
    st.subheader("💾 Export")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Export JSON
        json_str = json.dumps(analysis, indent=2, ensure_ascii=False)
        st.download_button(
            label="📥 Télécharger l'analyse (JSON)",
            data=json_str,
            file_name=f"analyse_ia_slotty_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            mime="application/json"
        )
    
    with col2:
        # Export des recommandations en CSV
        if recos:
            df_export = pd.DataFrame(recos)
            csv = df_export.to_csv(index=False)
            st.download_button(
                label="📥 Télécharger les recommandations (CSV)",
                data=csv,
                file_name=f"recommandations_promos_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                mime="text/csv"
            )


def save_analysis_to_history(analysis: Dict[str, Any], club_id: str = "default") -> bool:
    """
    Sauvegarde l'analyse dans l'historique (session state).
    Pour une vraie persistance, connecter à une base de données.
    
    Args:
        analysis: Analyse à sauvegarder
        club_id: Identifiant du club
    
    Returns:
        True si succès
    """
    if 'ai_analysis_history' not in st.session_state:
        st.session_state.ai_analysis_history = []
    
    # Ajouter l'analyse avec métadonnées
    entry = {
        'club_id': club_id,
        'analysis': analysis,
        'timestamp': datetime.now().isoformat()
    }
    
    st.session_state.ai_analysis_history.append(entry)
    
    # Garder seulement les 10 dernières analyses
    if len(st.session_state.ai_analysis_history) > 10:
        st.session_state.ai_analysis_history = st.session_state.ai_analysis_history[-10:]
    
    return True


def get_analysis_history(club_id: str = "default") -> list:
    """
    Récupère l'historique des analyses.
    
    Args:
        club_id: Identifiant du club
    
    Returns:
        Liste des analyses passées
    """
    if 'ai_analysis_history' not in st.session_state:
        return []
    
    return [
        entry for entry in st.session_state.ai_analysis_history
        if entry.get('club_id') == club_id
    ]
