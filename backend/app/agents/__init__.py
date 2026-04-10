"""
AI Agents for Predictive Engineering Intelligence Platform

This module contains all AI agents that analyze repository data and generate insights.
"""

from app.agents.ingestion_agent import (
    IngestionAgent,
    IngestionInput,
    IngestionOutput
)
from app.agents.code_analysis_agent import (
    CodeAnalysisAgent,
    CodeAnalysisInput,
    CodeAnalysisOutput,
    FileMetricData,
    HotspotData
)
from app.agents.health_score_calculator import (
    HealthScoreCalculator,
    ComponentHealth
)
from app.agents.risk_prediction_agent import (
    RiskPredictionAgent,
    RiskPredictionInput,
    RiskPredictionOutput,
    RiskComponent
)
from app.agents.test_intelligence_agent import (
    TestIntelligenceAgent,
    TestIntelligenceInput,
    TestIntelligenceOutput,
    TestRecommendation
)
from app.agents.deployment_intelligence_agent import (
    DeploymentIntelligenceAgent,
    DeploymentIntelligenceInput,
    DeploymentIntelligenceOutput
)
from app.agents.business_impact_agent import (
    BusinessImpactAgent,
    BusinessImpactInput,
    BusinessImpactOutput,
    ProjectionData
)
from app.agents.report_generation_agent import (
    ReportGenerationAgent,
    ReportGenerationInput,
    ReportGenerationOutput
)

__all__ = [
    # Ingestion Agent
    'IngestionAgent',
    'IngestionInput',
    'IngestionOutput',
    
    # Code Analysis Agent
    'CodeAnalysisAgent',
    'CodeAnalysisInput',
    'CodeAnalysisOutput',
    'FileMetricData',
    'HotspotData',
    
    # Health Score Calculator
    'HealthScoreCalculator',
    'ComponentHealth',
    
    # Risk Prediction Agent
    'RiskPredictionAgent',
    'RiskPredictionInput',
    'RiskPredictionOutput',
    'RiskComponent',
    
    # Test Intelligence Agent
    'TestIntelligenceAgent',
    'TestIntelligenceInput',
    'TestIntelligenceOutput',
    'TestRecommendation',
    
    # Deployment Intelligence Agent
    'DeploymentIntelligenceAgent',
    'DeploymentIntelligenceInput',
    'DeploymentIntelligenceOutput',
    
    # Business Impact Agent
    'BusinessImpactAgent',
    'BusinessImpactInput',
    'BusinessImpactOutput',
    'ProjectionData',
    
    # Report Generation Agent
    'ReportGenerationAgent',
    'ReportGenerationInput',
    'ReportGenerationOutput',
]
