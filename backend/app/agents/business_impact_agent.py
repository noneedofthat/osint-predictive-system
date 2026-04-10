"""
Business Impact Agent - Calculates financial impact of technical debt

This agent is responsible for:
1. Calculating downtime costs using revenue data
2. Estimating bug remediation costs
3. Projecting delay costs (opportunity cost)
4. Generating 90-day financial projections
5. Calculating confidence intervals
"""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID
import logging

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.repository import Repository as RepoModel
from app.models.business_config import BusinessConfig
from app.models.business_impact import BusinessImpact
from app.models.risk_prediction import RiskPrediction

logger = logging.getLogger(__name__)


class ProjectionData:
    """Data class for financial projections"""
    def __init__(
        self,
        days_30: float,
        days_60: float,
        days_90: float,
        confidence_interval: tuple[float, float]
    ):
        self.days_30 = days_30
        self.days_60 = days_60
        self.days_90 = days_90
        self.confidence_interval = confidence_interval


class BusinessImpactInput:
    """Input data for business impact agent"""
    def __init__(
        self,
        repo_id: UUID,
        risk_predictions: list,
        business_config: BusinessConfig
    ):
        self.repo_id = repo_id
        self.risk_predictions = risk_predictions
        self.business_config = business_config


class BusinessImpactOutput:
    """Output data from business impact agent"""
    def __init__(
        self,
        repo_id: UUID,
        total_risk_cost: float,
        downtime_cost_projection: ProjectionData,
        bug_cost_projection: ProjectionData,
        delay_cost_projection: ProjectionData
    ):
        self.repo_id = repo_id
        self.total_risk_cost = total_risk_cost
        self.downtime_cost_projection = downtime_cost_projection
        self.bug_cost_projection = bug_cost_projection
        self.delay_cost_projection = delay_cost_projection


