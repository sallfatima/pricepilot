"""
API Endpoints v3 pour l'agent autonome d'analyse de prix GPU.
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any
import uuid
from loguru import logger

from app.models.gpu_models import (
    AnalysisRequest,
    AnalysisReport,
    AnalysisProgress
)
from app.agents.autonomous_agent import get_autonomous_agent


router = APIRouter(prefix="/api/v3", tags=["autonomous"])

# Store des analyses en cours
active_analyses: Dict[str, AnalysisReport] = {}
analyses_progress: Dict[str, AnalysisProgress] = {}


@router.post("/gpu-analysis", response_model=Dict[str, Any])
async def create_gpu_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Lance une nouvelle analyse de prix GPU autonome.
    
    L'agent va automatiquement:
    1. Comprendre la requête
    2. Rechercher les meilleurs sites
    3. Scraper les données
    4. Analyser les prix
    5. Détecter les anomalies
    6. Générer graphiques et PDF
    
    Tout ça sans intervention humaine !
    """
    logger.info(f"🚀 Nouvelle demande d'analyse: {request.query}")
    
    # Générer un ID unique
    analysis_id = str(uuid.uuid4())
    
    # Initialiser la progression
    analyses_progress[analysis_id] = AnalysisProgress(
        analysis_id=analysis_id,
        status="initializing",
        progress=0.0,
        current_step="Initialisation"
    )
    
    # Lancer l'analyse en arrière-plan
    background_tasks.add_task(
        run_autonomous_analysis,
        analysis_id,
        request
    )
    
    return {
        "analysis_id": analysis_id,
        "status": "running",
        "message": "L'analyse autonome a démarré !",
        "websocket_url": f"/ws/v3/{analysis_id}",
        "progress_url": f"/api/v3/analysis/{analysis_id}/progress"
    }


async def run_autonomous_analysis(
    analysis_id: str,
    request: AnalysisRequest
):
    """
    Exécute l'analyse complète de manière autonome.
    """
    try:
        logger.info(f"🤖 Démarrage de l'analyse autonome {analysis_id}")
        
        # Récupérer l'agent
        agent = get_autonomous_agent()
        
        # Exécuter l'analyse
        report = await agent.run_analysis(request)
        
        # Sauvegarder le rapport
        active_analyses[analysis_id] = report
        
        # Mise à jour finale de la progression
        analyses_progress[analysis_id] = AnalysisProgress(
            analysis_id=analysis_id,
            status="completed",
            progress=100.0,
            current_step="Terminé",
            message="Analyse terminée avec succès !"
        )
        
        logger.info(f"✅ Analyse {analysis_id} terminée avec succès")
    
    except Exception as e:
        logger.error(f"❌ Erreur dans l'analyse {analysis_id}: {e}")
        
        analyses_progress[analysis_id] = AnalysisProgress(
            analysis_id=analysis_id,
            status="failed",
            progress=0.0,
            current_step="Erreur",
            message=f"Erreur: {str(e)}"
        )


@router.get("/analysis/{analysis_id}", response_model=AnalysisReport)
async def get_analysis(analysis_id: str):
    """
    Récupère les résultats d'une analyse terminée.
    """
    if analysis_id not in active_analyses:
        raise HTTPException(
            status_code=404,
            detail=f"Analyse {analysis_id} non trouvée"
        )
    
    return active_analyses[analysis_id]


@router.get("/analysis/{analysis_id}/progress", response_model=AnalysisProgress)
async def get_analysis_progress(analysis_id: str):
    """
    Récupère la progression d'une analyse en cours.
    """
    if analysis_id not in analyses_progress:
        raise HTTPException(
            status_code=404,
            detail=f"Analyse {analysis_id} non trouvée"
        )
    
    return analyses_progress[analysis_id]


@router.get("/analysis/{analysis_id}/download")
async def download_report(analysis_id: str):
    """
    Télécharge le rapport PDF d'une analyse.
    """
    from fastapi.responses import FileResponse
    
    if analysis_id not in active_analyses:
        raise HTTPException(
            status_code=404,
            detail="Analyse non trouvée"
        )
    
    report = active_analyses[analysis_id]
    
    if not report.pdf_path:
        raise HTTPException(
            status_code=404,
            detail="Rapport PDF non disponible"
        )
    
    return FileResponse(
        report.pdf_path,
        media_type="application/pdf",
        filename=f"rapport_gpu_{analysis_id[:8]}.pdf"
    )


@router.get("/analysis")
async def list_analyses():
    """
    Liste toutes les analyses disponibles.
    """
    return {
        "total": len(active_analyses),
        "analyses": [
            {
                "analysis_id": aid,
                "query": report.query,
                "gpu_count": len(report.analyses),
                "status": analyses_progress.get(aid, {}).get("status", "unknown"),
                "completed_at": report.completed_at
            }
            for aid, report in active_analyses.items()
        ]
    }


@router.delete("/analysis/{analysis_id}")
async def delete_analysis(analysis_id: str):
    """
    Supprime une analyse.
    """
    if analysis_id in active_analyses:
        del active_analyses[analysis_id]
    
    if analysis_id in analyses_progress:
        del analyses_progress[analysis_id]
    
    return {"message": f"Analyse {analysis_id} supprimée"}


@router.get("/health")
async def health_check():
    """
    Vérifie l'état de santé de l'API.
    """
    return {
        "status": "healthy",
        "version": "3.0.0",
        "active_analyses": len([
            aid for aid, progress in analyses_progress.items()
            if progress.status == "running"
        ]),
        "completed_analyses": len([
            aid for aid, progress in analyses_progress.items()
            if progress.status == "completed"
        ])
    }
