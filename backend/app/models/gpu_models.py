"""
Modèles de données pour l'analyse de prix GPU.
"""
from pydantic import BaseModel, Field, HttpUrl, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class GPUBrand(str, Enum):
    """Marques de GPU."""
    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"


class GPUSeries(str, Enum):
    """Séries de GPU."""
    RTX_40 = "rtx_40"
    RTX_30 = "rtx_30"
    RX_7000 = "rx_7000"
    RX_6000 = "rx_6000"
    ARC = "arc"


class PriceDataPoint(BaseModel):
    """Point de données de prix."""
    source_name: str = Field(..., description="Nom du site source")
    source_url: str = Field(..., description="URL de la source")
    price: float = Field(..., description="Prix en euros", gt=0)
    currency: str = Field(default="EUR", description="Devise")
    stock_status: Optional[str] = Field(None, description="En stock, rupture, etc.")
    shipping_cost: Optional[float] = Field(None, description="Frais de livraison")
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    
    @property
    def total_price(self) -> float:
        """Prix total incluant la livraison."""
        return self.price + (self.shipping_cost or 0)


class GPUModel(BaseModel):
    """Modèle de GPU."""
    model_name: str = Field(..., description="Nom du modèle (ex: RTX 4090)")
    brand: GPUBrand
    series: Optional[GPUSeries] = None
    vram: Optional[int] = Field(None, description="VRAM en GB")
    tdp: Optional[int] = Field(None, description="TDP en watts")
    manufacturer: Optional[str] = Field(None, description="Fabricant (ASUS, MSI, etc.)")


class PriceAnomaly(BaseModel):
    """Anomalie de prix détectée."""
    anomaly_type: str = Field(..., description="Type d'anomalie")
    severity: str = Field(..., description="Gravité: low, medium, high")
    description: str = Field(..., description="Description de l'anomalie")
    affected_source: str = Field(..., description="Source affectée")
    suggested_action: str = Field(..., description="Action suggérée")
    confidence: float = Field(..., ge=0, le=1, description="Confiance dans la détection")


class ScrapingResult(BaseModel):
    """Résultat d'un scraping."""
    url: str
    success: bool
    data: Optional[List[PriceDataPoint]] = None
    error: Optional[str] = None
    duration: float = Field(..., description="Durée en secondes")
    retry_count: int = Field(default=0, description="Nombre de retries")


class GPUPriceAnalysis(BaseModel):
    """Analyse complète des prix d'un GPU."""
    gpu_model: GPUModel
    prices: List[PriceDataPoint] = Field(default_factory=list)
    
    # Statistiques
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    avg_price: Optional[float] = None
    median_price: Optional[float] = None
    std_dev: Optional[float] = None
    
    # Anomalies
    anomalies: List[PriceAnomaly] = Field(default_factory=list)
    
    # Métadonnées
    sources_count: int = Field(default=0, description="Nombre de sources")
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    def calculate_statistics(self):
        """Calcule les statistiques de prix."""
        if not self.prices:
            return
        
        price_values = [p.price for p in self.prices]
        
        self.min_price = min(price_values)
        self.max_price = max(price_values)
        self.avg_price = sum(price_values) / len(price_values)
        
        # Médiane
        sorted_prices = sorted(price_values)
        n = len(sorted_prices)
        if n % 2 == 0:
            self.median_price = (sorted_prices[n//2-1] + sorted_prices[n//2]) / 2
        else:
            self.median_price = sorted_prices[n//2]
        
        # Écart-type
        if len(price_values) > 1:
            mean = self.avg_price
            variance = sum((x - mean) ** 2 for x in price_values) / len(price_values)
            self.std_dev = variance ** 0.5
        
        self.sources_count = len(self.prices)


class AnalysisRequest(BaseModel):
    """Requête d'analyse de prix GPU."""
    query: str = Field(..., description="Requête utilisateur")
    gpu_models: Optional[List[str]] = Field(
        None, 
        description="Modèles GPU spécifiques à analyser"
    )
    max_sources: int = Field(
        default=7, 
        ge=3, 
        le=15, 
        description="Nombre maximum de sources à scraper"
    )
    include_shipping: bool = Field(
        default=True, 
        description="Inclure les frais de port"
    )
    generate_pdf: bool = Field(
        default=True, 
        description="Générer un rapport PDF"
    )
    generate_charts: bool = Field(
        default=True, 
        description="Générer des graphiques"
    )


class AnalysisProgress(BaseModel):
    """Progression de l'analyse."""
    analysis_id: str
    status: str = Field(..., description="searching, scraping, analyzing, generating, completed, failed")
    progress: float = Field(..., ge=0, le=100, description="Progression en %")
    current_step: str = Field(..., description="Étape actuelle")
    sites_found: Optional[int] = None
    sites_scraped: Optional[int] = None
    sites_total: Optional[int] = None
    message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AnalysisReport(BaseModel):
    """Rapport d'analyse complet."""
    analysis_id: str
    query: str
    analyses: List[GPUPriceAnalysis] = Field(default_factory=list)
    
    # Métadonnées
    total_sources: int = Field(default=0)
    successful_scrapes: int = Field(default=0)
    failed_scrapes: int = Field(default=0)
    
    # Fichiers générés
    pdf_path: Optional[str] = None
    charts_paths: List[str] = Field(default_factory=list)
    
    # Résumé
    summary: str = Field(default="", description="Résumé exécutif")
    recommendations: List[str] = Field(default_factory=list)
    
    # Timestamps
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration: Optional[float] = None  # en secondes
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class WebSocketMessage(BaseModel):
    """Message WebSocket."""
    type: str = Field(..., description="Type de message")
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentDecision(BaseModel):
    """Décision prise par l'agent."""
    decision_type: str = Field(..., description="Type de décision")
    reasoning: str = Field(..., description="Raisonnement")
    action: str = Field(..., description="Action à effectuer")
    confidence: float = Field(..., ge=0, le=1, description="Confiance")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
