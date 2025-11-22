"""
Agent Autonome d'Analyse de Prix GPU.

Utilise LangGraph pour orchestrer de manière autonome :
1. Recherche de sites
2. Scraping intelligent
3. Analyse de prix
4. Détection d'anomalies
5. Génération de rapports
"""
import asyncio
from typing import Dict, Any, List, TypedDict, Annotated
from datetime import datetime
import uuid
from loguru import logger

from langgraph.graph import StateGraph, END
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.models.gpu_models import (
    AnalysisRequest, AnalysisReport, AnalysisProgress,
    GPUPriceAnalysis, AgentDecision, WebSocketMessage
)
from app.agents.tools.search_tool import SearchTool
from app.agents.tools.scraping_tool import ScrapingTool
from app.agents.tools.analysis_tool import AnalysisTool
from app.agents.tools.chart_tool import ChartTool
from app.agents.tools.pdf_tool import PDFTool
from app.agents.error_recovery import ErrorRecoverySystem


class AgentState(TypedDict):
    """État de l'agent."""
    # Identifiants
    analysis_id: str
    session_id: str
    
    # Requête
    original_query: str
    gpu_models: List[str]
    max_sources: int
    
    # Données collectées
    searched_sites: List[Dict[str, Any]]
    scraping_results: List[Dict[str, Any]]
    price_analyses: List[GPUPriceAnalysis]
    
    # Rapports
    charts_generated: List[str]
    pdf_generated: str
    
    # Métadonnées
    current_step: str
    progress: float
    decisions: List[AgentDecision]
    errors: List[Dict[str, Any]]
    
    # Messages
    messages: List[Any]
    
    # Résultat final
    final_report: AnalysisReport


