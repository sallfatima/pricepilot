# 🎮 GPU AUTONOMOUS AGENT - DOCUMENTATION COMPLÈTE

## 📋 Vue d'ensemble

Agent autonome d'analyse de prix GPU qui :
- ✅ Recherche automatiquement les meilleurs sites
- ✅ Décide de scraper 7 sites
- ✅ Extrait et structure les données
- ✅ Détecte des anomalies de prix
- ✅ Génère un graphique comparatif
- ✅ Crée un rapport PDF
- ✅ Se corrige automatiquement en cas d'erreur

**TOUT ÇA SANS INTERVENTION HUMAINE !**

## 🎯 Use Case Principal

**Input**: "Je veux un rapport sur les prix GPU gaming"

**Output**: 
- Rapport PDF complet
- Graphiques de comparaison
- Détection d'anomalies
- Recommandations d'achat

## 📁 Structure du Projet

```
gpu_agent_backend/
├── 📄 README.md                    # Documentation complète
├── 📄 QUICKSTART.md                # Guide de démarrage rapide
├── 📄 requirements.txt             # Dépendances Python
├── 📄 Dockerfile                   # Image Docker
├── 📄 docker-compose.yml           # Orchestration Docker
├── 📄 .env.example                 # Configuration exemple
├── 📄 example_client.py            # Exemples d'utilisation
│
├── 📁 app/                         # Application principale
│   ├── 📄 main.py                  # Point d'entrée FastAPI
│   │
│   ├── 📁 agents/                  # Agents autonomes
│   │   ├── 📄 autonomous_agent.py  # Agent principal LangGraph
│   │   ├── 📄 error_recovery.py    # Système auto-correction
│   │   │
│   │   └── 📁 tools/               # Outils spécialisés
│   │       ├── 📄 search_tool.py   # Recherche de sites
│   │       ├── 📄 scraping_tool.py # Scraping intelligent
│   │       ├── 📄 analysis_tool.py # Analyse statistique
│   │       ├── 📄 chart_tool.py    # Génération graphiques
│   │       └── 📄 pdf_tool.py      # Génération PDF
│   │
│   ├── 📁 api/                     # API Endpoints
│   │   ├── 📄 v3_endpoints.py      # REST API
│   │   └── 📄 websocket_v3.py      # WebSocket temps réel
│   │
│   └── 📁 models/                  # Modèles de données
│       └── 📄 gpu_models.py        # Modèles Pydantic
│
└── 📁 logs/                        # Logs applicatifs
```

## 🔧 Technologies Utilisées

### Backend
- **FastAPI** - API REST moderne
- **LangGraph** - Orchestration d'agents
- **Claude Sonnet 4** - LLM Anthropic
- **Pydantic** - Validation de données
- **Loguru** - Logging avancé

### Scraping
- **httpx** - Client HTTP async
- **BeautifulSoup4** - Parsing HTML
- **Playwright** - JavaScript rendering
- **Tenacity** - Retry automatique

### Analyse & Visualisation
- **NumPy** - Calculs numériques
- **SciPy** - Statistiques avancées
- **Matplotlib** - Graphiques
- **Seaborn** - Visualisations
- **ReportLab** - Génération PDF

### Infrastructure
- **Redis** - Cache
- **PostgreSQL** - Base de données
- **Docker** - Conteneurisation
- **Nginx** - Reverse proxy

## 🚀 Installation Rapide

### Prérequis
- Python 3.11+
- Docker & Docker Compose
- Clé API Anthropic

### Étape par Étape

```bash
# 1. Cloner le projet
cd gpu_agent_backend

# 2. Configuration
cp .env.example .env
# Éditer .env et ajouter ANTHROPIC_API_KEY

# 3. Lancer avec Docker
docker-compose up -d

# 4. Vérifier
curl http://localhost:8000/health

# ✅ API prête !
```

## 📡 API Endpoints

### POST /api/v3/gpu-analysis
Lance une nouvelle analyse autonome.

**Request**:
```json
{
  "query": "Je veux un rapport sur les prix GPU gaming",
  "gpu_models": ["RTX 4090", "RTX 4080", "RX 7900 XTX"],
  "max_sources": 7,
  "generate_pdf": true,
  "generate_charts": true
}
```

