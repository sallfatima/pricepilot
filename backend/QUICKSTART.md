# 🚀 Guide de Démarrage Rapide

## Installation en 5 minutes

### Prérequis

- Python 3.11+
- Docker & Docker Compose (recommandé)
- Une clé API Anthropic

### Option 1: Docker (Recommandé)

```bash
# 1. Cloner le projet
git clone <votre-repo>
cd gpu_agent_backend

# 2. Configurer l'environnement
cp .env.example .env
# Éditer .env et ajouter votre ANTHROPIC_API_KEY

# 3. Lancer avec Docker Compose
docker-compose up -d

# 4. Vérifier que tout fonctionne
curl http://localhost:8000/health

# ✅ L'API est prête sur http://localhost:8000
```

### Option 2: Installation Locale

```bash
# 1. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # ou `venv\Scripts\activate` sur Windows

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Installer Playwright
playwright install chromium

# 4. Configurer l'environnement
cp .env.example .env
# Éditer .env et ajouter votre ANTHROPIC_API_KEY

# 5. Lancer l'application
uvicorn app.main:app --reload

# ✅ L'API est prête sur http://localhost:8000
```

## Premier Test

### Via l'API REST

```bash
# Créer une analyse
curl -X POST http://localhost:8000/api/v3/gpu-analysis \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Je veux un rapport sur les prix GPU gaming",
    "gpu_models": ["RTX 4090", "RTX 4080"],
    "max_sources": 5
  }'

# Récupérer l'analysis_id de la réponse
# Exemple: "550e8400-e29b-41d4-a716-446655440000"

# Vérifier la progression
curl http://localhost:8000/api/v3/analysis/{analysis_id}/progress

# Récupérer les résultats
curl http://localhost:8000/api/v3/analysis/{analysis_id}

# Télécharger le rapport PDF
curl -O http://localhost:8000/api/v3/analysis/{analysis_id}/download
```

### Via le Script Python

```bash
# Installer les dépendances du client
pip install httpx websockets

# Lancer l'exemple
python example_client.py
```

### Via l'Interface Web (Swagger)

1. Ouvrir http://localhost:8000/docs
2. Cliquer sur "POST /api/v3/gpu-analysis"
3. Cliquer sur "Try it out"
4. Modifier le JSON de la requête
5. Cliquer sur "Execute"

## Test du WebSocket

### JavaScript (Frontend)

```javascript
const analysisId = "votre-analysis-id";
const ws = new WebSocket(`ws://localhost:8000/ws/v3/${analysisId}`);

ws.onopen = () => {
    console.log('✅ Connecté');
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Message reçu:', data);
    
    switch(data.type) {
        case 'progress_update':
            console.log(`Progression: ${data.data.progress}%`);
            break;
        case 'analysis_complete':
            console.log('✅ Analyse terminée !');
            break;
    }
};

ws.onerror = (error) => {
    console.error('❌ Erreur:', error);
};
```

### Python

```python
import asyncio
import websockets
import json

async def watch_analysis(analysis_id):
    uri = f"ws://localhost:8000/ws/v3/{analysis_id}"
    
    async with websockets.connect(uri) as websocket:
        while True:
            message = await websocket.recv()
            data = json.loads(message)
            print(f"Reçu: {data['type']}")

asyncio.run(watch_analysis("votre-analysis-id"))
```

## Intégration avec votre Frontend React

### 1. Créer un service API

```typescript
// services/gpuAnalysisService.ts
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v3';

export const gpuAnalysisService = {
  async createAnalysis(query: string, gpuModels: string[], maxSources: number = 7) {
    const response = await axios.post(`${API_BASE_URL}/gpu-analysis`, {
      query,
      gpu_models: gpuModels,
      max_sources: maxSources,
      generate_pdf: true,
      generate_charts: true
    });
    
    return response.data;
  },
  
  async getAnalysis(analysisId: string) {
    const response = await axios.get(`${API_BASE_URL}/analysis/${analysisId}`);
    return response.data;
  },
  
  async getProgress(analysisId: string) {
    const response = await axios.get(`${API_BASE_URL}/analysis/${analysisId}/progress`);
    return response.data;
  },
  
  getDownloadUrl(analysisId: string) {
    return `${API_BASE_URL}/analysis/${analysisId}/download`;
  }
};
```

### 2. Hook WebSocket

```typescript
// hooks/useGPUAnalysis.ts
import { useState, useEffect } from 'react';

