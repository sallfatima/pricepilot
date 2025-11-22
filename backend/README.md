# Agent Autonome d'Analyse de Prix GPU 🚀

## Architecture du Backend

### 🎯 Caractéristiques Principales

1. **Autonomie Complète** - L'agent décide tout seul
2. **Auto-Correction** - Détecte et corrige ses propres erreurs
3. **Multi-Sources** - Scrape automatiquement plusieurs sites
4. **Analyse Intelligente** - Détecte les anomalies de prix
5. **Génération de Rapports** - PDF et graphiques automatiques
6. **Compatible Frontend** - WebSocket + API REST

### 📁 Structure du Projet

```
gpu_agent_backend/
├── app/
│   ├── agents/
│   │   ├── autonomous_agent.py      # Agent principal LangGraph
│   │   ├── tools/
│   │   │   ├── search_tool.py       # Recherche de sites
│   │   │   ├── scraping_tool.py     # Scraping intelligent
│   │   │   ├── analysis_tool.py     # Analyse de prix
│   │   │   ├── chart_tool.py        # Génération de graphiques
│   │   │   └── pdf_tool.py          # Génération de PDF
│   │   └── error_recovery.py        # Système de correction
│   ├── api/
│   │   ├── v3_endpoints.py          # Nouveaux endpoints
│   │   └── websocket_v3.py          # WebSocket autonome
│   ├── models/
│   │   ├── gpu_models.py            # Modèles de données GPU
│   │   └── analysis_models.py       # Modèles d'analyse
│   ├── services/
│   │   ├── autonomous_service.py    # Service principal
│   │   └── cache_service.py         # Cache intelligent
│   └── main.py                      # Application FastAPI
├── requirements.txt
└── docker-compose.yml
```

### 🔧 Technologies

- **LangGraph** - Orchestration d'agents
- **Claude Sonnet 4** - LLM principal
- **FastAPI** - API REST
- **WebSocket** - Temps réel
- **BeautifulSoup4 + Playwright** - Scraping
- **Matplotlib/Plotly** - Graphiques
- **ReportLab** - Génération PDF
- **Redis** - Cache

### 🚀 Installation Rapide

```bash
# 1. Cloner et installer
cd gpu_agent_backend
pip install -r requirements.txt

# 2. Configurer les variables d'environnement
cp .env.example .env
# Ajouter ANTHROPIC_API_KEY

# 3. Lancer avec Docker
docker-compose up -d

# 4. Le backend est disponible sur http://localhost:8000
```

### 📡 API Endpoints

```
POST   /api/v3/gpu-analysis     # Lancer une analyse autonome
GET    /api/v3/analysis/{id}    # Récupérer les résultats
WS     /ws/v3/{session_id}      # WebSocket temps réel
GET    /api/v3/download/{id}    # Télécharger le rapport PDF
```

### 💡 Exemple d'Utilisation

```python
# Via l'API
import requests

response = requests.post("http://localhost:8000/api/v3/gpu-analysis", json={
    "query": "Je veux un rapport sur les prix GPU gaming",
    "gpu_models": ["RTX 4090", "RTX 4080", "RX 7900 XTX"],
    "max_sources": 7
})

print(response.json())
# {
#   "analysis_id": "abc123",
#   "status": "running",
#   "websocket_url": "ws://localhost:8000/ws/v3/abc123"
# }
```

### 🎨 Intégration Frontend

Le backend est 100% compatible avec ton frontend React existant :

```typescript
// Dans ton composant React
const ws = new WebSocket(`ws://localhost:8000/ws/v3/${sessionId}`);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  switch(data.type) {
    case 'search_progress':
      console.log('Recherche de sites...', data.sites_found);
      break;
    case 'scraping_progress':
      console.log('Scraping...', data.completed, '/', data.total);
      break;
    case 'analysis_complete':
      console.log('Analyse terminée !', data.report_url);
      break;
  }
};
```

### 🔄 Workflow Autonome

```
1. User Input
   ↓
2. Agent Analyse la Requête
   ↓
3. Recherche Auto des Meilleurs Sites (Google/Bing)
   ↓
4. Décision: Scraper 5-10 Sites
   ↓
5. Scraping Parallèle
   ↓
6. Extraction & Validation des Données
   ↓
7. Détection d'Anomalies de Prix
   ↓
8. Génération Graphiques (Matplotlib)
   ↓
9. Création Rapport PDF
   ↓
10. ✅ Livraison du Rapport
```

### 🛡️ Auto-Correction

L'agent détecte et corrige automatiquement :
- ❌ Sites inaccessibles → Cherche des alternatives
- ❌ Sélecteurs CSS invalides → Re-tente avec XPath
- ❌ Données manquantes → Complète avec d'autres sources
- ❌ Prix aberrants → Validation croisée
- ❌ Timeout → Retry avec backoff exponentiel

### 📊 Exemple de Rapport Généré

Le rapport PDF contient :
1. **Résumé Exécutif** - Prix moyens, tendances
2. **Tableau Comparatif** - Tous les prix par site
3. **Graphiques** 
   - Comparaison des prix
   - Distribution des prix
   - Timeline des prix
4. **Analyse d'Anomalies** - Prix suspects détectés
5. **Recommandations** - Meilleurs deals

### 🔐 Sécurité

- Rate limiting automatique
- Validation des entrées
- Sanitization des URLs
- Cache intelligent pour éviter les abus

### 📈 Performance

- Scraping parallèle (asyncio)
- Cache Redis (résultats 1h)
- Retry automatique avec backoff
- Timeout configurable

### 🐛 Debug & Logs

```bash
# Logs en temps réel
docker-compose logs -f backend

# Voir les décisions de l'agent
tail -f logs/agent_decisions.log
```