**Response**:
```json
{
  "analysis_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "websocket_url": "/ws/v3/550e8400-e29b-41d4-a716-446655440000"
}
```

### GET /api/v3/analysis/{id}
Récupère les résultats d'une analyse.

### GET /api/v3/analysis/{id}/progress
Vérifie la progression.

### GET /api/v3/analysis/{id}/download
Télécharge le rapport PDF.

### WS /ws/v3/{id}
WebSocket pour mises à jour temps réel.

## 🌊 Workflow de l'Agent Autonome

```
User Input: "Je veux un rapport sur les prix GPU gaming"
    ↓
1. 🧠 COMPRÉHENSION
   - Parse la requête
   - Identifie les GPU à analyser
   - Détermine les critères
    ↓
2. 🔍 RECHERCHE AUTO
   - Cherche sur Google/DuckDuckGo
   - Identifie 10-15 sites pertinents
   - Score les sites par fiabilité
    ↓
3. ✅ VALIDATION
   - Vérifie l'accessibilité
   - Valide robots.txt
   - Sélectionne les 7 meilleurs
    ↓
4. 🕷️ SCRAPING INTELLIGENT
   - Scraping parallèle
   - Détection auto des sélecteurs
   - Retry avec stratégies alternatives
   - Extraction des prix
    ↓
5. 📊 ANALYSE STATISTIQUE
   - Calcul moyenne, médiane, écart-type
   - Groupement par GPU
   - Calcul fourchettes de prix
    ↓
6. 🚨 DÉTECTION D'ANOMALIES
   - Analyse Z-score
   - Test IQR (outliers)
   - Comparaison prix de référence
   - Détection variance excessive
    ↓
7. 📈 GÉNÉRATION GRAPHIQUES
   - Comparaison prix moyens
   - Distribution par GPU
   - Fourchettes de prix
    ↓
8. 📄 RAPPORT PDF
   - Page de garde
   - Résumé exécutif
   - Analyses détaillées
   - Graphiques
   - Anomalies
   - Recommandations
    ↓
9. ✅ LIVRAISON
   - Rapport PDF prêt
   - Graphiques disponibles
   - Données structurées
```

## 🔧 Système d'Auto-Correction

L'agent détecte et corrige automatiquement :

### 1. Échec de Recherche
**Problème** : Aucun site trouvé
**Solution** : Élargir les termes, utiliser moteurs alternatifs

### 2. Échec de Scraping
**Problème** : Sélecteurs CSS invalides
**Solution** : 
- Tentative 1: HTML parsing classique
- Tentative 2: Playwright (JavaScript)
- Tentative 3: Sélecteurs alternatifs

### 3. Timeout Réseau
**Problème** : Site trop lent
**Solution** : Augmenter timeout, backoff exponentiel

### 4. Erreur de Parsing
**Problème** : HTML mal formé
**Solution** : Parser alternatif, nettoyage, regex fallback

### 5. Données Insuffisantes
**Problème** : Pas assez de prix collectés
**Solution** : Continuer avec données partielles, simplifier analyse

## 📊 Détection d'Anomalies

### Types d'anomalies détectées :

1. **Outliers Statistiques (Z-score)**
   - Détecte les prix aberrants
   - Seuil : Z > 2.5

2. **IQR Outliers**
   - Basé sur quartiles
   - Détecte prix trop bas/élevés

3. **Hors Marché**
   - Compare aux prix de référence
   - Alerte si >30% d'écart

4. **Variance Excessive**
   - Coefficient de variation >20%
   - Indique marché instable

## 💡 Exemples d'Utilisation

### Exemple 1: Analyse Simple

```python
import httpx
import asyncio

async def main():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v3/gpu-analysis",
            json={
                "query": "Prix RTX 4090",
                "gpu_models": ["RTX 4090"],
                "max_sources": 5
            }
        )
        print(response.json())

asyncio.run(main())
```

### Exemple 2: Avec WebSocket