class AutonomousGPUAgent:
    """Agent autonome pour l'analyse de prix GPU."""
    
    def __init__(self):
        """Initialise l'agent avec tous ses outils."""
        # LLM principal
        self.llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.1,
            max_tokens=4096
        )
        
        # Outils spécialisés
        self.search_tool = SearchTool()
        self.scraping_tool = ScrapingTool()
        self.analysis_tool = AnalysisTool()
        self.chart_tool = ChartTool()
        self.pdf_tool = PDFTool()
        
        # Système de récupération d'erreurs
        self.error_recovery = ErrorRecoverySystem()
        
        # Callbacks pour WebSocket
        self.progress_callbacks = []
        
        # Construire le graphe
        self.graph = self._build_graph()
        
        logger.info("AutonomousGPUAgent initialisé avec succès")
    
    def _build_graph(self) -> StateGraph:
        """Construit le graphe LangGraph."""
        workflow = StateGraph(AgentState)
        
        # Ajouter les nœuds
        workflow.add_node("initialize", self.initialize)
        workflow.add_node("understand_query", self.understand_query)
        workflow.add_node("search_sites", self.search_sites)
        workflow.add_node("validate_sites", self.validate_sites)
        workflow.add_node("scrape_data", self.scrape_data)
        workflow.add_node("analyze_prices", self.analyze_prices)
        workflow.add_node("detect_anomalies", self.detect_anomalies)
        workflow.add_node("generate_charts", self.generate_charts)
        workflow.add_node("generate_pdf", self.generate_pdf)
        workflow.add_node("finalize", self.finalize)
        workflow.add_node("handle_error", self.handle_error)
        
        # Définir le point d'entrée
        workflow.set_entry_point("initialize")
        
        # Définir les transitions
        workflow.add_edge("initialize", "understand_query")
        workflow.add_edge("understand_query", "search_sites")
        workflow.add_edge("search_sites", "validate_sites")
        
        # Transition conditionnelle après validation
        workflow.add_conditional_edges(
            "validate_sites",
            self._should_continue_after_validation,
            {
                "scrape": "scrape_data",
                "error": "handle_error",
                "retry": "search_sites"
            }
        )
        
        workflow.add_conditional_edges(
            "scrape_data",
            self._should_continue_after_scraping,
            {
                "analyze": "analyze_prices",
                "error": "handle_error"
            }
        )
        
        workflow.add_edge("analyze_prices", "detect_anomalies")
        workflow.add_edge("detect_anomalies", "generate_charts")
        workflow.add_edge("generate_charts", "generate_pdf")
        workflow.add_edge("generate_pdf", "finalize")
        workflow.add_edge("finalize", END)
        
        # L'erreur peut soit retrier soit terminer
        workflow.add_conditional_edges(
            "handle_error",
            self._should_retry_after_error,
            {
                "retry": "search_sites",
                "end": END
            }
        )
        
        return workflow.compile()
    
    async def initialize(self, state: AgentState) -> AgentState:
        """Initialise l'état de l'agent."""
        logger.info(f"🚀 Initialisation de l'analyse {state['analysis_id']}")
        
        state["current_step"] = "Initialisation"
        state["progress"] = 0.0
        state["decisions"] = []
        state["errors"] = []
        state["searched_sites"] = []
        state["scraping_results"] = []
        state["price_analyses"] = []
        state["charts_generated"] = []
        
        await self._notify_progress(state, "Démarrage de l'analyse autonome...")
        
        return state
    
    async def understand_query(self, state: AgentState) -> AgentState:
        """Comprend la requête utilisateur et extrait les GPU à analyser."""
        logger.info("🧠 Analyse de la requête utilisateur")
        
        state["current_step"] = "Compréhension de la requête"
        state["progress"] = 10.0
        
        await self._notify_progress(state, "Analyse de votre demande...")
        
        # Prompt pour extraire les informations
        system_prompt = """Tu es un expert en composants PC et en analyse de marché GPU.
Ta tâche est d'analyser la requête de l'utilisateur et d'identifier:
1. Les modèles de GPU spécifiques à analyser
2. Les critères importants (prix, disponibilité, etc.)
3. Le type de rapport souhaité

Réponds au format JSON:
{
    "gpu_models": ["liste", "des", "modèles"],
    "criteria": ["prix", "disponibilité"],
    "report_type": "comparative"
}"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Requête utilisateur: {state['original_query']}")
        ]
        
        response = await self.llm.ainvoke(messages)
        
        # Parser la réponse (simplifié)
        # En production, utiliser un parser JSON plus robuste
        state["messages"] = messages + [response]
        
        # Décision de l'agent
        decision = AgentDecision(
            decision_type="query_understanding",
            reasoning=f"Analyse de la requête: {state['original_query']}",
            action="Identifier les GPU à analyser",
            confidence=0.95,
            timestamp=datetime.utcnow()
        )
        state["decisions"].append(decision)
        
        logger.info(f"✅ GPU identifiés: {state['gpu_models']}")
        
        return state
    
    async def search_sites(self, state: AgentState) -> AgentState:
        """Recherche autonome des meilleurs sites pour scraper."""
        logger.info("🔍 Recherche autonome de sites")
        
        state["current_step"] = "Recherche de sites"
        state["progress"] = 20.0
        
        await self._notify_progress(state, "Recherche des meilleurs sites e-commerce...")
        
        # L'agent décide des sites à chercher
        search_queries = []
        for gpu in state["gpu_models"]:
            search_queries.extend([
                f"{gpu} prix France",
                f"{gpu} acheter en ligne",
                f"{gpu} meilleur prix"
            ])
        
        # Recherche parallèle
        sites = []
        tasks = [
            self.search_tool.search(query, max_results=5)
            for query in search_queries[:3]  # Limiter pour la démo
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Erreur de recherche: {result}")
                continue
            sites.extend(result)
        
        # Dédupliquer et scorer les sites
        unique_sites = self._deduplicate_sites(sites)
        scored_sites = await self._score_sites(unique_sites)
        
        # L'agent décide des N meilleurs sites
        best_sites = scored_sites[:state["max_sources"]]
        
        state["searched_sites"] = best_sites
        
        decision = AgentDecision(
            decision_type="site_selection",
            reasoning=f"Sélection de {len(best_sites)} sites basée sur pertinence et fiabilité",
            action=f"Scraper {len(best_sites)} sites",
            confidence=0.88,
            timestamp=datetime.utcnow()
        )
        state["decisions"].append(decision)
        
        logger.info(f"✅ {len(best_sites)} sites sélectionnés pour le scraping")
        
        return state
    
    async def validate_sites(self, state: AgentState) -> AgentState:
        """Valide les sites sélectionnés."""
        logger.info("✔️  Validation des sites")
        
        state["current_step"] = "Validation des sites"
        state["progress"] = 30.0
        
        await self._notify_progress(
            state, 
            f"Validation de {len(state['searched_sites'])} sites..."
        )
        
        # Validation rapide (ping, robots.txt, etc.)
        valid_sites = []
        for site in state["searched_sites"]:
            is_valid = await self._validate_site(site)
            if is_valid:
                valid_sites.append(site)
        
        state["searched_sites"] = valid_sites
        
        logger.info(f"✅ {len(valid_sites)} sites validés")
        
        return state
    
    async def scrape_data(self, state: AgentState) -> AgentState:
        """Scrape les données de manière autonome et intelligente."""
        logger.info("🕷️  Scraping intelligent des données")
        
        state["current_step"] = "Scraping des données"
        state["progress"] = 40.0
        
        await self._notify_progress(state, "Extraction des données en cours...")
        
        # Scraping parallèle avec retry automatique
        tasks = []
        for site in state["searched_sites"]:
            for gpu in state["gpu_models"]:
                task = self.scraping_tool.scrape_with_retry(
                    url=site["url"],
                    gpu_model=gpu,
                    max_retries=3
                )
                tasks.append(task)
        
        # Progression en temps réel
        total = len(tasks)
        completed = 0
        
        for coro in asyncio.as_completed(tasks):
            result = await coro
            state["scraping_results"].append(result)
            
            completed += 1
            progress = 40.0 + (30.0 * completed / total)
            state["progress"] = progress
            
            await self._notify_progress(
                state,
                f"Scraping: {completed}/{total} sites traités"
            )
        
        # Statistiques
        successful = sum(1 for r in state["scraping_results"] if r["success"])
        failed = total - successful
        
        logger.info(f"✅ Scraping terminé: {successful} succès, {failed} échecs")
        
        decision = AgentDecision(
            decision_type="scraping_complete",
            reasoning=f"{successful}/{total} sites scrapés avec succès",
            action="Procéder à l'analyse",
            confidence=successful / total if total > 0 else 0,
            timestamp=datetime.utcnow()
        )
        state["decisions"].append(decision)
        
        return state
    
    async def analyze_prices(self, state: AgentState) -> AgentState:
        """Analyse les prix collectés."""
        logger.info("📊 Analyse des prix")
        
        state["current_step"] = "Analyse des prix"
        state["progress"] = 70.0
        
        await self._notify_progress(state, "Analyse statistique des prix...")
        
        # Grouper par GPU
        analyses = await self.analysis_tool.analyze_prices(
            state["scraping_results"],
            state["gpu_models"]
        )
        
        state["price_analyses"] = analyses
        
        logger.info(f"✅ Analyse de {len(analyses)} GPU terminée")
        
        return state
    
    async def detect_anomalies(self, state: AgentState) -> AgentState:
        """Détecte les anomalies de prix."""
        logger.info("🚨 Détection d'anomalies")
        
        state["current_step"] = "Détection d'anomalies"
        state["progress"] = 80.0
        
        await self._notify_progress(state, "Détection des anomalies de prix...")
        
        # Détecter les anomalies pour chaque analyse
        for analysis in state["price_analyses"]:
            anomalies = await self.analysis_tool.detect_anomalies(analysis)
            analysis.anomalies = anomalies
        
        total_anomalies = sum(
            len(a.anomalies) for a in state["price_analyses"]
        )
        
        logger.info(f"✅ {total_anomalies} anomalies détectées")
        
        return state
    
    async def generate_charts(self, state: AgentState) -> AgentState:
        """Génère les graphiques."""
        logger.info("📈 Génération des graphiques")
        
        state["current_step"] = "Génération de graphiques"
        state["progress"] = 85.0
        
        await self._notify_progress(state, "Création des graphiques...")
        
        charts = await self.chart_tool.generate_charts(
            state["price_analyses"],
            state["analysis_id"]
        )
        
        state["charts_generated"] = charts
        
        logger.info(f"✅ {len(charts)} graphiques générés")
        
        return state
    
    async def generate_pdf(self, state: AgentState) -> AgentState:
        """Génère le rapport PDF."""
        logger.info("📄 Génération du rapport PDF")
        
        state["current_step"] = "Génération du rapport"
        state["progress"] = 92.0
        
        await self._notify_progress(state, "Création du rapport PDF...")
        
        pdf_path = await self.pdf_tool.generate_report(
            analysis_id=state["analysis_id"],
            analyses=state["price_analyses"],
            charts=state["charts_generated"],
            decisions=state["decisions"]
        )
        
        state["pdf_generated"] = pdf_path
        
        logger.info(f"✅ Rapport PDF généré: {pdf_path}")
        
        return state
    
    async def finalize(self, state: AgentState) -> AgentState:
        """Finalise l'analyse."""
        logger.info("✅ Finalisation de l'analyse")
        
        state["current_step"] = "Terminé"
        state["progress"] = 100.0
        
        # Créer le rapport final
        report = AnalysisReport(
            analysis_id=state["analysis_id"],
            query=state["original_query"],
            analyses=state["price_analyses"],
            pdf_path=state["pdf_generated"],
            charts_paths=state["charts_generated"],
            started_at=datetime.utcnow(),  # À améliorer
            completed_at=datetime.utcnow()
        )
        
        state["final_report"] = report
        
        await self._notify_progress(
            state,
            "✅ Analyse terminée ! Rapport disponible."
        )
        
        logger.info(f"🎉 Analyse {state['analysis_id']} terminée avec succès")
        
        return state
    
    async def handle_error(self, state: AgentState) -> AgentState:
        """Gère les erreurs avec auto-correction."""
        logger.error("❌ Gestion d'erreur")
        
        # Le système de récupération décide quoi faire
        recovery_action = await self.error_recovery.decide_recovery(
            state["errors"],
            state["current_step"]
        )
        
        decision = AgentDecision(
            decision_type="error_recovery",
            reasoning=recovery_action["reasoning"],
            action=recovery_action["action"],
            confidence=recovery_action["confidence"],
            timestamp=datetime.utcnow()
        )
        state["decisions"].append(decision)
        
        return state
    
    # ===== Méthodes de condition =====
    
    def _should_continue_after_validation(self, state: AgentState) -> str:
        """Décide si on continue après validation."""
        if len(state["searched_sites"]) >= 3:
            return "scrape"
        elif len(state["searched_sites"]) > 0:
            return "scrape"
        else:
            return "error"
    
    def _should_continue_after_scraping(self, state: AgentState) -> str:
        """Décide si on continue après scraping."""
        successful = sum(
            1 for r in state["scraping_results"] 
            if r.get("success", False)
        )
        
        if successful >= 3:
            return "analyze"
        else:
            return "error"
    
    def _should_retry_after_error(self, state: AgentState) -> str:
        """Décide si on retry après une erreur."""
        retry_count = len([e for e in state["errors"] if e.get("retry", False)])
        
        if retry_count < 2:
            return "retry"
        else:
            return "end"
    
    # ===== Méthodes utilitaires =====
    
    def _deduplicate_sites(self, sites: List[Dict]) -> List[Dict]:
        """Déduplique les sites par domaine."""
        seen_domains = set()
        unique_sites = []
        
        for site in sites:
            domain = self._extract_domain(site.get("url", ""))
            if domain and domain not in seen_domains:
                seen_domains.add(domain)
                unique_sites.append(site)
        
        return unique_sites
    
    def _extract_domain(self, url: str) -> str:
        """Extrait le domaine d'une URL."""
        from urllib.parse import urlparse
        try:
            return urlparse(url).netloc
        except:
            return ""
    
    async def _score_sites(self, sites: List[Dict]) -> List[Dict]:
        """Score les sites par pertinence."""
        # Scoring basique - à améliorer avec ML
        for site in sites:
            score = 50  # Score de base
            
            # Bonus pour sites connus
            known_retailers = [
                "ldlc", "materiel.net", "topachat", "amazon",
                "rueducommerce", "cdiscount", "grosbill"
            ]
            
            url_lower = site.get("url", "").lower()
            if any(retailer in url_lower for retailer in known_retailers):
                score += 30
            
            # Bonus pour HTTPS
            if site.get("url", "").startswith("https"):
                score += 10
            
            site["score"] = score
        
        # Trier par score décroissant
        return sorted(sites, key=lambda x: x.get("score", 0), reverse=True)
    
    async def _validate_site(self, site: Dict) -> bool:
        """Valide un site."""
        # Validation simplifiée
        url = site.get("url", "")
        return url.startswith("http") and len(url) > 10
    
    async def _notify_progress(self, state: AgentState, message: str):
        """Notifie de la progression via WebSocket."""
        progress_data = AnalysisProgress(
            analysis_id=state["analysis_id"],
            status=state["current_step"],
            progress=state["progress"],
            current_step=state["current_step"],
            message=message
        )
        
        # Appeler les callbacks WebSocket
        for callback in self.progress_callbacks:
            try:
                await callback(progress_data)
            except Exception as e:
                logger.error(f"Erreur callback: {e}")
    
    def add_progress_callback(self, callback):
        """Ajoute un callback pour les mises à jour de progression."""
        self.progress_callbacks.append(callback)
    
    # ===== Méthode principale =====
    
    async def run_analysis(self, request: AnalysisRequest) -> AnalysisReport:
        """Lance une analyse complète de manière autonome."""
        analysis_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        
        logger.info(f"🚀 Démarrage de l'analyse {analysis_id}")
        logger.info(f"📝 Requête: {request.query}")
        logger.info(f"🎮 GPU: {request.gpu_models}")
        
        # État initial
        initial_state = AgentState(
            analysis_id=analysis_id,
            session_id=session_id,
            original_query=request.query,
            gpu_models=request.gpu_models or [],
            max_sources=request.max_sources,
            searched_sites=[],
            scraping_results=[],
            price_analyses=[],
            charts_generated=[],
            pdf_generated="",
            current_step="Initialisation",
            progress=0.0,
            decisions=[],
            errors=[],
            messages=[],
            final_report=None
        )
        
        try:
            # Exécuter le graphe
            final_state = await self.graph.ainvoke(initial_state)
            
            logger.info(f"✅ Analyse {analysis_id} terminée avec succès")
            
            return final_state["final_report"]
        
        except Exception as e:
            logger.error(f"❌ Erreur dans l'analyse {analysis_id}: {e}")
            raise


# Instance singleton
_agent_instance = None

def get_autonomous_agent() -> AutonomousGPUAgent:
    """Récupère l'instance singleton de l'agent."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = AutonomousGPUAgent()
    return _agent_instance
