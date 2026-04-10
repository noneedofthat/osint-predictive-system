"""
Health Score Calculator - Calculates 0-100 health scores

This calculator is responsible for:
1. Calculating health scores based on multiple metrics
2. Normalizing scores to 0-100 range
3. Flagging components with score < 40 as critical
4. Calculating component-level health scores
5. Storing results in PostgreSQL
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
import logging

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.repository import Repository as RepoModel
from app.models.file_metric import FileMetric
from app.models.health_score import HealthScore
from app.models.test_coverage import TestCoverage
from app.models.deployment_event import DeploymentEvent

logger = logging.getLogger(__name__)


class ComponentHealth:
    """Data class for component health"""
    def __init__(
        self,
        component_name: str,
        score: float,
        complexity_score: float,
        churn_score: float,
        test_coverage_score: float,
        ownership_score: float,
        deployment_stability_score: float
    ):
        self.component_name = component_name
        self.score = score
        self.complexity_score = complexity_score
        self.churn_score = churn_score
        self.test_coverage_score = test_coverage_score
        self.ownership_score = ownership_score
        self.deployment_stability_score = deployment_stability_score
    
    @property
    def status(self) -> str:
        """Get status based on score"""
        if self.score >= 70:
            return "healthy"
        elif self.score >= 40:
            return "warning"
        else:
            return "critical"


class HealthScoreCalculator:
    """
    Calculator for health scores based on multiple metrics
    
    Health score is calculated as a weighted average of:
    - Complexity score (20%)
    - Churn score (20%)
    - Test coverage score (25%)
    - Ownership score (15%)
    - Deployment stability score (20%)
    """
    
    # Weights for each metric
    WEIGHTS = {
        'complexity': 0.20,
        'churn': 0.20,
        'test_coverage': 0.25,
        'ownership': 0.15,
        'deployment_stability': 0.20
    }
    
    # Thresholds for scoring
    COMPLEXITY_THRESHOLD = 10  # Cyclomatic complexity
    CHURN_THRESHOLD = 500  # Lines changed
    COVERAGE_THRESHOLD = 80  # Percentage
    OWNERSHIP_THRESHOLD = 3  # Minimum contributors
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Health Score Calculator"
    
    def calculate_repository_health(self, repo_id: UUID) -> float:
        """
        Calculate overall repository health score
        
        Args:
            repo_id: Repository UUID
            
        Returns:
            Overall health score (0-100)
        """
        logger.info(f"Calculating health score for repo {repo_id}")
        
        # Calculate component-level health scores
        component_scores = self.calculate_component_health(repo_id)
        
        if not component_scores:
            logger.warning(f"No components found for repo {repo_id}")
            return 50.0  # Default neutral score
        
        # Calculate average
        overall_score = sum(c.score for c in component_scores) / len(component_scores)
        
        # Update repository health score
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == repo_id
        ).first()
        
        if repo:
            repo.health_score = overall_score
            self.db.commit()
        
        logger.info(f"Overall health score: {overall_score:.2f}")
        
        return overall_score
    
    def calculate_component_health(self, repo_id: UUID) -> list[ComponentHealth]:
        """
        Calculate health scores for each component
        
        Args:
            repo_id: Repository UUID
            
        Returns:
            List of ComponentHealth objects
        """
        # Get file metrics
        file_metrics = self.db.query(FileMetric).filter(
            FileMetric.repo_id == repo_id
        ).order_by(FileMetric.analyzed_at.desc()).all()
        
        if not file_metrics:
            return []
        
        # Group files by component (directory)
        components = self._group_by_component(file_metrics)
        
        # Calculate health for each component
        component_health_list = []
        
        for component_name, files in components.items():
            health = self._calculate_component_health(
                repo_id,
                component_name,
                files
            )
            component_health_list.append(health)
            
            # Store in database
            self._store_health_score(repo_id, health)
        
        return component_health_list
    
    def _group_by_component(
        self,
        file_metrics: list[FileMetric]
    ) -> dict[str, list[FileMetric]]:
        """
        Group files by component (top-level directory)
        
        Args:
            file_metrics: List of FileMetric objects
            
        Returns:
            Dictionary mapping component name to list of files
        """
        components = {}
        
        for metric in file_metrics:
            # Extract component name from file path
            parts = metric.file_path.split('/')
            component_name = parts[0] if len(parts) > 1 else 'root'
            
            if component_name not in components:
                components[component_name] = []
            
            components[component_name].append(metric)
        
        return components
    
    def _calculate_component_health(
        self,
        repo_id: UUID,
        component_name: str,
        files: list[FileMetric]
    ) -> ComponentHealth:
        """
        Calculate health score for a single component
        
        Args:
            repo_id: Repository UUID
            component_name: Component name
            files: List of FileMetric objects in this component
            
        Returns:
            ComponentHealth object
        """
        # Calculate individual metric scores
        complexity_score = self._calculate_complexity_score(files)
        churn_score = self._calculate_churn_score(files)
        test_coverage_score = self._calculate_test_coverage_score(repo_id, files)
        ownership_score = self._calculate_ownership_score(files)
        deployment_stability_score = self._calculate_deployment_stability_score(repo_id)
        
        # Calculate weighted average
        overall_score = (
            complexity_score * self.WEIGHTS['complexity'] +
            churn_score * self.WEIGHTS['churn'] +
            test_coverage_score * self.WEIGHTS['test_coverage'] +
            ownership_score * self.WEIGHTS['ownership'] +
            deployment_stability_score * self.WEIGHTS['deployment_stability']
        )
        
        # Ensure score is in 0-100 range
        overall_score = max(0.0, min(100.0, overall_score))
        
        return ComponentHealth(
            component_name=component_name,
            score=overall_score,
            complexity_score=complexity_score,
            churn_score=churn_score,
            test_coverage_score=test_coverage_score,
            ownership_score=ownership_score,
            deployment_stability_score=deployment_stability_score
        )
    
    def _calculate_complexity_score(self, files: list[FileMetric]) -> float:
        """
        Calculate complexity score (0-100, higher is better)
        
        Lower complexity = higher score
        """
        if not files:
            return 50.0
        
        avg_complexity = sum(f.complexity for f in files) / len(files)
        
        # Normalize: complexity 0 = 100 score, complexity >= threshold = 0 score
        score = 100 * (1 - min(avg_complexity / self.COMPLEXITY_THRESHOLD, 1.0))
        
        return score
    
    def _calculate_churn_score(self, files: list[FileMetric]) -> float:
        """
        Calculate churn score (0-100, higher is better)
        
        Lower churn = higher score
        """
        if not files:
            return 50.0
        
        avg_churn = sum(f.churn for f in files) / len(files)
        
        # Normalize: churn 0 = 100 score, churn >= threshold = 0 score
        score = 100 * (1 - min(avg_churn / self.CHURN_THRESHOLD, 1.0))
        
        return score
    
    def _calculate_test_coverage_score(
        self,
        repo_id: UUID,
        files: list[FileMetric]
    ) -> float:
        """
        Calculate test coverage score (0-100, higher is better)
        
        Higher coverage = higher score
        """
        # Get test coverage data
        file_paths = [f.file_path for f in files]
        
        coverage_data = self.db.query(TestCoverage).filter(
            and_(
                TestCoverage.repo_id == repo_id,
                TestCoverage.file_path.in_(file_paths)
            )
        ).all()
        
        if not coverage_data:
            return 50.0  # Default neutral score
        
        # Calculate average coverage
        avg_coverage = sum(c.coverage_percentage for c in coverage_data) / len(coverage_data)
        
        # Coverage is already 0-100, so just return it
        return avg_coverage
    
    def _calculate_ownership_score(self, files: list[FileMetric]) -> float:
        """
        Calculate ownership score (0-100, higher is better)
        
        More contributors = higher score (reduces bus factor risk)
        """
        if not files:
            return 50.0
        
        avg_authors = sum(f.unique_authors for f in files) / len(files)
        
        # Normalize: 1 author = 0 score, >= threshold authors = 100 score
        score = 100 * min(avg_authors / self.OWNERSHIP_THRESHOLD, 1.0)
        
        return score
    
    def _calculate_deployment_stability_score(self, repo_id: UUID) -> float:
        """
        Calculate deployment stability score (0-100, higher is better)
        
        Higher success rate = higher score
        """
        # Get recent deployment events (last 30 days)
        from datetime import timedelta
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        deployments = self.db.query(DeploymentEvent).filter(
            and_(
                DeploymentEvent.repo_id == repo_id,
                DeploymentEvent.deployed_at >= thirty_days_ago
            )
        ).all()
        
        if not deployments:
            return 50.0  # Default neutral score
        
        # Calculate success rate
        successful = sum(1 for d in deployments if d.status == 'success')
        success_rate = (successful / len(deployments)) * 100
        
        return success_rate
    
    def _store_health_score(
        self,
        repo_id: UUID,
        health: ComponentHealth
    ) -> None:
        """
        Store health score in database
        
        Args:
            repo_id: Repository UUID
            health: ComponentHealth object
        """
        calculated_at = datetime.utcnow()
        
        # Create health score record
        db_health = HealthScore(
            repo_id=repo_id,
            component_name=health.component_name,
            score=health.score,
            complexity_score=health.complexity_score,
            churn_score=health.churn_score,
            test_coverage_score=health.test_coverage_score,
            ownership_score=health.ownership_score,
            deployment_stability_score=health.deployment_stability_score,
            calculated_at=calculated_at
        )
        
        self.db.add(db_health)
        self.db.commit()
