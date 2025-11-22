"""
Outil d'analyse de prix avec détection d'anomalies statistiques.
"""
from typing import List, Dict, Any
import numpy as np
from scipy import stats
from loguru import logger

from app.models.gpu_models import (
    GPUPriceAnalysis,
    PriceDataPoint,
    PriceAnomaly,
    GPUModel,
    GPUBrand,
    ScrapingResult
)


class AnalysisTool:
    """Outil d'analyse statistique de prix GPU."""
    
    def __init__(self):
        # Seuils de détection d'anomalies
        self.z_score_threshold = 2.5  # Z-score pour détecter les outliers
        self.iqr_multiplier = 1.5     # Multiplicateur IQR
        
        # Prix de référence approximatifs (à mettre à jour régulièrement)
        self.reference_prices = {
            "rtx 4090": {"min": 1600, "max": 2500, "avg": 2000},
            "rtx 4080": {"min": 1100, "max": 1600, "avg": 1300},
            "rtx 4070 ti": {"min": 750, "max": 1100, "avg": 900},
            "rtx 4070": {"min": 600, "max": 900, "avg": 700},
            "rtx 4060 ti": {"min": 400, "max": 600, "avg": 500},
            "rtx 4060": {"min": 300, "max": 500, "avg": 400},
            "rx 7900 xtx": {"min": 900, "max": 1400, "avg": 1100},
            "rx 7900 xt": {"min": 700, "max": 1100, "avg": 900},
            "rx 7800 xt": {"min": 500, "max": 800, "avg": 650},
            "rx 7700 xt": {"min": 400, "max": 650, "avg": 500},
        }
    
    async def analyze_prices(
        self,
        scraping_results: List[Dict[str, Any]],
        gpu_models: List[str]
    ) -> List[GPUPriceAnalysis]:
        """
        Analyse les prix scrapés pour chaque GPU.
        
        Args:
            scraping_results: Résultats du scraping
            gpu_models: Liste des modèles GPU
            
        Returns:
            Liste d'analyses de prix par GPU
        """
        logger.info(f"📊 Analyse de {len(gpu_models)} GPU")
        
        analyses = []
        
        for gpu_model in gpu_models:
            # Filtrer les résultats pour ce GPU
            gpu_results = self._filter_results_for_gpu(scraping_results, gpu_model)
            
            if not gpu_results:
                logger.warning(f"⚠️ Aucun prix trouvé pour {gpu_model}")
                continue
            
            # Créer l'analyse
            analysis = await self._analyze_single_gpu(gpu_model, gpu_results)
            analyses.append(analysis)
        
        logger.info(f"✅ {len(analyses)} analyses générées")
        return analyses
    
    def _filter_results_for_gpu(
        self,
        results: List[Dict[str, Any]],
        gpu_model: str
    ) -> List[PriceDataPoint]:
        """Filtre les résultats de scraping pour un GPU spécifique."""
        filtered_prices = []
        
        for result in results:
            if not result.get("success"):
                continue
            
            if result.get("gpu_model", "").lower() != gpu_model.lower():
                continue
            
            data = result.get("data", [])
            if isinstance(data, list):
                filtered_prices.extend(data)
        
        return filtered_prices
    
    async def _analyze_single_gpu(
        self,
        gpu_model: str,
        prices: List[PriceDataPoint]
    ) -> GPUPriceAnalysis:
        """Analyse les prix pour un seul GPU."""
        
        # Créer le modèle GPU
        gpu = self._parse_gpu_model(gpu_model)
        
        # Créer l'analyse
        analysis = GPUPriceAnalysis(
            gpu_model=gpu,
            prices=prices
        )
        
        # Calculer les statistiques
        analysis.calculate_statistics()
        
        logger.info(
            f"📈 {gpu_model}: "
            f"min={analysis.min_price}€, "
            f"avg={analysis.avg_price:.2f}€, "
            f"max={analysis.max_price}€"
        )
        
        return analysis
    
    def _parse_gpu_model(self, model_name: str) -> GPUModel:
        """Parse un nom de modèle GPU."""
        model_lower = model_name.lower()
        
        # Détecter la marque
        if "rtx" in model_lower or "gtx" in model_lower or "nvidia" in model_lower:
            brand = GPUBrand.NVIDIA
        elif "rx" in model_lower or "amd" in model_lower or "radeon" in model_lower:
            brand = GPUBrand.AMD
        elif "arc" in model_lower or "intel" in model_lower:
            brand = GPUBrand.INTEL
        else:
            brand = GPUBrand.NVIDIA  # Par défaut
        
        return GPUModel(
            model_name=model_name,
            brand=brand
        )
    
    async def detect_anomalies(
        self,
        analysis: GPUPriceAnalysis
    ) -> List[PriceAnomaly]:
        """
        Détecte les anomalies de prix dans une analyse.
        
        Utilise plusieurs méthodes:
        1. Z-score (outliers statistiques)
        2. IQR (Interquartile Range)
        3. Comparaison avec prix de référence
        4. Variance excessive
        """
        anomalies = []
        
        if len(analysis.prices) < 3:
            logger.warning(f"⚠️ Pas assez de données pour {analysis.gpu_model.model_name}")
            return anomalies
        
        prices = [p.price for p in analysis.prices]
        
        # 1. Détection par Z-score
        z_score_anomalies = self._detect_zscore_anomalies(prices, analysis)
        anomalies.extend(z_score_anomalies)
        
        # 2. Détection par IQR
        iqr_anomalies = self._detect_iqr_anomalies(prices, analysis)
        anomalies.extend(iqr_anomalies)
        
        # 3. Comparaison avec prix de référence
        reference_anomalies = self._detect_reference_anomalies(analysis)
        anomalies.extend(reference_anomalies)
        
        # 4. Détection de variance excessive
        variance_anomalies = self._detect_high_variance(analysis)
        anomalies.extend(variance_anomalies)
        
        # Dédupliquer les anomalies
        unique_anomalies = self._deduplicate_anomalies(anomalies)
        
        logger.info(
            f"🚨 {len(unique_anomalies)} anomalies détectées pour "
            f"{analysis.gpu_model.model_name}"
        )
        
        return unique_anomalies
    
    def _detect_zscore_anomalies(
        self,
        prices: List[float],
        analysis: GPUPriceAnalysis
    ) -> List[PriceAnomaly]:
        """Détecte les anomalies par Z-score."""
        anomalies = []
        
        if analysis.std_dev is None or analysis.std_dev == 0:
            return anomalies
        
        mean = analysis.avg_price
        std = analysis.std_dev
        
        for price_point in analysis.prices:
            z_score = abs(price_point.price - mean) / std
            
            if z_score > self.z_score_threshold:
                severity = "high" if z_score > 3 else "medium"
                
                anomaly = PriceAnomaly(
                    anomaly_type="statistical_outlier",
                    severity=severity,
                    description=(
                        f"Prix de {price_point.price}€ est un outlier statistique "
                        f"(Z-score: {z_score:.2f})"
                    ),
                    affected_source=price_point.source_name,
                    suggested_action="Vérifier la validité du prix sur le site source",
                    confidence=min(0.9, z_score / 4)
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _detect_iqr_anomalies(
        self,
        prices: List[float],
        analysis: GPUPriceAnalysis
    ) -> List[PriceAnomaly]:
        """Détecte les anomalies par IQR (Interquartile Range)."""
        anomalies = []
        
        if len(prices) < 4:
            return anomalies
        
        q1 = np.percentile(prices, 25)
        q3 = np.percentile(prices, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - (self.iqr_multiplier * iqr)
        upper_bound = q3 + (self.iqr_multiplier * iqr)
        
        for price_point in analysis.prices:
            if price_point.price < lower_bound or price_point.price > upper_bound:
                
                if price_point.price < lower_bound:
                    description = (
                        f"Prix anormalement bas: {price_point.price}€ "
                        f"(seuil: {lower_bound:.2f}€)"
                    )
                    action = "Vérifier s'il s'agit d'une promotion ou d'une erreur"
                else:
                    description = (
                        f"Prix anormalement élevé: {price_point.price}€ "
                        f"(seuil: {upper_bound:.2f}€)"
                    )
                    action = "Vérifier si le produit est surévalué ou rare"
                
                anomaly = PriceAnomaly(
                    anomaly_type="iqr_outlier",
                    severity="medium",
                    description=description,
                    affected_source=price_point.source_name,
                    suggested_action=action,
                    confidence=0.85
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _detect_reference_anomalies(
        self,
        analysis: GPUPriceAnalysis
    ) -> List[PriceAnomaly]:
        """Compare avec les prix de référence."""
        anomalies = []
        
        # Chercher le prix de référence
        model_key = analysis.gpu_model.model_name.lower()
        reference = None
        
        # Recherche approximative
        for key, ref_prices in self.reference_prices.items():
            if key in model_key:
                reference = ref_prices
                break
        
        if not reference:
            return anomalies
        
        # Vérifier chaque prix
        for price_point in analysis.prices:
            if price_point.price < reference["min"] * 0.7:
                anomaly = PriceAnomaly(
                    anomaly_type="below_market_price",
                    severity="high",
                    description=(
                        f"Prix {price_point.price}€ très en dessous du marché "
                        f"(référence: {reference['min']}€)"
                    ),
                    affected_source=price_point.source_name,
                    suggested_action=(
                        "Vérifier l'authenticité du produit et les conditions de vente"
                    ),
                    confidence=0.9
                )
                anomalies.append(anomaly)
            
            elif price_point.price > reference["max"] * 1.3:
                anomaly = PriceAnomaly(
                    anomaly_type="above_market_price",
                    severity="medium",
                    description=(
                        f"Prix {price_point.price}€ bien au-dessus du marché "
                        f"(référence: {reference['max']}€)"
                    ),
                    affected_source=price_point.source_name,
                    suggested_action="Chercher des alternatives moins chères",
                    confidence=0.85
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _detect_high_variance(
        self,
        analysis: GPUPriceAnalysis
    ) -> List[PriceAnomaly]:
        """Détecte une variance excessive dans les prix."""
        anomalies = []
        
        if analysis.std_dev is None or analysis.avg_price is None:
            return anomalies
        
        # Coefficient de variation (CV)
        cv = (analysis.std_dev / analysis.avg_price) * 100
        
        # Si le CV est supérieur à 20%, c'est suspect
        if cv > 20:
            anomaly = PriceAnomaly(
                anomaly_type="high_price_variance",
                severity="low",
                description=(
                    f"Forte variance dans les prix (CV: {cv:.1f}%). "
                    f"Écart-type: {analysis.std_dev:.2f}€"
                ),
                affected_source="Ensemble du marché",
                suggested_action=(
                    "Analyser les raisons de cette dispersion "
                    "(promotions, versions différentes, etc.)"
                ),
                confidence=0.7
            )
            anomalies.append(anomaly)
        
        return anomalies
    
    def _deduplicate_anomalies(
        self,
        anomalies: List[PriceAnomaly]
    ) -> List[PriceAnomaly]:
        """Déduplique les anomalies similaires."""
        # Grouper par source et type
        seen = set()
        unique = []
        
        for anomaly in anomalies:
            key = (anomaly.anomaly_type, anomaly.affected_source)
            if key not in seen:
                seen.add(key)
                unique.append(anomaly)
        
        return unique
    
    def generate_summary(self, analyses: List[GPUPriceAnalysis]) -> str:
        """Génère un résumé textuel des analyses."""
        if not analyses:
            return "Aucune analyse disponible."
        
        summary_parts = []
        
        # Résumé global
        total_sources = sum(a.sources_count for a in analyses)
        total_anomalies = sum(len(a.anomalies) for a in analyses)
        
        summary_parts.append(
            f"📊 Analyse de {len(analyses)} GPU à partir de {total_sources} sources."
        )
        summary_parts.append(f"🚨 {total_anomalies} anomalies détectées.\n")
        
        # Résumé par GPU
        for analysis in analyses:
            summary_parts.append(
                f"\n🎮 {analysis.gpu_model.model_name}:\n"
                f"  • Prix moyen: {analysis.avg_price:.2f}€\n"
                f"  • Fourchette: {analysis.min_price:.2f}€ - {analysis.max_price:.2f}€\n"
                f"  • Sources: {analysis.sources_count}\n"
            )
            
            if analysis.anomalies:
                summary_parts.append(f"  • Anomalies: {len(analysis.anomalies)}")
                for anomaly in analysis.anomalies[:2]:  # Max 2 anomalies par GPU
                    summary_parts.append(f"    - {anomaly.description}")
        
        return "\n".join(summary_parts)
