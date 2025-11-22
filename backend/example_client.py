"""
Exemple d'utilisation de l'API GPU Autonomous Agent.

Ce script montre comment:
1. Lancer une analyse de prix GPU
2. Se connecter au WebSocket pour les mises à jour temps réel
3. Récupérer les résultats
4. Télécharger le rapport PDF
"""
import asyncio
import httpx
import websockets
import json
from typing import Dict, Any


class GPUAnalysisClient:
    """Client pour interagir avec l'API GPU Agent."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.ws_url = base_url.replace("http", "ws")
    
    async def create_analysis(
        self,
        query: str,
        gpu_models: list[str] = None,
        max_sources: int = 7
    ) -> Dict[str, Any]:
        """Lance une nouvelle analyse."""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v3/gpu-analysis",
                json={
                    "query": query,
                    "gpu_models": gpu_models or [],
                    "max_sources": max_sources,
                    "generate_pdf": True,
                    "generate_charts": True
                }
            )
            
            response.raise_for_status()
            return response.json()
    
    async def get_analysis(self, analysis_id: str) -> Dict[str, Any]:
        """Récupère les résultats d'une analyse."""
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v3/analysis/{analysis_id}"
            )
            
            response.raise_for_status()
            return response.json()
    
    async def download_report(self, analysis_id: str, output_path: str):
        """Télécharge le rapport PDF."""
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v3/analysis/{analysis_id}/download"
            )
            
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            print(f"✅ Rapport téléchargé: {output_path}")
    
    async def stream_progress(self, analysis_id: str):
        """Stream les mises à jour de progression via WebSocket."""
        
        ws_url = f"{self.ws_url}/ws/v3/{analysis_id}"
        
        try:
            async with websockets.connect(ws_url) as websocket:
                print(f"🔌 Connecté au WebSocket: {ws_url}")
                
                while True:
                    message = await websocket.recv()
                    data = json.loads(message)
                    
                    msg_type = data.get("type")
                    
                    if msg_type == "connected":
                        print("✅ Connexion établie")
                    
                    elif msg_type == "progress_update":
                        progress = data["data"]
                        print(
                            f"📊 Progression: {progress['progress']:.1f}% - "
                            f"{progress['current_step']}"
                        )
                        
                        if progress.get("message"):
                            print(f"   {progress['message']}")
                    
                    elif msg_type == "step_update":
                        step = data["data"]["step"]
                        print(f"🔄 Nouvelle étape: {step}")
                    
                    elif msg_type == "analysis_complete":
                        print("🎉 Analyse terminée !")
                        report_data = data["data"]
                        print(f"   GPU analysés: {len(report_data.get('analyses', []))}")
                        print(f"   Rapport PDF: {report_data.get('pdf_path', 'N/A')}")
                        break
                    
                    elif msg_type == "error":
                        error = data["data"]["error"]
                        print(f"❌ Erreur: {error}")
                        break
        
        except websockets.exceptions.WebSocketException as e:
            print(f"❌ Erreur WebSocket: {e}")


async def example_simple():
    """Exemple simple: lancer une analyse et attendre la fin."""
    
    client = GPUAnalysisClient()
    
    # Lancer l'analyse
    print("🚀 Lancement de l'analyse...")
    result = await client.create_analysis(
        query="Je veux un rapport sur les prix GPU gaming",
        gpu_models=["RTX 4090", "RTX 4080", "RX 7900 XTX"],
        max_sources=5
    )
    
    analysis_id = result["analysis_id"]
    print(f"✅ Analyse créée: {analysis_id}")
    
    # Attendre quelques secondes pour que l'analyse démarre
    await asyncio.sleep(2)
    
    # Polling de la progression
    print("\n📊 Suivi de la progression...")
    while True:
        try:
            report = await client.get_analysis(analysis_id)
            print(f"Status: {report.get('summary', 'En cours...')}")
            
            if report.get("completed_at"):
                print("✅ Analyse terminée !")
                break
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                # L'analyse est encore en cours
                await asyncio.sleep(5)
            else:
                raise
    
    # Télécharger le rapport
    print("\n📥 Téléchargement du rapport...")
    await client.download_report(analysis_id, f"rapport_{analysis_id[:8]}.pdf")


