"""
Outil de génération de graphiques pour visualiser les prix GPU.
"""
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Backend non-interactif
import seaborn as sns
from typing import List
from pathlib import Path
from loguru import logger

from app.models.gpu_models import GPUPriceAnalysis


class ChartTool:
    """Génère des graphiques pour l'analyse de prix."""
    
    def __init__(self):
        self.output_dir = Path("/tmp/gpu_charts")
        self.output_dir.mkdir(exist_ok=True)
        
        # Style des graphiques
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (12, 6)
    
    async def generate_charts(
        self,
        analyses: List[GPUPriceAnalysis],
        analysis_id: str
    ) -> List[str]:
        """
        Génère tous les graphiques pour une analyse.
        
        Returns:
            Liste des chemins vers les fichiers générés
        """
        logger.info(f"📈 Génération de graphiques pour {analysis_id}")
        
        charts = []
        
        try:
            # 1. Graphique comparatif des prix moyens
            chart1 = await self._generate_price_comparison(analyses, analysis_id)
            charts.append(chart1)
            
            # 2. Distribution des prix par GPU
            chart2 = await self._generate_price_distribution(analyses, analysis_id)
            charts.append(chart2)
            
            # 3. Graphique des fourchettes de prix
            chart3 = await self._generate_price_ranges(analyses, analysis_id)
            charts.append(chart3)
            
            logger.info(f"✅ {len(charts)} graphiques générés")
            
        except Exception as e:
            logger.error(f"❌ Erreur génération graphiques: {e}")
        
        return charts
    
    async def _generate_price_comparison(
        self,
        analyses: List[GPUPriceAnalysis],
        analysis_id: str
    ) -> str:
        """Graphique comparatif des prix moyens."""
        
        fig, ax = plt.subplots()
        
        # Données
        models = [a.gpu_model.model_name for a in analyses]
        avg_prices = [a.avg_price or 0 for a in analyses]
        
        # Barres
        bars = ax.bar(models, avg_prices, color='steelblue', alpha=0.7)
        
        # Labels
        ax.set_xlabel('Modèles GPU', fontsize=12, fontweight='bold')
        ax.set_ylabel('Prix Moyen (€)', fontsize=12, fontweight='bold')
        ax.set_title('Comparaison des Prix Moyens', fontsize=14, fontweight='bold')
        
        # Rotation des labels
        plt.xticks(rotation=45, ha='right')
        
        # Valeurs sur les barres
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width()/2., height,
                f'{height:.0f}€',
                ha='center', va='bottom'
            )
        
        plt.tight_layout()
        
        # Sauvegarder
        output_path = self.output_dir / f"{analysis_id}_comparison.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return str(output_path)
    
    async def _generate_price_distribution(
        self,
        analyses: List[GPUPriceAnalysis],
        analysis_id: str
    ) -> str:
        """Distribution des prix pour chaque GPU."""
        
        fig, axes = plt.subplots(len(analyses), 1, figsize=(10, 4 * len(analyses)))
        
        if len(analyses) == 1:
            axes = [axes]
        
        for idx, analysis in enumerate(analyses):
            ax = axes[idx]
            
            prices = [p.price for p in analysis.prices]
            
            if prices:
                ax.hist(prices, bins=min(10, len(prices)), 
                       color='skyblue', edgecolor='black', alpha=0.7)
                
                # Ligne de la moyenne
                avg = analysis.avg_price
                ax.axvline(avg, color='red', linestyle='--', 
                          label=f'Moyenne: {avg:.2f}€')
                
                ax.set_xlabel('Prix (€)')
                ax.set_ylabel('Fréquence')
                ax.set_title(f'Distribution des Prix - {analysis.gpu_model.model_name}')
                ax.legend()
        
        plt.tight_layout()
        
        output_path = self.output_dir / f"{analysis_id}_distribution.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return str(output_path)
    
    async def _generate_price_ranges(
        self,
        analyses: List[GPUPriceAnalysis],
        analysis_id: str
    ) -> str:
        """Graphique des fourchettes de prix."""
        
        fig, ax = plt.subplots()
        
        models = [a.gpu_model.model_name for a in analyses]
        mins = [a.min_price or 0 for a in analyses]
        maxs = [a.max_price or 0 for a in analyses]
        avgs = [a.avg_price or 0 for a in analyses]
        
        y_pos = range(len(models))
        
        # Lignes horizontales pour les fourchettes
        for i, (min_price, max_price) in enumerate(zip(mins, maxs)):
            ax.plot([min_price, max_price], [i, i], 'o-', 
                   color='steelblue', linewidth=2, markersize=8)
        
        # Points pour les moyennes
        ax.scatter(avgs, y_pos, color='red', s=100, zorder=5, 
                  label='Prix Moyen', marker='D')
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(models)
        ax.set_xlabel('Prix (€)', fontsize=12, fontweight='bold')
        ax.set_title('Fourchettes de Prix', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        output_path = self.output_dir / f"{analysis_id}_ranges.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        return str(output_path)
