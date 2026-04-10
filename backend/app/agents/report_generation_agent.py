"""
Report Generation Agent - Generates CEO and technical reports

This agent is responsible for:
1. Generating CEO-level executive reports
2. Generating technical reports for engineering teams
3. Ensuring explainability and data traceability
4. Exporting to PDF and JSON formats
5. Including visualizations and recommendations
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
import logging
import json
import os
from pathlib import Path

from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

from app.models.repository import Repository as RepoModel
from app.models.health_score import HealthScore
from app.models.risk_prediction import RiskPrediction
from app.models.business_impact import BusinessImpact
from app.models.test_coverage import TestCoverage
from app.models.deployment_event import DeploymentEvent
from app.models.report import Report

logger = logging.getLogger(__name__)


class ReportGenerationInput:
    """Input data for report generation agent"""
    def __init__(
        self,
        repo_id: UUID,
        health_score: float,
        risk_predictions: list,
        business_impact: dict,
        test_intelligence: dict,
        deployment_intelligence: dict,
        report_type: str
    ):
        self.repo_id = repo_id
        self.health_score = health_score
        self.risk_predictions = risk_predictions
        self.business_impact = business_impact
        self.test_intelligence = test_intelligence
        self.deployment_intelligence = deployment_intelligence
        self.report_type = report_type


class ReportGenerationOutput:
    """Output data from report generation agent"""
    def __init__(
        self,
        report_id: UUID,
        report_type: str,
        generated_at: datetime,
        pdf_url: str,
        json_url: str,
        summary: str
    ):
        self.report_id = report_id
        self.report_type = report_type
        self.generated_at = generated_at
        self.pdf_url = pdf_url
        self.json_url = json_url
        self.summary = summary


class ReportGenerationAgent:
    """
    Agent for generating CEO and technical reports
    
    Report types:
    - CEO: Executive summary with business impact
    - Technical: Detailed technical analysis for engineering teams
    """
    
    def __init__(self, db: Session, reports_dir: str = "reports"):
        self.db = db
        self.name = "Report Generation Agent"
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(exist_ok=True)
    
    def run(self, input_data: ReportGenerationInput) -> ReportGenerationOutput:
        """
        Execute the report generation process
        
        Args:
            input_data: ReportGenerationInput with report data
            
        Returns:
            ReportGenerationOutput with report URLs
        """
        logger.info(
            f"Starting report generation for repo {input_data.repo_id}, "
            f"type: {input_data.report_type}"
        )
        
        # Get repository
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == input_data.repo_id
        ).first()
        
        if not repo:
            raise ValueError(f"Repository {input_data.repo_id} not found")
        
        # Gather data
        report_data = self._gather_report_data(input_data.repo_id)
        
        # Generate report content based on type
        if input_data.report_type == 'ceo':
            content = self._generate_ceo_report(repo, report_data)
        elif input_data.report_type == 'technical':
            content = self._generate_technical_report(repo, report_data)
        else:
            raise ValueError(f"Invalid report type: {input_data.report_type}")
        
        # Generate unique filename
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        filename_base = f"{repo.name}_{input_data.report_type}_{timestamp}"
        
        # Export to JSON
        json_path = self.reports_dir / f"{filename_base}.json"
        self._export_json(content, json_path)
        
        # Export to PDF
        pdf_path = self.reports_dir / f"{filename_base}.pdf"
        self._export_pdf(content, pdf_path, input_data.report_type)
        
        # Generate summary
        summary = self._generate_summary(content, input_data.report_type)
        
        # Store report record in database
        report = Report(
            repo_id=input_data.repo_id,
            report_type=input_data.report_type,
            pdf_path=str(pdf_path),
            json_path=str(json_path),
            summary=summary,
            generated_at=datetime.utcnow()
        )
        self.db.add(report)
        self.db.commit()
        
        logger.info(f"Report generation complete: {report.id}")
        
        return ReportGenerationOutput(
            report_id=report.id,
            report_type=input_data.report_type,
            generated_at=report.generated_at,
            pdf_url=f"/api/v1/reports/{report.id}/download?format=pdf",
            json_url=f"/api/v1/reports/{report.id}/download?format=json",
            summary=summary
        )
    
    def _gather_report_data(self, repo_id: UUID) -> dict:
        """Gather all data needed for report generation"""
        # Get repository
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == repo_id
        ).first()
        
        # Get health scores
        health_scores = self.db.query(HealthScore).filter(
            HealthScore.repo_id == repo_id
        ).order_by(HealthScore.calculated_at.desc()).limit(10).all()
        
        # Get risk predictions
        risk_predictions = self.db.query(RiskPrediction).filter(
            RiskPrediction.repo_id == repo_id
        ).order_by(RiskPrediction.risk_score.desc()).limit(10).all()
        
        # Get business impact
        business_impact = self.db.query(BusinessImpact).filter(
            BusinessImpact.repo_id == repo_id
        ).order_by(BusinessImpact.calculated_at.desc()).first()
        
        # Get test coverage
        test_coverage = self.db.query(TestCoverage).filter(
            TestCoverage.repo_id == repo_id
        ).all()
        
        # Get deployment events
        deployment_events = self.db.query(DeploymentEvent).filter(
            DeploymentEvent.repo_id == repo_id
        ).order_by(DeploymentEvent.deployed_at.desc()).limit(20).all()
        
        return {
            'repository': repo,
            'health_scores': health_scores,
            'risk_predictions': risk_predictions,
            'business_impact': business_impact,
            'test_coverage': test_coverage,
            'deployment_events': deployment_events
        }
    
    def _generate_ceo_report(self, repo: RepoModel, data: dict) -> dict:
        """
        Generate CEO-level executive report
        
        Includes:
        - Overall health summary
        - Top risks with business impact
        - Financial projections
        - Key recommendations
        """
        health_scores = data['health_scores']
        risk_predictions = data['risk_predictions']
        business_impact = data['business_impact']
        
        # Calculate overall health
        overall_health = repo.health_score or 50.0
        health_status = "Healthy" if overall_health >= 70 else "At Risk" if overall_health >= 40 else "Critical"
        
        # Get top 5 risks
        top_risks = risk_predictions[:5]
        
        # Get financial projections
        if business_impact:
            total_cost = business_impact.total_risk_cost
            cost_90d = (
                business_impact.downtime_cost_90d +
                business_impact.bug_cost_90d +
                business_impact.delay_cost_90d
            )
        else:
            total_cost = 0
            cost_90d = 0
        
        # Generate recommendations
        recommendations = self._generate_ceo_recommendations(
            overall_health,
            top_risks,
            business_impact
        )
        
        return {
            'report_type': 'CEO Report',
            'repository': repo.name,
            'generated_at': datetime.utcnow().isoformat(),
            'executive_summary': {
                'overall_health': overall_health,
                'health_status': health_status,
                'total_risk_cost': total_cost,
                'projected_cost_90d': cost_90d,
                'high_risk_components': len([r for r in risk_predictions if r.risk_score >= 70])
            },
            'top_risks': [
                {
                    'component': r.component_name,
                    'risk_score': r.risk_score,
                    'failure_likelihood': r.failure_likelihood,
                    'explanation': r.explanation
                }
                for r in top_risks
            ],
            'financial_impact': {
                'downtime_cost_30d': business_impact.downtime_cost_30d if business_impact else 0,
                'downtime_cost_60d': business_impact.downtime_cost_60d if business_impact else 0,
                'downtime_cost_90d': business_impact.downtime_cost_90d if business_impact else 0,
                'bug_cost_90d': business_impact.bug_cost_90d if business_impact else 0,
                'delay_cost_90d': business_impact.delay_cost_90d if business_impact else 0
            },
            'recommendations': recommendations
        }
    
    def _generate_technical_report(self, repo: RepoModel, data: dict) -> dict:
        """
        Generate technical report for engineering teams
        
        Includes:
        - Component health breakdown
        - Detailed risk analysis
        - Test coverage analysis
        - Deployment metrics
        - Data traceability
        """
        health_scores = data['health_scores']
        risk_predictions = data['risk_predictions']
        test_coverage = data['test_coverage']
        deployment_events = data['deployment_events']
        
        # Calculate test coverage stats
        if test_coverage:
            total_lines = sum(c.lines_total for c in test_coverage)
            covered_lines = sum(c.lines_covered for c in test_coverage)
            overall_coverage = (covered_lines / total_lines * 100) if total_lines > 0 else 0
        else:
            overall_coverage = 0
        
        # Calculate deployment stats
        if deployment_events:
            successful = sum(1 for d in deployment_events if d.status == 'success')
            success_rate = (successful / len(deployment_events) * 100)
        else:
            success_rate = 0
        
        return {
            'report_type': 'Technical Report',
            'repository': repo.name,
            'generated_at': datetime.utcnow().isoformat(),
            'component_health': [
                {
                    'component': h.component_name,
                    'score': h.score,
                    'complexity_score': h.complexity_score,
                    'churn_score': h.churn_score,
                    'test_coverage_score': h.test_coverage_score,
                    'ownership_score': h.ownership_score,
                    'deployment_stability_score': h.deployment_stability_score
                }
                for h in health_scores
            ],
            'risk_analysis': [
                {
                    'component': r.component_name,
                    'risk_score': r.risk_score,
                    'failure_likelihood': r.failure_likelihood,
                    'confidence': r.confidence,
                    'contributing_factors': r.contributing_factors,
                    'data_sources': r.data_sources
                }
                for r in risk_predictions
            ],
            'test_coverage': {
                'overall_coverage': overall_coverage,
                'files_analyzed': len(test_coverage),
                'low_coverage_files': [
                    c.file_path for c in test_coverage
                    if c.coverage_percentage < 50
                ]
            },
            'deployment_metrics': {
                'total_deployments': len(deployment_events),
                'success_rate': success_rate,
                'recent_deployments': [
                    {
                        'environment': d.environment,
                        'status': d.status,
                        'deployed_at': d.deployed_at.isoformat()
                    }
                    for d in deployment_events[:10]
                ]
            }
        }
    
    def _generate_ceo_recommendations(
        self,
        overall_health: float,
        top_risks: list,
        business_impact: Optional[BusinessImpact]
    ) -> list[str]:
        """Generate actionable recommendations for CEO"""
        recommendations = []
        
        if overall_health < 40:
            recommendations.append(
                "URGENT: Overall system health is critical. Immediate action required to address technical debt."
            )
        elif overall_health < 70:
            recommendations.append(
                "System health is at risk. Recommend allocating resources to address top risk areas."
            )
        
        if top_risks:
            high_risk_count = len([r for r in top_risks if r.risk_score >= 70])
            if high_risk_count > 0:
                recommendations.append(
                    f"Address {high_risk_count} high-risk components to reduce failure likelihood."
                )
        
        if business_impact and business_impact.total_risk_cost > 100000:
            recommendations.append(
                f"Projected risk cost of ${business_impact.total_risk_cost:,.0f} over 90 days. "
                "Investing in technical debt reduction will provide significant ROI."
            )
        
        if not recommendations:
            recommendations.append(
                "System health is good. Continue monitoring and maintain current practices."
            )
        
        return recommendations
    
    def _export_json(self, content: dict, filepath: Path) -> None:
        """Export report content to JSON"""
        with open(filepath, 'w') as f:
            json.dump(content, f, indent=2, default=str)
    
    def _export_pdf(self, content: dict, filepath: Path, report_type: str) -> None:
        """Export report content to PDF"""
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30
        )
        story.append(Paragraph(content['report_type'], title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Repository name
        story.append(Paragraph(f"Repository: {content['repository']}", styles['Heading2']))
        story.append(Paragraph(f"Generated: {content['generated_at']}", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        if report_type == 'ceo':
            self._add_ceo_content_to_pdf(story, content, styles)
        else:
            self._add_technical_content_to_pdf(story, content, styles)
        
        doc.build(story)
    
    def _add_ceo_content_to_pdf(self, story: list, content: dict, styles) -> None:
        """Add CEO report content to PDF"""
        # Executive Summary
        story.append(Paragraph("Executive Summary", styles['Heading2']))
        summary = content['executive_summary']
        story.append(Paragraph(f"Overall Health: {summary['overall_health']:.1f}/100 ({summary['health_status']})", styles['Normal']))
        story.append(Paragraph(f"Total Risk Cost: ${summary['total_risk_cost']:,.2f}", styles['Normal']))
        story.append(Paragraph(f"90-Day Projection: ${summary['projected_cost_90d']:,.2f}", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Top Risks
        story.append(Paragraph("Top Risks", styles['Heading2']))
        for risk in content['top_risks']:
            story.append(Paragraph(f"• {risk['component']}: Risk Score {risk['risk_score']:.1f}/100", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Recommendations
        story.append(Paragraph("Recommendations", styles['Heading2']))
        for rec in content['recommendations']:
            story.append(Paragraph(f"• {rec}", styles['Normal']))
    
    def _add_technical_content_to_pdf(self, story: list, content: dict, styles) -> None:
        """Add technical report content to PDF"""
        # Component Health
        story.append(Paragraph("Component Health", styles['Heading2']))
        for comp in content['component_health'][:5]:
            story.append(Paragraph(f"• {comp['component']}: {comp['score']:.1f}/100", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Risk Analysis
        story.append(Paragraph("Risk Analysis", styles['Heading2']))
        for risk in content['risk_analysis'][:5]:
            story.append(Paragraph(f"• {risk['component']}: Risk {risk['risk_score']:.1f}/100", styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Test Coverage
        story.append(Paragraph("Test Coverage", styles['Heading2']))
        tc = content['test_coverage']
        story.append(Paragraph(f"Overall Coverage: {tc['overall_coverage']:.1f}%", styles['Normal']))
    
    def _generate_summary(self, content: dict, report_type: str) -> str:
        """Generate brief summary of report"""
        if report_type == 'ceo':
            summary = content['executive_summary']
            return (
                f"Health: {summary['overall_health']:.1f}/100 ({summary['health_status']}). "
                f"Risk Cost: ${summary['total_risk_cost']:,.0f}. "
                f"{summary['high_risk_components']} high-risk components identified."
            )
        else:
            return (
                f"Technical analysis complete. "
                f"{len(content['component_health'])} components analyzed. "
                f"{len(content['risk_analysis'])} risks identified."
            )
