# 🎾 Slotty - Yield Management pour Clubs de Padel

Application web interactive pour optimiser les revenus de votre club de padel grâce au yield management et à l'analyse IA.

## ✨ Fonctionnalités

### 🎯 Recommandations
- Grille de prix interactive avec validation par créneau
- Visualisation des promos (vert = prix normal, rouge = promo)
- Comparaison CA actuel vs potentiel par terrain

### 🤖 Analyse IA (Nouveau !)
- Analyse intelligente des taux d'occupation du mois
- Diagnostic automatique (points forts, faiblesses, opportunités)
- Recommandations de créneaux à mettre en promo avec justification
- Estimation de l'impact financier
- Export des analyses en JSON/CSV

### 📊 Tableaux de bord
- Vue par terrain avec heatmaps
- Distribution des taux de remplissage
- Comparaison Heures Creuses vs Heures Pleines
- Scénarios de revenus (conservateur, modéré, optimiste)
- Calendrier avant/après promos

## 🚀 Installation

### Prérequis
- Python 3.9+
- pip

### Installation locale

```bash
# Cloner le repo
git clone https://github.com/FdFinance/slotty.git
cd slotty

# Créer un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Configurer les secrets
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Éditer .streamlit/secrets.toml avec votre clé API

# Lancer l'application
streamlit run slotty_app.py
```

### Déploiement sur Streamlit Cloud

1. Pusher le code sur GitHub
2. Aller sur [share.streamlit.io](https://share.streamlit.io)
3. Connecter votre repo GitHub
4. Dans **Settings → Secrets**, ajouter :
   ```toml
   password = "votre_mot_de_passe"
   ANTHROPIC_API_KEY = "sk-ant-api03-..."
   ```
5. Déployer !

## 📁 Format du fichier CSV

Le fichier CSV doit contenir les colonnes suivantes :

| Colonne | Type | Description |
|---------|------|-------------|
| `date` | Date | Date du créneau (YYYY-MM-DD) |
| `heure_debut` | String | Heure de début (HH:MM) |
| `terrain` | Integer | Numéro du terrain |
| `prix_par_joueur` | Float | Prix par joueur en € |
| `statut` | String | 'réservé' ou 'libre' |

### Exemple

```csv
date,heure_debut,terrain,prix_par_joueur,statut
2025-07-01,09:00,1,12,libre
2025-07-01,10:30,1,12,réservé
2025-07-01,12:00,1,12,libre
2025-07-01,09:00,2,12,réservé
```

## ⚙️ Configuration

### Paramètres de Pricing (dans la sidebar)

- **Seuil de remplissage** : Créneaux en dessous de ce % seront éligibles aux promos
- **Prix plancher** : Prix minimum en promotion (€/joueur)

### Variables d'environnement / Secrets

| Variable | Description |
|----------|-------------|
| `password` | Mot de passe d'accès à l'app |
| `ANTHROPIC_API_KEY` | Clé API Anthropic pour l'analyse IA |

## 🤖 Module d'Analyse IA

Le module IA utilise Claude (Anthropic) pour :

1. **Analyser les données d'occupation** du dernier mois
2. **Identifier les patterns** (jours faibles, heures creuses, etc.)
3. **Recommander des créneaux** à mettre en promo avec :
   - Prix suggéré
   - Justification
   - Niveau de priorité
4. **Estimer l'impact** financier des recommandations

### Activation

1. Obtenir une clé API sur [console.anthropic.com](https://console.anthropic.com/)
2. Ajouter la clé dans `.streamlit/secrets.toml` ou dans les secrets Streamlit Cloud
3. L'onglet "🤖 Analyse IA" sera automatiquement activé

### Sans clé API

L'application fonctionne parfaitement sans clé API - seul l'onglet d'analyse IA sera désactivé. Toutes les autres fonctionnalités restent disponibles.

## 📊 Structure du projet

```
slotty/
├── slotty_app.py          # Application principale Streamlit
├── ai_analysis.py         # Module d'analyse IA
├── requirements.txt       # Dépendances Python
├── .streamlit/
│   └── secrets.toml.example   # Exemple de configuration
└── README.md              # Ce fichier
```

## 🔧 Développement

### Ajouter une nouvelle fonctionnalité

1. Créer une branche : `git checkout -b feature/ma-fonctionnalite`
2. Implémenter les changements
3. Tester localement : `streamlit run slotty_app.py`
4. Créer une Pull Request

### Structure du code

- `slotty_app.py` : Interface Streamlit avec tous les onglets
- `ai_analysis.py` : Logique d'analyse IA (préparation données, appel API, affichage)

## 📝 Licence

MIT

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une PR.

---

Développé avec ❤️ pour les clubs de padel
