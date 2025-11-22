"""
Système de récupération automatique d'erreurs pour l'agent autonome.
"""
from typing import Dict, Any, List
from loguru import logger
from datetime import datetime


class ErrorRecoverySystem:
    """Système intelligent de récupération d'erreurs."""
    
    def __init__(self):
        self.max_retries = 3
        self.recovery_strategies = {
            "search_failure": self._recover_search_failure,
            "scraping_failure": self._recover_scraping_failure,
            "analysis_failure": self._recover_analysis_failure,
            "network_timeout": self._recover_network_timeout,
            "parsing_error": self._recover_parsing_error
        }
    
    async def decide_recovery(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """
        Décide de la stratégie de récupération à appliquer.
        
        Args:
            errors: Liste des erreurs rencontrées
            current_step: Étape actuelle du workflow
            
        Returns:
            Décision de récupération avec action et raisonnement
        """
        logger.info(f"🔧 Analyse de {len(errors)} erreurs pour récupération")
        
        if not errors:
            return {
                "action": "continue",
                "reasoning": "Aucune erreur à traiter",
                "confidence": 1.0
            }
        
        # Analyser les erreurs
        error_types = self._categorize_errors(errors)
        retry_count = sum(1 for e in errors if e.get("retry", False))
        
        # Si trop de retries, abandonner
        if retry_count >= self.max_retries:
            logger.warning(f"⚠️ Trop de retries ({retry_count}), abandon")
            return {
                "action": "abort",
                "reasoning": (
                    f"Nombre maximum de tentatives atteint ({self.max_retries}). "
                    "Impossible de récupérer automatiquement."
                ),
                "confidence": 1.0
            }
        
        # Sélectionner la stratégie appropriée
        dominant_error_type = self._get_dominant_error_type(error_types)
        
        if dominant_error_type in self.recovery_strategies:
            recovery = await self.recovery_strategies[dominant_error_type](
                errors, current_step
            )
            recovery["retry_count"] = retry_count + 1
            return recovery
        
        # Stratégie par défaut
        return {
            "action": "retry",
            "reasoning": (
                f"Erreur de type '{dominant_error_type}' détectée. "
                "Tentative de récupération avec nouvelle stratégie."
            ),
            "confidence": 0.5,
            "retry_count": retry_count + 1
        }
    
    def _categorize_errors(
        self,
        errors: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Catégorise les types d'erreurs."""
        categories = {}
        
        for error in errors:
            error_type = self._identify_error_type(error)
            categories[error_type] = categories.get(error_type, 0) + 1
        
        return categories
    
    def _identify_error_type(self, error: Dict[str, Any]) -> str:
        """Identifie le type d'une erreur."""
        error_msg = str(error.get("message", "")).lower()
        
        if any(word in error_msg for word in ["timeout", "timed out", "connection"]):
            return "network_timeout"
        elif any(word in error_msg for word in ["parse", "parsing", "json", "xml"]):
            return "parsing_error"
        elif any(word in error_msg for word in ["scrape", "scraping", "selector"]):
            return "scraping_failure"
        elif any(word in error_msg for word in ["search", "no results"]):
            return "search_failure"
        elif any(word in error_msg for word in ["analysis", "calculate"]):
            return "analysis_failure"
        else:
            return "unknown_error"
    
    def _get_dominant_error_type(self, error_types: Dict[str, int]) -> str:
        """Récupère le type d'erreur dominant."""
        if not error_types:
            return "unknown_error"
        
        return max(error_types.items(), key=lambda x: x[1])[0]
    
    async def _recover_search_failure(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """Récupère d'un échec de recherche."""
        logger.info("🔍 Récupération: échec de recherche")
        
        return {
            "action": "retry_with_alternative",
            "reasoning": (
                "Échec de recherche détecté. "
                "Stratégie: utiliser des termes de recherche alternatifs et "
                "élargir la recherche à plus de sources."
            ),
            "confidence": 0.8,
            "modifications": {
                "expand_search_terms": True,
                "use_alternative_engines": True,
                "increase_max_results": True
            }
        }
    
    async def _recover_scraping_failure(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """Récupère d'un échec de scraping."""
        logger.info("🕷️  Récupération: échec de scraping")
        
        return {
            "action": "retry_with_alternative",
            "reasoning": (
                "Échec de scraping détecté. "
                "Stratégie: utiliser des sélecteurs alternatifs, "
                "activer le mode JavaScript, ou contourner les protections anti-bot."
            ),
            "confidence": 0.75,
            "modifications": {
                "use_alternative_selectors": True,
                "enable_javascript": True,
                "add_delay": True,
                "rotate_user_agent": True
            }
        }
    
    async def _recover_network_timeout(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """Récupère d'un timeout réseau."""
        logger.info("🌐 Récupération: timeout réseau")
        
        return {
            "action": "retry",
            "reasoning": (
                "Timeout réseau détecté. "
                "Stratégie: augmenter le timeout, ajouter un délai entre requêtes, "
                "et réessayer avec backoff exponentiel."
            ),
            "confidence": 0.85,
            "modifications": {
                "increase_timeout": True,
                "add_backoff": True,
                "reduce_concurrency": True
            }
        }
    
    async def _recover_parsing_error(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """Récupère d'une erreur de parsing."""
        logger.info("📄 Récupération: erreur de parsing")
        
        return {
            "action": "retry_with_alternative",
            "reasoning": (
                "Erreur de parsing détectée. "
                "Stratégie: utiliser un parser alternatif, "
                "nettoyer les données avant parsing, ou utiliser des patterns regex."
            ),
            "confidence": 0.7,
            "modifications": {
                "use_alternative_parser": True,
                "clean_html": True,
                "use_regex_fallback": True
            }
        }
    
    async def _recover_analysis_failure(
        self,
        errors: List[Dict[str, Any]],
        current_step: str
    ) -> Dict[str, Any]:
        """Récupère d'un échec d'analyse."""
        logger.info("📊 Récupération: échec d'analyse")
        
        return {
            "action": "skip_and_continue",
            "reasoning": (
                "Échec d'analyse détecté. "
                "Stratégie: continuer avec les données partielles disponibles "
                "et générer un rapport avec les informations collectées."
            ),
            "confidence": 0.6,
            "modifications": {
                "use_partial_data": True,
                "simplify_analysis": True,
                "skip_complex_calculations": True
            }
        }
    
    def log_recovery_attempt(
        self,
        error_type: str,
        recovery_action: str,
        success: bool
    ):
        """
        Log une tentative de récupération pour apprentissage futur.
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "error_type": error_type,
            "recovery_action": recovery_action,
            "success": success
        }
        
        logger.info(f"📝 Recovery log: {log_entry}")
        
        # TODO: Persister dans une base de données pour ML futur
        # Ce système pourrait apprendre quelles stratégies fonctionnent le mieux
