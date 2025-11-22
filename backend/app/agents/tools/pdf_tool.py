"""
Outil de génération de rapports PDF professionnels.
"""
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
from pathlib import Path
from typing import List
from loguru import logger

from app.models.gpu_models import GPUPriceAnalysis, AgentDecision


class PDFTool:
    """Génère des rapports PDF professionnels."""
    
    def __init__(self):
        self.output_dir = Path("/tmp/gpu_reports")
        self.output_dir.mkdir(exist_ok=True)
        
        # Styles
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a237e'),
            alignment=TA_CENTER,
            spaceAfter=30
        )
        self.heading_style = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#283593'),
            spaceAfter=12
        )
    
    async def generate_report(
        self,
        analysis_id: str,
        analyses: List[GPUPriceAnalysis],
        charts: List[str],
        decisions: List[AgentDecision]
    ) -> str:
        """
        Génère un rapport PDF complet.
        
        Returns:
            Chemin vers le fichier PDF généré
        """
        logger.info(f"📄 Génération du rapport PDF pour {analysis_id}")
        
        output_path = self.output_dir / f"rapport_{analysis_id}.pdf"
        
        # Créer le document
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Construire le contenu
        story = []
        
        # Page de garde
        story.extend(self._create_cover_page(analysis_id))
        story.append(PageBreak())
        
        # Résumé exécutif
        story.extend(self._create_executive_summary(analyses))
        story.append(PageBreak())
        
        # Analyses détaillées
        for analysis in analyses:
            story.extend(self._create_gpu_analysis_section(analysis))
            story.append(Spacer(1, 0.3*inch))
        
        story.append(PageBreak())
        
        # Graphiques
        if charts:
            story.extend(self._create_charts_section(charts))
            story.append(PageBreak())
        
        # Détection d'anomalies
        story.extend(self._create_anomalies_section(analyses))
        story.append(PageBreak())
        
        # Recommandations
        story.extend(self._create_recommendations_section(analyses))
        
        # Générer le PDF
        doc.build(story)
        
        logger.info(f"✅ Rapport PDF généré: {output_path}")
        
        return str(output_path)
    
    def _create_cover_page(self, analysis_id: str) -> List:
        """Crée la page de garde."""
        elements = []
        
        elements.append(Spacer(1, 2*inch))
        
        title = Paragraph(
            "📊 Rapport d'Analyse de Prix GPU",
            self.title_style
        )
        elements.append(title)
        elements.append(Spacer(1, 0.5*inch))
        
        subtitle = Paragraph(
            f"Analyse #{analysis_id[:8]}",
            self.styles['Normal']
        )
        elements.append(subtitle)
        elements.append(Spacer(1, 0.3*inch))
        
        date_text = Paragraph(
            f"Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
            self.styles['Normal']
        )
        elements.append(date_text)
        
        return elements
    
    def _create_executive_summary(
        self,
        analyses: List[GPUPriceAnalysis]
    ) -> List:
        """Crée le résumé exécutif."""
        elements = []
        
        heading = Paragraph("📌 Résumé Exécutif", self.heading_style)
        elements.append(heading)
        elements.append(Spacer(1, 0.2*inch))
        
        # Statistiques globales
        total_sources = sum(a.sources_count for a in analyses)
        total_anomalies = sum(len(a.anomalies) for a in analyses)
        
        summary_text = f"""
        <b>Nombre de GPU analysés:</b> {len(analyses)}<br/>
        <b>Sources consultées:</b> {total_sources}<br/>
        <b>Anomalies détectées:</b> {total_anomalies}<br/>
        <br/>
        Ce rapport présente une analyse détaillée des prix des cartes graphiques 
        actuellement disponibles sur le marché français. L'analyse inclut des 
        statistiques descriptives, la détection d'anomalies de prix, et des 
        recommandations d'achat.
        """
        
        summary = Paragraph(summary_text, self.styles['Normal'])
        elements.append(summary)
        elements.append(Spacer(1, 0.3*inch))
        
        return elements
    
    def _create_gpu_analysis_section(
        self,
        analysis: GPUPriceAnalysis
    ) -> List:
        """Crée une section d'analyse pour un GPU."""
        elements = []
        
        # Titre
        title = Paragraph(
            f"🎮 {analysis.gpu_model.model_name}",
            self.heading_style
        )
        elements.append(title)
        elements.append(Spacer(1, 0.1*inch))
        
        # Tableau des statistiques
        if analysis.avg_price:
            data = [
                ['Statistique', 'Valeur'],
                ['Prix Minimum', f"{analysis.min_price:.2f} €"],
                ['Prix Maximum', f"{analysis.max_price:.2f} €"],
                ['Prix Moyen', f"{analysis.avg_price:.2f} €"],
                ['Prix Médian', f"{analysis.median_price:.2f} €"],
                ['Écart-type', f"{analysis.std_dev:.2f} €" if analysis.std_dev else 'N/A'],
                ['Sources', str(analysis.sources_count)]
            ]
            
            table = Table(data, colWidths=[2.5*inch, 2*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _create_charts_section(self, charts: List[str]) -> List:
        """Crée la section avec les graphiques."""
        elements = []
        
        heading = Paragraph("📈 Visualisations", self.heading_style)
        elements.append(heading)
        elements.append(Spacer(1, 0.2*inch))
        
        for chart_path in charts:
            try:
                img = Image(chart_path, width=6*inch, height=3*inch)
                elements.append(img)
                elements.append(Spacer(1, 0.3*inch))
            except Exception as e:
                logger.error(f"❌ Erreur chargement graphique {chart_path}: {e}")
        
        return elements
    
    def _create_anomalies_section(
        self,
        analyses: List[GPUPriceAnalysis]
    ) -> List:
        """Crée la section des anomalies."""
        elements = []
        
        heading = Paragraph("🚨 Anomalies Détectées", self.heading_style)
        elements.append(heading)
        elements.append(Spacer(1, 0.2*inch))
        
        has_anomalies = False
        
        for analysis in analyses:
            if analysis.anomalies:
                has_anomalies = True
                
                gpu_title = Paragraph(
                    f"<b>{analysis.gpu_model.model_name}:</b>",
                    self.styles['Normal']
                )
                elements.append(gpu_title)
                elements.append(Spacer(1, 0.1*inch))
                
                for anomaly in analysis.anomalies:
                    anomaly_text = f"""
                    • <b>{anomaly.anomaly_type}</b> ({anomaly.severity})<br/>
                      {anomaly.description}<br/>
                      <i>Action suggérée: {anomaly.suggested_action}</i>
                    """
                    
                    anomaly_para = Paragraph(anomaly_text, self.styles['Normal'])
                    elements.append(anomaly_para)
                    elements.append(Spacer(1, 0.1*inch))
        
        if not has_anomalies:
            no_anomaly = Paragraph(
                "✅ Aucune anomalie majeure détectée.",
                self.styles['Normal']
            )
            elements.append(no_anomaly)
        
        return elements
    
    def _create_recommendations_section(
        self,
        analyses: List[GPUPriceAnalysis]
    ) -> List:
        """Crée la section des recommandations."""
        elements = []
        
        heading = Paragraph("💡 Recommandations", self.heading_style)
        elements.append(heading)
        elements.append(Spacer(1, 0.2*inch))
        
        # Trouver le meilleur rapport qualité/prix
        best_value = None
        best_value_ratio = float('inf')
        
        for analysis in analyses:
            if analysis.min_price and analysis.min_price > 0:
                # Ratio basique (à améliorer avec des specs réelles)
                if analysis.min_price < best_value_ratio:
                    best_value_ratio = analysis.min_price
                    best_value = analysis
        
        recommendations = []
        
        if best_value:
            recommendations.append(
                f"<b>Meilleur prix:</b> {best_value.gpu_model.model_name} "
                f"à partir de {best_value.min_price:.2f}€"
            )
        
        recommendations.append(
            "<b>Conseil général:</b> Comparez toujours plusieurs sources avant d'acheter."
        )
        
        recommendations.append(
            "<b>Vérifications:</b> Assurez-vous de la disponibilité réelle du stock "
            "et des conditions de garantie."
        )
        
        for rec in recommendations:
            rec_para = Paragraph(f"• {rec}", self.styles['Normal'])
            elements.append(rec_para)
            elements.append(Spacer(1, 0.1*inch))
        
        return elements