```javascript
const analysisId = "xxx";
const ws = new WebSocket(`ws://localhost:8000/ws/v3/${analysisId}`);

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'progress_update') {
        console.log(`Progression: ${data.data.progress}%`);
    }
    
    if (data.type === 'analysis_complete') {
        console.log('✅ Terminé !');
        console.log('PDF:', data.data.pdf_path);
    }
};
```

### Exemple 3: Script Complet

Voir `example_client.py` pour des exemples complets.

## 🔗 Intégration avec le Frontend Existant

Le backend est **100% compatible** avec ton frontend React existant.

### Configuration WebSocket

```typescript
// Dans ton frontend React
const useGPUAnalysis = (analysisId: string) => {
  const [progress, setProgress] = useState(0);
  
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/v3/${analysisId}`);
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'progress_update') {
        setProgress(data.data.progress);
      }
    };
    
    return () => ws.close();
  }, [analysisId]);
  
  return { progress };
};
```

## 🎨 Personnalisation

### Ajouter de Nouvelles Sources

Dans `app/agents/tools/search_tool.py` :
```python
self.known_retailers = {
    "ldlc": "https://www.ldlc.com",
    "ton_site": "https://ton-site.com",  # ← Ajouter ici
}
```

### Ajuster les Seuils d'Anomalies

Dans `app/agents/tools/analysis_tool.py` :
```python
self.z_score_threshold = 3.0  # Plus strict
self.iqr_multiplier = 2.0     # Plus permissif
```

### Modifier les Prix de Référence

Dans `.env` :
```bash
RTX_4090_PRICE_REF=1700,2100,2600
RTX_4080_PRICE_REF=1200,1400,1700
```

## 📈 Métriques & Monitoring

### Logs

```bash
# Voir les logs en temps réel
docker-compose logs -f backend

# Ou dans le fichier
tail -f logs/app.log
```

### Prometheus + Grafana (Optionnel)

```bash
# Lancer avec monitoring
docker-compose --profile monitoring up -d

# Grafana sur http://localhost:3000
```

## 🐛 Troubleshooting

### Problème : API ne démarre pas
```bash
docker-compose logs backend
# Vérifier les erreurs
```

### Problème : Pas de résultats
- Augmenter `HTTP_TIMEOUT=60`
- Activer `USE_PLAYWRIGHT=true`
- Vérifier les sites sont accessibles

### Problème : Erreur Anthropic
```bash
# Vérifier la clé API
grep ANTHROPIC_API_KEY .env
```

## 🚀 Déploiement Production

### Variables d'Environnement Critiques

```bash
ANTHROPIC_API_KEY=sk-ant-xxx        # REQUIS
DEBUG=false                          # Important
LOG_LEVEL=INFO                       # Ne pas mettre DEBUG
HTTP_TIMEOUT=60                      # Pour stabilité
MAX_CONCURRENT_ANALYSES=3            # Limiter charge
```

### Sécurité

- ✅ Rate limiting activé
- ✅ CORS configuré
- ✅ Validation des entrées
- ✅ Sanitization des URLs

### Scalabilité

- Utiliser Redis pour le cache
- PostgreSQL pour persister les analyses
- Load balancer avec Nginx
- Plusieurs workers Uvicorn

## 📚 Documentation Détaillée

- **README.md** - Vue d'ensemble complète
- **QUICKSTART.md** - Guide de démarrage
- **API Docs** - http://localhost:8000/docs
- **Example Client** - `example_client.py`

## 🤝 Support

Pour toute question :
1. Consulter `/docs` pour l'API
2. Vérifier les logs
3. Tester avec `example_client.py`
4. Vérifier la configuration

## ✨ Features Avancées

### 1. Cache Intelligent
- Cache Redis pour éviter rescraping
- TTL configurable
- Invalidation automatique

### 2. Batch Processing
- Plusieurs analyses en parallèle
- Queue de traitement
- Priorisation des tâches

### 3. Notifications
- WebSocket temps réel
- Webhook sur complétion
- Email (à implémenter)

### 4. Export Formats
- PDF (✅ implémenté)
- JSON (✅ implémenté)
- CSV (à implémenter)
- Excel (à implémenter)

## 🎉 Prochaines Étapes

1. ✅ Tester localement
2. ✅ Intégrer dans le frontend
3. ✅ Personnaliser pour tes besoins
4. ✅ Déployer en production
5. ✅ Monitorer et optimiser

---

**Version**: 3.0.0  
**Auteur**: GPU Agent Team  
**Licence**: MIT  
**Last Update**: 2025