async def example_with_websocket():
    """Exemple avec WebSocket pour les mises à jour temps réel."""
    
    client = GPUAnalysisClient()
    
    # Lancer l'analyse
    print("🚀 Lancement de l'analyse...")
    result = await client.create_analysis(
        query="Analyse complète des GPU gaming haute performance",
        gpu_models=["RTX 4090", "RTX 4080 Super", "RX 7900 XTX"],
        max_sources=7
    )
    
    analysis_id = result["analysis_id"]
    print(f"✅ Analyse créée: {analysis_id}")
    print(f"🔌 WebSocket URL: {result['websocket_url']}")
    
    # Stream la progression
    print("\n📡 Streaming des mises à jour...\n")
    await client.stream_progress(analysis_id)
    
    # Récupérer les résultats finaux
    print("\n📊 Récupération des résultats...")
    report = await client.get_analysis(analysis_id)
    
    # Afficher le résumé
    print("\n" + "="*50)
    print("📋 RÉSUMÉ DE L'ANALYSE")
    print("="*50)
    print(f"Query: {report['query']}")
    print(f"GPU analysés: {len(report['analyses'])}")
    
    for analysis in report['analyses']:
        gpu_name = analysis['gpu_model']['model_name']
        avg_price = analysis.get('avg_price', 0)
        min_price = analysis.get('min_price', 0)
        max_price = analysis.get('max_price', 0)
        sources = analysis.get('sources_count', 0)
        
        print(f"\n🎮 {gpu_name}:")
        print(f"  • Prix moyen: {avg_price:.2f}€")
        print(f"  • Fourchette: {min_price:.2f}€ - {max_price:.2f}€")
        print(f"  • Sources: {sources}")
        
        anomalies = analysis.get('anomalies', [])
        if anomalies:
            print(f"  • ⚠️ Anomalies détectées: {len(anomalies)}")
    
    # Télécharger le rapport
    print("\n📥 Téléchargement du rapport PDF...")
    pdf_filename = f"rapport_gpu_{analysis_id[:8]}.pdf"
    await client.download_report(analysis_id, pdf_filename)
    
    print(f"\n✅ Analyse terminée ! Rapport disponible: {pdf_filename}")


async def example_batch():
    """Exemple avec plusieurs analyses en parallèle."""
    
    client = GPUAnalysisClient()
    
    queries = [
        {
            "query": "Prix RTX 4090",
            "gpu_models": ["RTX 4090"],
            "max_sources": 5
        },
        {
            "query": "Prix AMD haut de gamme",
            "gpu_models": ["RX 7900 XTX", "RX 7900 XT"],
            "max_sources": 5
        },
        {
            "query": "GPU mid-range",
            "gpu_models": ["RTX 4070", "RX 7800 XT"],
            "max_sources": 5
        }
    ]
    
    print(f"🚀 Lancement de {len(queries)} analyses en parallèle...")
    
    # Lancer toutes les analyses
    tasks = [
        client.create_analysis(**query)
        for query in queries
    ]
    
    results = await asyncio.gather(*tasks)
    
    print(f"✅ {len(results)} analyses lancées:")
    for i, result in enumerate(results):
        print(f"  {i+1}. {result['analysis_id']}")
    
    # Attendre que toutes se terminent
    print("\n⏳ Attente de la complétion...")
    
    # Ici vous pourriez utiliser des WebSockets multiples
    # ou faire du polling sur chaque analyse


if __name__ == "__main__":
    print("="*60)
    print("🎮 GPU AUTONOMOUS AGENT - CLIENT EXAMPLE")
    print("="*60)
    print()
    
    # Choisir l'exemple à exécuter
    print("Choisissez un exemple:")
    print("1. Simple (avec polling)")
    print("2. Avec WebSocket (temps réel)")
    print("3. Batch (plusieurs analyses)")
    
    choice = input("\nVotre choix (1-3): ").strip()
    
    if choice == "1":
        asyncio.run(example_simple())
    elif choice == "2":
        asyncio.run(example_with_websocket())
    elif choice == "3":
        asyncio.run(example_batch())
    else:
        print("❌ Choix invalide")
