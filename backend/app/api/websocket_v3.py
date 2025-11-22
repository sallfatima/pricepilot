"""
WebSocket v3 pour le streaming des mises à jour de l'analyse autonome.
"""
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set
import asyncio
import json
from loguru import logger
from datetime import datetime

from app.models.gpu_models import AnalysisProgress, WebSocketMessage


class AutonomousWebSocketManager:
    """Gestionnaire WebSocket pour l'agent autonome."""
    
    def __init__(self):
        # Connexions actives par analysis_id
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        
        # Lock pour thread-safety
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket, analysis_id: str):
        """Connecte un client WebSocket."""
        await websocket.accept()
        
        async with self._lock:
            if analysis_id not in self.active_connections:
                self.active_connections[analysis_id] = set()
            
            self.active_connections[analysis_id].add(websocket)
        
        logger.info(f"✅ Client connecté à l'analyse {analysis_id}")
        
        # Envoyer un message de bienvenue
        welcome_msg = WebSocketMessage(
            type="connected",
            data={
                "analysis_id": analysis_id,
                "message": "Connecté au flux de l'analyse autonome"
            }
        )
        
        await self.send_personal_message(websocket, welcome_msg)
    
    async def disconnect(self, websocket: WebSocket, analysis_id: str):
        """Déconnecte un client WebSocket."""
        async with self._lock:
            if analysis_id in self.active_connections:
                self.active_connections[analysis_id].discard(websocket)
                
                # Nettoyer si aucune connexion restante
                if not self.active_connections[analysis_id]:
                    del self.active_connections[analysis_id]
        
        logger.info(f"❌ Client déconnecté de l'analyse {analysis_id}")
    
    async def send_personal_message(
        self,
        websocket: WebSocket,
        message: WebSocketMessage
    ):
        """Envoie un message à un client spécifique."""
        try:
            await websocket.send_json(message.model_dump(mode='json'))
        except Exception as e:
            logger.error(f"❌ Erreur envoi message: {e}")
    
    async def broadcast_to_analysis(
        self,
        analysis_id: str,
        message: WebSocketMessage
    ):
        """
        Broadcast un message à tous les clients d'une analyse.
        """
        if analysis_id not in self.active_connections:
            return
        
        # Copier le set pour éviter les modifications pendant l'itération
        connections = self.active_connections[analysis_id].copy()
        
        # Envoyer à tous les clients
        disconnected = set()
        
        for connection in connections:
            try:
                await connection.send_json(message.model_dump(mode='json'))
            except Exception as e:
                logger.error(f"❌ Erreur broadcast: {e}")
                disconnected.add(connection)
        
        # Nettoyer les connexions fermées
        if disconnected:
            async with self._lock:
                self.active_connections[analysis_id] -= disconnected
    
    async def send_progress_update(
        self,
        analysis_id: str,
        progress: AnalysisProgress
    ):
        """
        Envoie une mise à jour de progression.
        """
        message = WebSocketMessage(
            type="progress_update",
            data=progress.model_dump(mode='json')
        )
        
        await self.broadcast_to_analysis(analysis_id, message)
    
    async def send_step_update(
        self,
        analysis_id: str,
        step_name: str,
        step_data: Dict
    ):
        """
        Envoie une mise à jour d'étape.
        """
        message = WebSocketMessage(
            type="step_update",
            data={
                "step": step_name,
                **step_data
            }
        )
        
        await self.broadcast_to_analysis(analysis_id, message)
    
    async def send_completion(
        self,
        analysis_id: str,
        report_data: Dict
    ):
        """
        Envoie un message de complétion.
        """
        message = WebSocketMessage(
            type="analysis_complete",
            data=report_data
        )
        
        await self.broadcast_to_analysis(analysis_id, message)
    
    async def send_error(
        self,
        analysis_id: str,
        error: str
    ):
        """
        Envoie un message d'erreur.
        """
        message = WebSocketMessage(
            type="error",
            data={
                "error": error,
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
        await self.broadcast_to_analysis(analysis_id, message)
    
    def get_connection_count(self, analysis_id: str) -> int:
        """Retourne le nombre de connexions pour une analyse."""
        return len(self.active_connections.get(analysis_id, set()))


# Instance singleton
ws_manager = AutonomousWebSocketManager()


async def websocket_endpoint(websocket: WebSocket, analysis_id: str):
    """
    Point d'entrée WebSocket pour une analyse.
    
    Usage depuis le frontend:
    ```javascript
    const ws = new WebSocket(`ws://localhost:8000/ws/v3/${analysisId}`);
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        switch(data.type) {
            case 'progress_update':
                console.log('Progression:', data.data.progress);
                break;
            case 'step_update':
                console.log('Étape:', data.data.step);
                break;
            case 'analysis_complete':
                console.log('Terminé !', data.data);
                break;
        }
    };
    ```
    """
    await ws_manager.connect(websocket, analysis_id)
    
    try:
        # Boucle pour maintenir la connexion
        while True:
            # Recevoir les messages du client (ping/pong, etc.)
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                
                # Traiter les messages du client
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    # Répondre au ping
                    pong_msg = WebSocketMessage(
                        type="pong",
                        data={"timestamp": datetime.utcnow().isoformat()}
                    )
                    await ws_manager.send_personal_message(websocket, pong_msg)
            
            except asyncio.TimeoutError:
                # Envoyer un keep-alive
                keep_alive = WebSocketMessage(
                    type="keep_alive",
                    data={"timestamp": datetime.utcnow().isoformat()}
                )
                await ws_manager.send_personal_message(websocket, keep_alive)
    
    except WebSocketDisconnect:
        logger.info(f"🔌 Déconnexion WebSocket pour {analysis_id}")
    
    except Exception as e:
        logger.error(f"❌ Erreur WebSocket: {e}")
    
    finally:
        await ws_manager.disconnect(websocket, analysis_id)


# Helper function pour intégrer le manager dans l'agent
async def create_progress_callback(analysis_id: str):
    """
    Crée un callback de progression pour l'agent.
    """
    async def callback(progress: AnalysisProgress):
        await ws_manager.send_progress_update(analysis_id, progress)
    
    return callback