export const useGPUAnalysis = (analysisId: string) => {
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/v3/${analysisId}`);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      switch(data.type) {
        case 'progress_update':
          setProgress(data.data.progress);
          setStatus(data.data.current_step);
          break;
        
        case 'analysis_complete':
          setProgress(100);
          setStatus('Terminé');
          setResult(data.data);
          break;
      }
    };

    return () => ws.close();
  }, [analysisId]);

  return { progress, status, result };
};
```

### 3. Composant React

```typescript
// components/GPUAnalysis.tsx
import React, { useState } from 'react';
import { gpuAnalysisService } from '../services/gpuAnalysisService';
import { useGPUAnalysis } from '../hooks/useGPUAnalysis';

const GPUAnalysis: React.FC = () => {
  const [analysisId, setAnalysisId] = useState<string | null>(null);
  const { progress, status, result } = useGPUAnalysis(analysisId);

  const startAnalysis = async () => {
    const response = await gpuAnalysisService.createAnalysis(
      "Analyse des prix GPU gaming",
      ["RTX 4090", "RTX 4080"],
      7
    );
    
    setAnalysisId(response.analysis_id);
  };

  return (
    <div>
      <button onClick={startAnalysis}>
        Lancer l'analyse
      </button>

      {analysisId && (
        <div>
          <h3>Analyse en cours...</h3>
          <progress value={progress} max={100} />
          <p>{status} ({progress.toFixed(1)}%)</p>

          {result && (
            <div>
              <h3>✅ Analyse terminée !</h3>
              <a href={gpuAnalysisService.getDownloadUrl(analysisId)}>
                📄 Télécharger le rapport PDF
              </a>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default GPUAnalysis;
```

## Logs et Debug

### Voir les logs

```bash
# Docker
docker-compose logs -f backend

# Local
tail -f logs/app.log
```

### Debug une analyse

```bash
# Lister toutes les analyses
curl http://localhost:8000/api/v3/analysis

# Voir les détails d'une analyse
curl http://localhost:8000/api/v3/analysis/{analysis_id} | jq
```

## Configuration Avancée

### Ajuster les paramètres de scraping

Dans `.env`:

```bash
# Nombre de sources par défaut
DEFAULT_MAX_SOURCES=10

# Timeout HTTP
HTTP_TIMEOUT=60

# Nombre de tentatives
MAX_SCRAPING_RETRIES=5
```

### Activer le mode debug

```bash
DEBUG=true
LOG_LEVEL=DEBUG
```

### Monitoring avec Prometheus/Grafana

```bash
# Lancer avec monitoring
docker-compose --profile monitoring up -d

# Accéder à Grafana
open http://localhost:3000
# Login: admin/admin
```

## Troubleshooting

### L'API ne démarre pas

```bash
# Vérifier les logs
docker-compose logs backend

# Vérifier les variables d'environnement
docker-compose config
```

### Pas de résultats de scraping

- Vérifier que les sites sont accessibles
- Augmenter le timeout: `HTTP_TIMEOUT=60`
- Activer Playwright: `USE_PLAYWRIGHT=true`

### Erreur "Anthropic API key not found"

```bash
# Vérifier que la clé est bien dans .env
grep ANTHROPIC_API_KEY .env

# Redémarrer le container
docker-compose restart backend
```

## Support

- 📚 Documentation complète: [Voir README.md]
- 🐛 Issues: [GitHub Issues]
- 💬 Discord: [Votre Discord]

## Prochaines Étapes

1. ✅ Tester l'API avec Postman/Insomnia
2. ✅ Intégrer dans votre frontend
3. ✅ Personnaliser les prix de référence
4. ✅ Ajouter d'autres sources de scraping
5. ✅ Déployer en production
