"""
Orchestration Pipeline - Coordinates all AI agents

This pipeline enforces the exact agent execution order:
1. Ingestion Agent
2. Code Analysis Agent
3. (Parallel) Risk Prediction + Test Intelligence + Deployment Intelligence
4. Business Impact Agent
5. Report Generation Agent

Features:
- Agent memory and context passing
- Error handling with exponential backoff retries
- Intermediate result storage for debugging
- Parallel execution support
"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from sqlalchemy.orm import Session

from app.agents import (
    IngestionAgent,
    IngestionInput,
    CodeAnalysisAgent,
    CodeAnalysisInput,
    HealthScoreCalculator,
    RiskPredictionAgent,
    RiskPredictionInput,
    TestIntelligenceAgent,
    TestIntelligenceInput,
    DeploymentIntelligenceAgent,
    DeploymentIntelligenceInput,
    BusinessImpactAgent,
    BusinessImpactInput,
    ReportGenerationAgent,
    ReportGenerationInput
)
from app.models.repository import Repository as RepoModel

logger = logging.getLogger(__name__)


class OrchestrationPipeline:
    """
    Orchestrates the execution of all AI agents in the correct order
    
    Pipeline:
    Ingestion → Code Analysis → (Risk + Test + Deployment) → Business Impact → Report
    
    Features:
    - Context passing between agents
    - Exponential backoff retry logic
    - Parallel execution for independent agents
    - Intermediate result storage
    """
    
    # Retry configuration
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1  # seconds
    MAX_RETRY_DELAY = 60  # seconds
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Orchestration Pipeline"
        
        # Initialize agents
        self.ingestion_agent = IngestionAgent(db)
        self.code_analysis_agent = CodeAnalysisAgent(db)
        self.health_score_calculator = HealthScoreCalculator(db)
        self.risk_prediction_agent = RiskPredictionAgent(db)
        self.test_intelligence_agent = TestIntelligenceAgent(db)
        self.deployment_intelligence_agent = DeploymentIntelligenceAgent(db)
        self.business_impact_agent = BusinessImpactAgent(db)
        self.report_generation_agent = ReportGenerationAgent(db)
        
        # Context memory for passing data between agents
        self.context = {}
        
        # Intermediate results storage for debugging
        self.intermediate_results = {}
    
    def run_full_analysis(
        self,
        repo_id: UUID,
        repo_url: str,
        access_token: str,
        full_scan: bool = False
    ) -> dict:
        """
        Run the complete analysis pipeline
        
        Args:
            repo_id: Repository UUID
            repo_url: Repository URL
            access_token: Access token for repository
            full_scan: If True, analyze all commits; if False, only new commits
            
        Returns:
            Dictionary with results from all agents
        """
        logger.info(f"Starting full analysis pipeline for repo {repo_id}")
        
        # Initialize context
        self.context = {
            'repo_id': repo_id,
            'repo_url': repo_url,
            'access_token': access_token,
            'full_scan': full_scan
        }
        
        results = {
            'repo_id': str(repo_id),
            'started_at': datetime.utcnow().isoformat(),
            'stages': {}
        }
        
        try:
            # Stage 1: Ingestion
            logger.info("Stage 1: Running Ingestion Agent")
            ingestion_result = self._execute_with_retry(
                self._run_ingestion,
                repo_id, repo_url, access_token, full_scan,
                stage_name="ingestion"
            )
            
            # Store in context for next stages
            self.context['ingestion_result'] = ingestion_result
            self.intermediate_results['ingestion'] = ingestion_result
            
            results['stages']['ingestion'] = {
                'status': 'completed',
                'commits_processed': ingestion_result.commits_processed,
                'files_analyzed': ingestion_result.files_analyzed,
                'authors': ingestion_result.authors
            }
            
            # Stage 2: Code Analysis
            logger.info("Stage 2: Running Code Analysis Agent")
            code_analysis_result = self._execute_with_retry(
                self._run_code_analysis,
                repo_id, repo_url,
                stage_name="code_analysis"
            )
            
            # Store in context
            self.context['code_analysis_result'] = code_analysis_result
            self.intermediate_results['code_analysis'] = code_analysis_result
            
            results['stages']['code_analysis'] = {
                'status': 'completed',
                'file_metrics_count': len(code_analysis_result.file_metrics),
                'hotspots_count': len(code_analysis_result.hotspots)
            }
            
            # Stage 2.5: Health Score Calculation
            logger.info("Stage 2.5: Calculating Health Scores")
            overall_health = self._execute_with_retry(
                self.health_score_calculator.calculate_repository_health,
                repo_id,
                stage_name="health_score"
            )
            
            self.context['overall_health'] = overall_health
            self.intermediate_results['health_score'] = overall_health
            
            results['stages']['health_score'] = {
                'status': 'completed',
                'overall_health': overall_health
            }
            
            # Stage 3: Parallel execution of Risk, Test, and Deployment agents
            logger.info("Stage 3: Running parallel agents (Risk, Test, Deployment)")
            parallel_results = self._run_parallel_agents(repo_id)
            
            # Store parallel results in context
            self.context.update(parallel_results)
            self.intermediate_results.update(parallel_results)
            
            results['stages']['risk_prediction'] = {
                'status': 'completed',
                'top_risks_count': len(parallel_results['risk_result'].top_risks),
                'overall_risk_level': parallel_results['risk_result'].overall_risk_level
            }
            
            results['stages']['test_intelligence'] = {
                'status': 'completed',
                'overall_coverage': parallel_results['test_result'].overall_coverage,
                'untested_critical_files': len(parallel_results['test_result'].untested_critical_files)
            }
            
            results['stages']['deployment_intelligence'] = {
                'status': 'completed',
                'deployment_frequency': parallel_results['deployment_result'].deployment_frequency,
                'success_rate': parallel_results['deployment_result'].success_rate,
                'stability_score': parallel_results['deployment_result'].stability_score
            }
            
            # Stage 4: Business Impact
            logger.info("Stage 4: Running Business Impact Agent")
            business_impact_result = self._execute_with_retry(
                self._run_business_impact,
                repo_id,
                stage_name="business_impact"
            )
            
            self.context['business_impact_result'] = business_impact_result
            self.intermediate_results['business_impact'] = business_impact_result
            
            results['stages']['business_impact'] = {
                'status': 'completed',
                'total_risk_cost': business_impact_result.total_risk_cost
            }
            
            # Stage 5: Report Generation (optional - can be triggered separately)
            logger.info("Stage 5: Analysis complete (reports can be generated on demand)")
            results['stages']['report_generation'] = {
                'status': 'ready',
                'message': 'Reports can be generated via /api/v1/reports/{repo_id}/generate'
            }
            
            results['completed_at'] = datetime.utcnow().isoformat()
            results['status'] = 'success'
            results['context_summary'] = self._get_context_summary()
            
            logger.info(f"Full analysis pipeline completed successfully for repo {repo_id}")
            
        except Exception as e:
            logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
            results['status'] = 'failed'
            results['error'] = str(e)
            results['failed_at'] = datetime.utcnow().isoformat()
            results['context_at_failure'] = self._get_context_summary()
            raise
        
        return results
    
    def _execute_with_retry(
        self,
        func,
        *args,
        stage_name: str = "unknown",
        **kwargs
    ):
        """
        Execute a function with exponential backoff retry logic
        
        Args:
            func: Function to execute
            *args: Positional arguments for function
            stage_name: Name of the stage (for logging)
            **kwargs: Keyword arguments for function
            
        Returns:
            Result from function
            
        Raises:
            Exception: If all retries fail
        """
        retry_delay = self.INITIAL_RETRY_DELAY
        last_exception = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                logger.info(f"Executing {stage_name} (attempt {attempt + 1}/{self.MAX_RETRIES})")
                result = func(*args, **kwargs)
                
                if attempt > 0:
                    logger.info(f"{stage_name} succeeded after {attempt + 1} attempts")
                
                return result
                
            except Exception as e:
                last_exception = e
                logger.warning(
                    f"{stage_name} failed (attempt {attempt + 1}/{self.MAX_RETRIES}): {str(e)}"
                )
                
                if attempt < self.MAX_RETRIES - 1:
                    # Calculate exponential backoff delay
                    delay = min(retry_delay * (2 ** attempt), self.MAX_RETRY_DELAY)
                    logger.info(f"Retrying {stage_name} in {delay} seconds...")
                    time.sleep(delay)
                else:
                    logger.error(f"{stage_name} failed after {self.MAX_RETRIES} attempts")
        
        # All retries failed
        raise last_exception
    
    def _run_parallel_agents(self, repo_id: UUID) -> Dict[str, Any]:
        """
        Run Risk, Test, and Deployment agents in parallel
        
        Args:
            repo_id: Repository UUID
            
        Returns:
            Dictionary with results from all parallel agents
        """
        results = {}
        
        # Use ThreadPoolExecutor for parallel execution
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit all tasks
            futures = {
                executor.submit(
                    self._execute_with_retry,
                    self._run_risk_prediction,
                    repo_id,
                    stage_name="risk_prediction"
                ): 'risk_result',
                executor.submit(
                    self._execute_with_retry,
                    self._run_test_intelligence,
                    repo_id,
                    stage_name="test_intelligence"
                ): 'test_result',
                executor.submit(
                    self._execute_with_retry,
                    self._run_deployment_intelligence,
                    repo_id,
                    stage_name="deployment_intelligence"
                ): 'deployment_result'
            }
            
            # Collect results as they complete
            for future in as_completed(futures):
                result_key = futures[future]
                try:
                    results[result_key] = future.result()
                    logger.info(f"Parallel agent {result_key} completed successfully")
                except Exception as e:
                    logger.error(f"Parallel agent {result_key} failed: {str(e)}")
                    raise
        
        return results
    
    def _get_context_summary(self) -> Dict[str, Any]:
        """
        Get a summary of the current context
        
        Returns:
            Dictionary with context summary
        """
        summary = {
            'repo_id': str(self.context.get('repo_id', '')),
            'stages_completed': list(self.intermediate_results.keys()),
            'has_ingestion_result': 'ingestion_result' in self.context,
            'has_code_analysis_result': 'code_analysis_result' in self.context,
            'has_risk_result': 'risk_result' in self.context,
            'has_test_result': 'test_result' in self.context,
            'has_deployment_result': 'deployment_result' in self.context,
            'has_business_impact_result': 'business_impact_result' in self.context
        }
        
        return summary
    
    def _run_ingestion(
        self,
        repo_id: UUID,
        repo_url: str,
        access_token: str,
        full_scan: bool
    ):
        """Run ingestion agent"""
        # Get repository to check last_analyzed_at
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == repo_id
        ).first()
        
        since_date = None if full_scan else repo.last_analyzed_at
        
        input_data = IngestionInput(
            repo_id=repo_id,
            repo_url=repo_url,
            access_token=access_token,
            since_date=since_date
        )
        
        return self.ingestion_agent.run(input_data)
    
    def _run_code_analysis(self, repo_id: UUID, repo_url: str):
        """Run code analysis agent"""
        input_data = CodeAnalysisInput(
            repo_id=repo_id,
            repo_url=repo_url,
            file_paths=[],  # Will be populated from commits
            commit_history=[]  # Will be fetched from database
        )
        
        return self.code_analysis_agent.run(input_data)
    
    def _run_risk_prediction(self, repo_id: UUID):
        """Run risk prediction agent"""
        input_data = RiskPredictionInput(
            repo_id=repo_id,
            file_metrics=[],  # Will be fetched from database
            test_coverage={},  # Will be fetched from database
            deployment_history=[]  # Will be fetched from database
        )
        
        return self.risk_prediction_agent.run(input_data)
    
    def _run_test_intelligence(self, repo_id: UUID):
        """Run test intelligence agent"""
        input_data = TestIntelligenceInput(
            repo_id=repo_id,
            coverage_data={},  # Will be fetched from database
            test_execution_history=[],  # Placeholder
            critical_paths=[]  # Will be determined from risk analysis
        )
        
        return self.test_intelligence_agent.run(input_data)
    
    def _run_deployment_intelligence(self, repo_id: UUID):
        """Run deployment intelligence agent"""
        input_data = DeploymentIntelligenceInput(
            repo_id=repo_id,
            deployment_events=[],  # Will be fetched from database
            incident_history=[]  # Placeholder
        )
        
        return self.deployment_intelligence_agent.run(input_data)
    
    def _run_business_impact(self, repo_id: UUID):
        """Run business impact agent"""
        # Get business config from database
        from app.models.business_config import BusinessConfig
        
        config = self.db.query(BusinessConfig).filter(
            BusinessConfig.repo_id == repo_id
        ).first()
        
        input_data = BusinessImpactInput(
            repo_id=repo_id,
            risk_predictions=[],  # Will be fetched from database
            business_config=config
        )
        
        return self.business_impact_agent.run(input_data)
    
    def generate_report(
        self,
        repo_id: UUID,
        report_type: str
    ):
        """
        Generate a report (CEO or technical)
        
        Args:
            repo_id: Repository UUID
            report_type: 'ceo' or 'technical'
            
        Returns:
            ReportGenerationOutput
        """
        logger.info(f"Generating {report_type} report for repo {repo_id}")
        
        # Get repository
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == repo_id
        ).first()
        
        if not repo:
            raise ValueError(f"Repository {repo_id} not found")
        
        input_data = ReportGenerationInput(
            repo_id=repo_id,
            health_score=repo.health_score or 50.0,
            risk_predictions=[],  # Will be fetched from database
            business_impact={},  # Will be fetched from database
            test_intelligence={},  # Will be fetched from database
            deployment_intelligence={},  # Will be fetched from database
            report_type=report_type
        )
        
        return self.report_generation_agent.run(input_data)
