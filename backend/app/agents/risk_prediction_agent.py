"""
Risk Prediction Agent - Predicts component failure risk

This agent is responsible for:
1. Applying rule-based risk scoring model
2. Identifying top 10 risky components
3. Calculating failure likelihood percentage
4. Generating confidence scores
5. Providing explainable predictions with data traceability
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID
import logging

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.repository import Repository as RepoModel
from app.models.file_metric import FileMetric
from app.models.test_coverage import TestCoverage
from app.models.deployment_event import DeploymentEvent
from app.models.commit import Commit
from app.models.risk_prediction import RiskPrediction

logger = logging.getLogger(__name__)


class RiskComponent:
    """Data class for risky component"""
    def __init__(
        self,
        component_name: str,
        risk_score: float,
        failure_likelihood: float,
        confidence: float,
        explanation: str,
        contributing_factors: list[str],
        data_sources: list[str]
    ):
        self.component_name = component_name
        self.risk_score = risk_score
        self.failure_likelihood = failure_likelihood
        self.confidence = confidence
        self.explanation = explanation
        self.contributing_factors = contributing_factors
        self.data_sources = data_sources


class RiskPredictionInput:
    """Input data for risk prediction agent"""
    def __init__(
        self,
        repo_id: UUID,
        file_metrics: list[FileMetric],
        test_coverage: dict[str, float],
        deployment_history: list[DeploymentEvent]
    ):
        self.repo_id = repo_id
        self.file_metrics = file_metrics
        self.test_coverage = test_coverage
        self.deployment_history = deployment_history


class RiskPredictionOutput:
    """Output data from risk prediction agent"""
    def __init__(
        self,
        repo_id: UUID,
        top_risks: list[RiskComponent],
        overall_risk_level: str
    ):
        self.repo_id = repo_id
        self.top_risks = top_risks
        self.overall_risk_level = overall_risk_level


class RiskPredictionAgent:
    """
    Agent for predicting component failure risk
    
    Uses rule-based scoring model:
    - High churn + high complexity → +30 risk
    - Low test coverage → +20 failure likelihood
    - Frequent hotfixes → +25 instability
    - Single contributor → +15 ownership risk
    """
    
    # Risk scoring thresholds
    HIGH_COMPLEXITY_THRESHOLD = 15
    HIGH_CHURN_THRESHOLD = 500
    LOW_COVERAGE_THRESHOLD = 50  # percentage
    HOTFIX_FREQUENCY_THRESHOLD = 5  # per month
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Risk Prediction Agent"
    
    def run(self, input_data: RiskPredictionInput) -> RiskPredictionOutput:
        """
        Execute the risk prediction process
        
        Args:
            input_data: RiskPredictionInput with metrics and history
            
        Returns:
            RiskPredictionOutput with risk predictions
        """
        logger.info(f"Starting risk prediction for repo {input_data.repo_id}")
        
        # Get file metrics
        file_metrics = self.db.query(FileMetric).filter(
            FileMetric.repo_id == input_data.repo_id
        ).order_by(FileMetric.analyzed_at.desc()).all()
        
        # Get test coverage
        test_coverage = self._get_test_coverage(input_data.repo_id)
        
        # Get deployment history
        deployment_history = self._get_deployment_history(input_data.repo_id)
        
        # Get commit history for hotfix detection
        commit_history = self._get_recent_commits(input_data.repo_id)
        
        # Group files by component
        components = self._group_by_component(file_metrics)
        
        # Calculate risk for each component
        risk_components = []
        
        for component_name, files in components.items():
            risk = self._calculate_component_risk(
                component_name,
                files,
                test_coverage,
                deployment_history,
                commit_history
            )
            risk_components.append(risk)
        
        # Sort by risk score descending and take top 10
        risk_components.sort(key=lambda r: r.risk_score, reverse=True)
        top_risks = risk_components[:10]
        
        # Store predictions in database
        for risk in top_risks:
            self._store_risk_prediction(input_data.repo_id, risk)
        
        # Calculate overall risk level
        overall_risk_level = self._calculate_overall_risk_level(risk_components)
        
        logger.info(
            f"Risk prediction complete: {len(risk_components)} components analyzed, "
            f"overall risk level: {overall_risk_level}"
        )
        
        return RiskPredictionOutput(
            repo_id=input_data.repo_id,
            top_risks=top_risks,
            overall_risk_level=overall_risk_level
        )
    
    def _get_test_coverage(self, repo_id: UUID) -> dict[str, float]:
        """Get test coverage data"""
        coverage_data = self.db.query(TestCoverage).filter(
            TestCoverage.repo_id == repo_id
        ).all()
        
        return {c.file_path: c.coverage_percentage for c in coverage_data}
    
    def _get_deployment_history(self, repo_id: UUID) -> list[DeploymentEvent]:
        """Get recent deployment history (last 90 days)"""
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)
        
        return self.db.query(DeploymentEvent).filter(
            and_(
                DeploymentEvent.repo_id == repo_id,
                DeploymentEvent.deployed_at >= ninety_days_ago
            )
        ).all()
    
    def _get_recent_commits(self, repo_id: UUID) -> list[Commit]:
        """Get recent commits (last 30 days)"""
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        return self.db.query(Commit).filter(
            and_(
                Commit.repo_id == repo_id,
                Commit.commit_date >= thirty_days_ago
            )
        ).all()
    
    def _group_by_component(
        self,
        file_metrics: list[FileMetric]
    ) -> dict[str, list[FileMetric]]:
        """Group files by component"""
        components = {}
        
        for metric in file_metrics:
            parts = metric.file_path.split('/')
            component_name = parts[0] if len(parts) > 1 else 'root'
            
            if component_name not in components:
                components[component_name] = []
            
            components[component_name].append(metric)
        
        return components
    
    def _calculate_component_risk(
        self,
        component_name: str,
        files: list[FileMetric],
        test_coverage: dict[str, float],
        deployment_history: list[DeploymentEvent],
        commit_history: list[Commit]
    ) -> RiskComponent:
        """
        Calculate risk score for a component using rule-based model
        
        Args:
            component_name: Component name
            files: List of FileMetric objects
            test_coverage: Test coverage data
            deployment_history: Deployment events
            commit_history: Recent commits
            
        Returns:
            RiskComponent with calculated risk
        """
        risk_score = 0.0
        failure_likelihood = 0.0
        contributing_factors = []
        data_sources = []
        
        # Calculate average metrics
        avg_complexity = sum(f.complexity for f in files) / len(files) if files else 0
        avg_churn = sum(f.churn for f in files) / len(files) if files else 0
        avg_authors = sum(f.unique_authors for f in files) / len(files) if files else 1
        
        # Get average coverage for component
        component_coverage = []
        for file in files:
            if file.file_path in test_coverage:
                component_coverage.append(test_coverage[file.file_path])
        avg_coverage = sum(component_coverage) / len(component_coverage) if component_coverage else 0
        
        # Rule 1: High churn + high complexity → +30 risk
        if avg_churn >= self.HIGH_CHURN_THRESHOLD and avg_complexity >= self.HIGH_COMPLEXITY_THRESHOLD:
            risk_score += 30
            contributing_factors.append(
                f"High code churn ({avg_churn:.0f} lines) combined with high complexity ({avg_complexity:.1f})"
            )
            data_sources.append("file_metrics: complexity, churn")
        
        # Rule 2: Low test coverage → +20 failure likelihood
        if avg_coverage < self.LOW_COVERAGE_THRESHOLD:
            failure_likelihood += 20
            risk_score += 15
            contributing_factors.append(
                f"Low test coverage ({avg_coverage:.1f}% < {self.LOW_COVERAGE_THRESHOLD}%)"
            )
            data_sources.append("test_coverage: coverage_percentage")
        
        # Rule 3: Frequent hotfixes → +25 instability
        hotfix_count = self._count_hotfixes(commit_history, component_name)
        if hotfix_count >= self.HOTFIX_FREQUENCY_THRESHOLD:
            risk_score += 25
            failure_likelihood += 15
            contributing_factors.append(
                f"Frequent hotfixes ({hotfix_count} in last 30 days)"
            )
            data_sources.append("commits: message analysis")
        
        # Rule 4: Single contributor → +15 ownership risk
        if avg_authors <= 1:
            risk_score += 15
            contributing_factors.append(
                "Single contributor (bus factor risk)"
            )
            data_sources.append("file_metrics: unique_authors")
        
        # Rule 5: Deployment failures → +20 risk
        deployment_failures = self._count_deployment_failures(deployment_history)
        if deployment_failures > 0:
            risk_score += 20
            failure_likelihood += 10
            contributing_factors.append(
                f"Recent deployment failures ({deployment_failures} in last 90 days)"
            )
            data_sources.append("deployment_events: status")
        
        # Normalize risk score to 0-100
        risk_score = min(risk_score, 100.0)
        failure_likelihood = min(failure_likelihood, 100.0)
        
        # Calculate confidence based on data completeness
        confidence = self._calculate_confidence(
            files,
            test_coverage,
            deployment_history,
            commit_history
        )
        
        # Generate explanation
        explanation = self._generate_explanation(
            component_name,
            risk_score,
            contributing_factors
        )
        
        return RiskComponent(
            component_name=component_name,
            risk_score=risk_score,
            failure_likelihood=failure_likelihood,
            confidence=confidence,
            explanation=explanation,
            contributing_factors=contributing_factors,
            data_sources=list(set(data_sources))
        )
    
    def _count_hotfixes(self, commits: list[Commit], component_name: str) -> int:
        """Count hotfix commits (commits with 'hotfix', 'fix', 'bug' in message)"""
        hotfix_keywords = ['hotfix', 'fix', 'bug', 'patch', 'urgent']
        
        count = 0
        for commit in commits:
            message_lower = commit.message.lower()
            if any(keyword in message_lower for keyword in hotfix_keywords):
                count += 1
        
        return count
    
    def _count_deployment_failures(self, deployments: list[DeploymentEvent]) -> int:
        """Count failed or rolled back deployments"""
        return sum(
            1 for d in deployments
            if d.status in ['failed', 'rolled_back']
        )
    
    def _calculate_confidence(
        self,
        files: list[FileMetric],
        test_coverage: dict[str, float],
        deployment_history: list[DeploymentEvent],
        commit_history: list[Commit]
    ) -> float:
        """
        Calculate confidence score based on data completeness
        
        Returns:
            Confidence score (0-100)
        """
        confidence = 0.0
        
        # File metrics available (25%)
        if files:
            confidence += 25
        
        # Test coverage available (25%)
        if test_coverage:
            confidence += 25
        
        # Deployment history available (25%)
        if deployment_history:
            confidence += 25
        
        # Commit history available (25%)
        if commit_history:
            confidence += 25
        
        return confidence
    
    def _generate_explanation(
        self,
        component_name: str,
        risk_score: float,
        contributing_factors: list[str]
    ) -> str:
        """Generate human-readable explanation"""
        risk_level = "high" if risk_score >= 70 else "medium" if risk_score >= 40 else "low"
        
        explanation = f"Component '{component_name}' has {risk_level} risk (score: {risk_score:.1f}/100). "
        
        if contributing_factors:
            explanation += "Contributing factors: " + "; ".join(contributing_factors) + "."
        else:
            explanation += "No significant risk factors identified."
        
        return explanation
    
    def _calculate_overall_risk_level(
        self,
        risk_components: list[RiskComponent]
    ) -> str:
        """
        Calculate overall repository risk level
        
        Returns:
            'low', 'medium', 'high', or 'critical'
        """
        if not risk_components:
            return "low"
        
        avg_risk = sum(r.risk_score for r in risk_components) / len(risk_components)
        
        if avg_risk >= 70:
            return "critical"
        elif avg_risk >= 50:
            return "high"
        elif avg_risk >= 30:
            return "medium"
        else:
            return "low"
    
    def _store_risk_prediction(
        self,
        repo_id: UUID,
        risk: RiskComponent
    ) -> None:
        """Store risk prediction in database"""
        predicted_at = datetime.utcnow()
        
        db_risk = RiskPrediction(
            repo_id=repo_id,
            component_name=risk.component_name,
            risk_score=risk.risk_score,
            failure_likelihood=risk.failure_likelihood,
            confidence=risk.confidence,
            explanation=risk.explanation,
            contributing_factors=risk.contributing_factors,
            data_sources=risk.data_sources,
            predicted_at=predicted_at
        )
        
        self.db.add(db_risk)
        self.db.commit()