class BusinessImpactAgent:
    """
    Agent for calculating business impact of technical debt
    
    Formulas:
    - downtime_cost = revenue_per_hour × downtime_hours
    - bug_cost = dev_hours × cost_per_hour
    - delay_cost = opportunity_cost_per_day × delay_days
    """
    
    # Estimation factors
    DOWNTIME_HOURS_PER_INCIDENT = 2.0  # Average downtime per incident
    DEV_HOURS_PER_BUG = 8.0  # Average hours to fix a bug
    DELAY_DAYS_PER_RISK = 0.5  # Average delay per high-risk component
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Business Impact Agent"
    
    def run(self, input_data: BusinessImpactInput) -> BusinessImpactOutput:
        """
        Execute the business impact calculation
        
        Args:
            input_data: BusinessImpactInput with risk and config data
            
        Returns:
            BusinessImpactOutput with financial projections
        """
        logger.info(f"Starting business impact calculation for repo {input_data.repo_id}")
        
        # Get business configuration
        config = self.db.query(BusinessConfig).filter(
            BusinessConfig.repo_id == input_data.repo_id
        ).first()
        
        if not config:
            logger.warning(f"No business config found for repo {input_data.repo_id}")
            # Use default values
            config = BusinessConfig(
                repo_id=input_data.repo_id,
                revenue_per_hour=10000.0,
                dev_cost_per_hour=100.0,
                opportunity_cost_per_day=5000.0
            )
        
        # Get risk predictions
        risk_predictions = self.db.query(RiskPrediction).filter(
            RiskPrediction.repo_id == input_data.repo_id
        ).order_by(RiskPrediction.predicted_at.desc()).limit(10).all()
        
        # Calculate downtime costs
        downtime_projection = self._calculate_downtime_costs(
            risk_predictions,
            config.revenue_per_hour
        )
        
        # Calculate bug remediation costs
        bug_projection = self._calculate_bug_costs(
            risk_predictions,
            config.dev_cost_per_hour
        )
        
        # Calculate delay costs
        delay_projection = self._calculate_delay_costs(
            risk_predictions,
            config.opportunity_cost_per_day
        )
        
        # Calculate total risk cost
        total_risk_cost = (
            downtime_projection.days_90 +
            bug_projection.days_90 +
            delay_projection.days_90
        )
        
        # Store in database
        self._store_business_impact(
            input_data.repo_id,
            total_risk_cost,
            downtime_projection,
            bug_projection,
            delay_projection
        )
        
        logger.info(
            f"Business impact calculation complete: ${total_risk_cost:,.2f} total risk cost"
        )
        
        return BusinessImpactOutput(
            repo_id=input_data.repo_id,
            total_risk_cost=total_risk_cost,
            downtime_cost_projection=downtime_projection,
            bug_cost_projection=bug_projection,
            delay_cost_projection=delay_projection
        )
    
    def _calculate_downtime_costs(
        self,
        risk_predictions: list[RiskPrediction],
        revenue_per_hour: float
    ) -> ProjectionData:
        """
        Calculate downtime cost projections
        
        Formula: downtime_cost = revenue_per_hour × downtime_hours
        
        Args:
            risk_predictions: List of RiskPrediction objects
            revenue_per_hour: Revenue per hour
            
        Returns:
            ProjectionData with 30/60/90 day projections
        """
        # Estimate incident probability based on risk scores
        total_failure_likelihood = sum(
            r.failure_likelihood for r in risk_predictions
        ) / 100  # Convert percentage to count
        
        # Estimate incidents per month
        incidents_per_month = total_failure_likelihood / 10  # Scale down
        
        # Calculate downtime hours
        downtime_hours_30 = incidents_per_month * self.DOWNTIME_HOURS_PER_INCIDENT
        downtime_hours_60 = downtime_hours_30 * 2
        downtime_hours_90 = downtime_hours_30 * 3
        
        # Calculate costs
        cost_30 = downtime_hours_30 * revenue_per_hour
        cost_60 = downtime_hours_60 * revenue_per_hour
        cost_90 = downtime_hours_90 * revenue_per_hour
        
        # Calculate confidence interval (±20%)
        confidence_lower = cost_90 * 0.8
        confidence_upper = cost_90 * 1.2
        
        return ProjectionData(
            days_30=cost_30,
            days_60=cost_60,
            days_90=cost_90,
            confidence_interval=(confidence_lower, confidence_upper)
        )
    
    def _calculate_bug_costs(
        self,
        risk_predictions: list[RiskPrediction],
        dev_cost_per_hour: float
    ) -> ProjectionData:
        """
        Calculate bug remediation cost projections
        
        Formula: bug_cost = dev_hours × cost_per_hour
        
        Args:
            risk_predictions: List of RiskPrediction objects
            dev_cost_per_hour: Developer cost per hour
            
        Returns:
            ProjectionData with 30/60/90 day projections
        """
        # Estimate bugs based on risk scores
        high_risk_count = sum(1 for r in risk_predictions if r.risk_score >= 70)
        medium_risk_count = sum(1 for r in risk_predictions if 40 <= r.risk_score < 70)
        
        # Estimate bugs per month
        bugs_per_month = high_risk_count * 2 + medium_risk_count * 1
        
        # Calculate dev hours
        dev_hours_30 = bugs_per_month * self.DEV_HOURS_PER_BUG
        dev_hours_60 = dev_hours_30 * 2
        dev_hours_90 = dev_hours_30 * 3
        
        # Calculate costs
        cost_30 = dev_hours_30 * dev_cost_per_hour
        cost_60 = dev_hours_60 * dev_cost_per_hour
        cost_90 = dev_hours_90 * dev_cost_per_hour
        
        # Calculate confidence interval (±25%)
        confidence_lower = cost_90 * 0.75
        confidence_upper = cost_90 * 1.25
        
        return ProjectionData(
            days_30=cost_30,
            days_60=cost_60,
            days_90=cost_90,
            confidence_interval=(confidence_lower, confidence_upper)
        )
    
    def _calculate_delay_costs(
        self,
        risk_predictions: list[RiskPrediction],
        opportunity_cost_per_day: float
    ) -> ProjectionData:
        """
        Calculate delay cost projections (opportunity cost)
        
        Formula: delay_cost = opportunity_cost_per_day × delay_days
        
        Args:
            risk_predictions: List of RiskPrediction objects
            opportunity_cost_per_day: Opportunity cost per day
            
        Returns:
            ProjectionData with 30/60/90 day projections
        """
        # Estimate delays based on risk scores
        high_risk_count = sum(1 for r in risk_predictions if r.risk_score >= 70)
        
        # Estimate delay days per month
        delay_days_per_month = high_risk_count * self.DELAY_DAYS_PER_RISK
        
        # Calculate delay days
        delay_days_30 = delay_days_per_month
        delay_days_60 = delay_days_30 * 2
        delay_days_90 = delay_days_30 * 3
        
        # Calculate costs
        cost_30 = delay_days_30 * opportunity_cost_per_day
        cost_60 = delay_days_60 * opportunity_cost_per_day
        cost_90 = delay_days_90 * opportunity_cost_per_day
        
        # Calculate confidence interval (±30%)
        confidence_lower = cost_90 * 0.7
        confidence_upper = cost_90 * 1.3
        
        return ProjectionData(
            days_30=cost_30,
            days_60=cost_60,
            days_90=cost_90,
            confidence_interval=(confidence_lower, confidence_upper)
        )
    
    def _store_business_impact(
        self,
        repo_id: UUID,
        total_risk_cost: float,
        downtime_projection: ProjectionData,
        bug_projection: ProjectionData,
        delay_projection: ProjectionData
    ) -> None:
        """Store business impact in database"""
        calculated_at = datetime.utcnow()
        
        # Check if impact already exists for today
        existing = self.db.query(BusinessImpact).filter(
            and_(
                BusinessImpact.repo_id == repo_id,
                BusinessImpact.calculated_at >= datetime.utcnow().date()
            )
        ).first()
        
        if existing:
            # Update existing
            existing.total_risk_cost = total_risk_cost
            existing.downtime_cost_30d = downtime_projection.days_30
            existing.downtime_cost_60d = downtime_projection.days_60
            existing.downtime_cost_90d = downtime_projection.days_90
            existing.bug_cost_30d = bug_projection.days_30
            existing.bug_cost_60d = bug_projection.days_60
            existing.bug_cost_90d = bug_projection.days_90
            existing.delay_cost_30d = delay_projection.days_30
            existing.delay_cost_60d = delay_projection.days_60
            existing.delay_cost_90d = delay_projection.days_90
            existing.confidence_lower = downtime_projection.confidence_interval[0]
            existing.confidence_upper = downtime_projection.confidence_interval[1]
            existing.calculated_at = calculated_at
        else:
            # Create new
            impact = BusinessImpact(
                repo_id=repo_id,
                total_risk_cost=total_risk_cost,
                downtime_cost_30d=downtime_projection.days_30,
                downtime_cost_60d=downtime_projection.days_60,
                downtime_cost_90d=downtime_projection.days_90,
                bug_cost_30d=bug_projection.days_30,
                bug_cost_60d=bug_projection.days_60,
                bug_cost_90d=bug_projection.days_90,
                delay_cost_30d=delay_projection.days_30,
                delay_cost_60d=delay_projection.days_60,
                delay_cost_90d=delay_projection.days_90,
                confidence_lower=downtime_projection.confidence_interval[0],
                confidence_upper=downtime_projection.confidence_interval[1],
                calculated_at=calculated_at
            )
            self.db.add(impact)
        
        self.db.commit()
