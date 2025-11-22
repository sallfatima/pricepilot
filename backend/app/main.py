"""
Application FastAPI principale pour l'agent autonome d'analyse de prix GPU.
"""
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
from pathlib import Path
from loguru import logger
import sys

from app.api.v3_endpoints import router as v3_router
from app.api.websocket_v3 import websocket_endpoint


# Configuration du logger
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/app.log",
    rotation="500 MB",
    retention="10 days",
    level="DEBUG"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application."""
    # Startup
    logger.info("🚀 Démarrage de l'agent autonome GPU")
    logger.info("📊 Version: 3.0.0")
    
    # Créer les répertoires nécessaires
    Path("/tmp/gpu_charts").mkdir(exist_ok=True)
    Path("/tmp/gpu_reports").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    # Initialiser l'agent
    from app.agents.autonomous_agent import get_autonomous_agent
    agent = get_autonomous_agent()
    logger.info("✅ Agent autonome initialisé")
    
    yield
    
    # Shutdown
    logger.info("👋 Arrêt de l'application")


# Créer l'application FastAPI
app = FastAPI(
    title="GPU Price Analysis Agent",
    description=(
        "Agent autonome d'analyse de prix GPU. "
        "Recherche, scrape, analyse et génère des rapports automatiquement."
    ),
    version="3.0.0",
    lifespan=lifespan
)


# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:5173",  # Vite dev server
        "https://your-frontend-domain.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Inclure les routers
app.include_router(v3_router)


# WebSocket endpoint
@app.websocket("/ws/v3/{analysis_id}")
async def websocket_route(websocket: WebSocket, analysis_id: str):
    """Route WebSocket pour les mises à jour en temps réel."""
    await websocket_endpoint(websocket, analysis_id)


# Routes de base
@app.get("/")
async def root():
    """Page d'accueil de l'API."""
    return {
        "name": "GPU Price Analysis Agent",
        "version": "3.0.0",
        "status": "operational",
        "description": "Agent autonome d'analyse de prix GPU",
        "features": [
            "🔍 Recherche automatique de sites",
            "🕷️ Scraping intelligent multi-sources",
            "📊 Analyse statistique avancée",
            "🚨 Détection d'anomalies",
            "📈 Génération de graphiques",
            "📄 Rapports PDF professionnels",
            "🔧 Auto-correction d'erreurs",
            "⚡ Mises à jour temps réel via WebSocket"
        ],
        "docs": "/docs",
        "websocket": "/ws/v3/{analysis_id}"
    }


@app.get("/health")
async def health_check():
    """Vérification de santé de l'API."""
    return {
        "status": "healthy",
        "version": "3.0.0",
        "timestamp": "now"
    }


@app.get("/api/info")
async def api_info():
    """Informations sur l'API."""
    return {
        "api_version": "3.0.0",
        "autonomous_features": {
            "autonomous_search": True,
            "intelligent_scraping": True,
            "anomaly_detection": True,
            "auto_error_recovery": True,
            "real_time_updates": True,
            "pdf_generation": True,
            "chart_generation": True
        },
        "supported_gpu_brands": ["NVIDIA", "AMD", "Intel"],
        "max_sources": 15,
        "default_sources": 7,
        "endpoints": {
            "create_analysis": "POST /api/v3/gpu-analysis",
            "get_analysis": "GET /api/v3/analysis/{id}",
            "get_progress": "GET /api/v3/analysis/{id}/progress",
            "download_report": "GET /api/v3/analysis/{id}/download",
            "websocket": "WS /ws/v3/{id}"
        }
    }


# Exemple d'utilisation dans la documentation
@app.get("/api/example")
async def usage_example():
    """Exemple d'utilisation de l'API."""
    return {
        "example_request": {
            "url": "POST /api/v3/gpu-analysis",
            "body": {
                "query": "Je veux un rapport sur les prix GPU gaming",
                "gpu_models": ["RTX 4090", "RTX 4080", "RX 7900 XTX"],
                "max_sources": 7,
                "generate_pdf": True,
                "generate_charts": True
            }
        },
        "example_response": {
            "analysis_id": "550e8400-e29b-41d4-a716-446655440000",
            "status": "running",
            "message": "L'analyse autonome a démarré !",
            "websocket_url": "/ws/v3/550e8400-e29b-41d4-a716-446655440000",
            "progress_url": "/api/v3/analysis/550e8400-e29b-41d4-a716-446655440000/progress"
        },
        "websocket_example": """
// JavaScript example
const ws = new WebSocket('ws://localhost:8000/ws/v3/' + analysisId);

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    switch(data.type) {
        case 'progress_update':
            console.log('Progress:', data.data.progress + '%');
            console.log('Current step:', data.data.current_step);
            break;
            
        case 'step_update':
            console.log('Step:', data.data.step);
            break;
            
        case 'analysis_complete':
            console.log('Analysis complete!');
            console.log('PDF:', data.data.pdf_path);
            break;
            
        case 'error':
            console.error('Error:', data.data.error);
            break;
    }
};
        """
    }


if __name__ == "__main__":
    # Lancer le serveur
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Dev mode
        log_level="info"
    )
