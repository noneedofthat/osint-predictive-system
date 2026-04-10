"""
Deployment Intelligence Agent - Analyzes deployment patterns and stability

This agent is responsible for:
1. Analyzing deployment frequency and success rate
2. Identifying deployment patterns (time of day, day of week)
3. Calculating mean time to recovery (MTTR)
4. Detecting rollback patterns
5. Measuring deployment stability
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID
import logging
from collections import defaultdict

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.repository import Repository as RepoModel
from app.models.deployment_event import DeploymentEvent

logger = logging.getLogger(__name__)


class DeploymentIntelligenceInput:
    """Input data for deployment intelligence agent"""
    def __init__(
        self,
        repo_id: UUID,
        deployment_events: list[DeploymentEvent],
        incident_history: list[dict]
    ):
        self.repo_id = repo_id
        self.deployment_events = deployment_events
        self.incident_history = incident_history


class DeploymentIntelligenceOutput:
    """Output data from deployment intelligence agent"""
    def __init__(
        self,
        repo_id: UUID,
        deployment_frequency: float,
        success_rate: float,
        mttr_hours: float,
        stability_score: float,
        deployment_patterns: dict
    ):
        self.repo_id = repo_id
        self.deployment_frequency = deployment_frequency
        self.success_rate = success_rate
        self.mttr_hours = mttr_hours
        self.stability_score = stability_score
        self.deployment_patterns = deployment_patterns


class DeploymentIntelligenceAgent:
    """
    Agent for analyzing deployment patterns and stability
    
    Provides insights on:
    - Deployment frequency
    - Success rate
    - Mean time to recovery (MTTR)
    - Deployment patterns
    - Stability score
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Deployment Intelligence Agent"
    
    def run(self, input_data: DeploymentIntelligenceInput) -> DeploymentIntelligenceOutput:
        """
        Execute the deployment intelligence analysis
        
        Args:
            input_data: DeploymentIntelligenceInput with deployment data
            
        Returns:
            DeploymentIntelligenceOutput with analysis results
        """
        logger.info(f"Starting deployment intelligence analysis for repo {input_data.repo_id}")
        
        # Get deployment events (last 90 days)
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)
        
        deployments = self.db.query(DeploymentEvent).filter(
            and_(
                DeploymentEvent.repo_id == input_data.repo_id,
                DeploymentEvent.deployed_at >= ninety_days_ago
            )
        ).order_by(DeploymentEvent.deployed_at).all()
        
        if not deployments:
            logger.warning(f"No deployment data found for repo {input_data.repo_id}")
            return self._create_empty_output(input_data.repo_id)
        
        # Calculate deployment frequency
        deployment_frequency = self._calculate_deployment_frequency(deployments)
        
        # Calculate success rate
        success_rate = self._calculate_success_rate(deployments)
        
        # Calculate MTTR
        mttr_hours = self._calculate_mttr(deployments)
        
        # Calculate stability score
        stability_score = self._calculate_stability_score(
            success_rate,
            mttr_hours,
            deployment_frequency
        )
        
        # Analyze deployment patterns
        deployment_patterns = self._analyze_deployment_patterns(deployments)
        
        logger.info(
            f"Deployment intelligence complete: {deployment_frequency:.1f} deploys/week, "
            f"{success_rate:.1f}% success rate, {mttr_hours:.1f}h MTTR"
        )
        
        return DeploymentIntelligenceOutput(
            repo_id=input_data.repo_id,
            deployment_frequency=deployment_frequency,
            success_rate=success_rate,
            mttr_hours=mttr_hours,
            stability_score=stability_score,
            deployment_patterns=deployment_patterns
        )
    
    def _calculate_deployment_frequency(
        self,
        deployments: list[DeploymentEvent]
    ) -> float:
        """
        Calculate deployment frequency (deployments per week)
        
        Args:
            deployments: List of DeploymentEvent objects
            
        Returns:
            Deployments per week
        """
        if not deployments:
            return 0.0
        
        # Get date range
        first_deploy = min(d.deployed_at for d in deployments)
        last_deploy = max(d.deployed_at for d in deployments)
        
        # Calculate weeks
        days = (last_deploy - first_deploy).days
        weeks = max(days / 7, 1)  # At least 1 week
        
        # Calculate frequency
        frequency = len(deployments) / weeks
        
        return frequency
    
    def _calculate_success_rate(
        self,
        deployments: list[DeploymentEvent]
    ) -> float:
        """
        Calculate deployment success rate
        
        Args:
            deployments: List of DeploymentEvent objects
            
        Returns:
            Success rate percentage (0-100)
        """
        if not deployments:
            return 0.0
        
        successful = sum(1 for d in deployments if d.status == 'success')
        success_rate = (successful / len(deployments)) * 100
        
        return success_rate
    
    def _calculate_mttr(
        self,
        deployments: list[DeploymentEvent]
    ) -> float:
        """
        Calculate mean time to recovery (MTTR)
        
        MTTR is the average time between a failed deployment and the next successful one.
        
        Args:
            deployments: List of DeploymentEvent objects (sorted by time)
            
        Returns:
            MTTR in hours
        """
        recovery_times = []
        
        for i, deployment in enumerate(deployments):
            # Skip if not a failure
            if deployment.status not in ['failed', 'rolled_back']:
                continue
            
            # Find next successful deployment
            for j in range(i + 1, len(deployments)):
                if deployments[j].status == 'success':
                    # Calculate time difference
                    time_diff = deployments[j].deployed_at - deployment.deployed_at
                    recovery_times.append(time_diff.total_seconds() / 3600)  # Convert to hours
                    break
        
        if not recovery_times:
            return 0.0
        
        # Calculate average
        mttr = sum(recovery_times) / len(recovery_times)
        
        return mttr
    
    def _calculate_stability_score(
        self,
        success_rate: float,
        mttr_hours: float,
        deployment_frequency: float
    ) -> float:
        """
        Calculate deployment stability score (0-100)
        
        Higher score = more stable deployments
        
        Factors:
        - Success rate (50% weight)
        - MTTR (30% weight) - lower is better
        - Deployment frequency (20% weight) - higher is better (up to a point)
        
        Args:
            success_rate: Success rate percentage
            mttr_hours: Mean time to recovery in hours
            deployment_frequency: Deployments per week
            
        Returns:
            Stability score (0-100)
        """
        # Success rate component (0-50)
        success_component = (success_rate / 100) * 50
        
        # MTTR component (0-30)
        # Lower MTTR is better
        # 0 hours = 30 points, 24+ hours = 0 points
        mttr_component = max(0, 30 * (1 - min(mttr_hours / 24, 1)))
        
        # Frequency component (0-20)
        # Optimal frequency: 2-5 deploys per week
        # Too low or too high reduces score
        if deployment_frequency < 1:
            frequency_component = deployment_frequency * 10  # 0-10 points
        elif deployment_frequency <= 5:
            frequency_component = 20  # Optimal range
        else:
            # Penalize very high frequency (might indicate instability)
            frequency_component = max(0, 20 - (deployment_frequency - 5) * 2)
        
        stability_score = success_component + mttr_component + frequency_component
        
        return min(stability_score, 100.0)
    
    def _analyze_deployment_patterns(
        self,
        deployments: list[DeploymentEvent]
    ) -> dict:
        """
        Analyze deployment patterns
        
        Identifies:
        - Most common deployment days
        - Most common deployment times
        - Rollback patterns
        - Environment distribution
        
        Args:
            deployments: List of DeploymentEvent objects
            
        Returns:
            Dictionary with pattern analysis
        """
        # Count by day of week
        day_counts = defaultdict(int)
        for d in deployments:
            day_name = d.deployed_at.strftime('%A')
            day_counts[day_name] += 1
        
        # Count by hour of day
        hour_counts = defaultdict(int)
        for d in deployments:
            hour = d.deployed_at.hour
            hour_counts[hour] += 1
        
        # Count by environment
        env_counts = defaultdict(int)
        for d in deployments:
            env_counts[d.environment] += 1
        
        # Count rollbacks
        rollback_count = sum(1 for d in deployments if d.status == 'rolled_back')
        
        # Find most common patterns
        most_common_day = max(day_counts, key=day_counts.get) if day_counts else "Unknown"
        most_common_hour = max(hour_counts, key=hour_counts.get) if hour_counts else 0
        
        return {
            'most_common_day': most_common_day,
            'most_common_hour': most_common_hour,
            'day_distribution': dict(day_counts),
            'hour_distribution': dict(hour_counts),
            'environment_distribution': dict(env_counts),
            'rollback_count': rollback_count,
            'rollback_rate': (rollback_count / len(deployments) * 100) if deployments else 0
        }
    
    def _create_empty_output(self, repo_id: UUID) -> DeploymentIntelligenceOutput:
        """Create empty output when no deployment data is available"""
        return DeploymentIntelligenceOutput(
            repo_id=repo_id,
            deployment_frequency=0.0,
            success_rate=0.0,
            mttr_hours=0.0,
            stability_score=50.0,  # Neutral score
            deployment_patterns={
                'most_common_day': 'Unknown',
                'most_common_hour': 0,
                'day_distribution': {},
                'hour_distribution': {},
                'environment_distribution': {},
                'rollback_count': 0,
                'rollback_rate': 0.0
            }
        )
