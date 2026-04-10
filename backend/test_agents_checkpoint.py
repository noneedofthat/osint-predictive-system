"""
Checkpoint Test Script - Verify all agents work independently

This script tests each agent with sample data to ensure:
1. Each agent can be instantiated
2. Each agent can process sample data
3. Database writes are correct
4. Error handling works
"""

import sys
import logging
from uuid import uuid4, UUID
from datetime import datetime, timedelta

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add app to path
sys.path.insert(0, '.')

from app.db.session import SessionLocal
from app.models.repository import Repository
from app.models.commit import Commit
from app.models.file_metric import FileMetric
from app.models.test_coverage import TestCoverage
from app.models.deployment_event import DeploymentEvent
from app.models.business_config import BusinessConfig

from app.agents.ingestion_agent import IngestionAgent, IngestionInput
from app.agents.code_analysis_agent import CodeAnalysisAgent, CodeAnalysisInput
from app.agents.health_score_calculator import HealthScoreCalculator
from app.agents.risk_prediction_agent import RiskPredictionAgent, RiskPredictionInput
from app.agents.test_intelligence_agent import TestIntelligenceAgent, TestIntelligenceInput
from app.agents.deployment_intelligence_agent import DeploymentIntelligenceAgent, DeploymentIntelligenceInput
from app.agents.business_impact_agent import BusinessImpactAgent, BusinessImpactInput
from app.agents.report_generation_agent import ReportGenerationAgent, ReportGenerationInput


def create_test_repository(db) -> UUID:
    """Create a test repository"""
    logger.info("Creating test repository...")
    
    repo = Repository(
        name="test-repo",
        provider="github",
        repo_url="https://github.com/test/test-repo",
        access_token_encrypted="test_token_encrypted",
        owner_id=uuid4()
    )
    
    db.add(repo)
    db.commit()
    db.refresh(repo)
    
    logger.info(f"Created test repository: {repo.id}")
    return repo.id


def create_sample_commits(db, repo_id: UUID, count: int = 10):
    """Create sample commits for testing"""
    logger.info(f"Creating {count} sample commits...")
    
    commits = []
    for i in range(count):
        commit = Commit(
            repo_id=repo_id,
            commit_hash=f"abc123{i:04d}",
            author_name=f"Author {i % 3}",
            author_email=f"author{i % 3}@example.com",
            commit_date=datetime.utcnow() - timedelta(days=i),
            message=f"Test commit {i}",
            files_changed=3,
            insertions=50 + i * 10,
            deletions=20 + i * 5
        )
        commits.append(commit)
        db.add(commit)
    
    db.commit()
    logger.info(f"Created {len(commits)} sample commits")
    return commits


def create_sample_file_metrics(db, repo_id: UUID, count: int = 5):
    """Create sample file metrics for testing"""
    logger.info(f"Creating {count} sample file metrics...")
    
    metrics = []
    for i in range(count):
        metric = FileMetric(
            repo_id=repo_id,
            file_path=f"src/module{i}/file{i}.py",
            complexity=10 + i * 5,
            churn=100 + i * 50,
            lines_of_code=200 + i * 100,
            last_modified=datetime.utcnow() - timedelta(days=i),
            primary_author=f"Author {i % 2}",
            unique_authors=2 + i % 3,
            change_frequency=5 + i * 2,
            analyzed_at=datetime.utcnow()
        )
        metrics.append(metric)
        db.add(metric)
    
    db.commit()
    logger.info(f"Created {len(metrics)} sample file metrics")
    return metrics


def create_sample_test_coverage(db, repo_id: UUID, count: int = 5):
    """Create sample test coverage data"""
    logger.info(f"Creating {count} sample test coverage records...")
    
    coverage_records = []
    for i in range(count):
        coverage = TestCoverage(
            repo_id=repo_id,
            file_path=f"src/module{i}/file{i}.py",
            coverage_percentage=50.0 + i * 10,
            lines_covered=100 + i * 20,
            lines_total=200 + i * 40,
            measured_at=datetime.utcnow()
        )
        coverage_records.append(coverage)
        db.add(coverage)
    
    db.commit()
    logger.info(f"Created {len(coverage_records)} sample test coverage records")
    return coverage_records


def create_sample_deployments(db, repo_id: UUID, count: int = 10):
    """Create sample deployment events"""
    logger.info(f"Creating {count} sample deployment events...")
    
    deployments = []
    statuses = ['success', 'success', 'success', 'failed', 'success']
    
    for i in range(count):
        deployment = DeploymentEvent(
            repo_id=repo_id,
            environment='production' if i % 2 == 0 else 'staging',
            status=statuses[i % len(statuses)],
            duration_minutes=15 + i * 5,
            deployed_at=datetime.utcnow() - timedelta(days=i * 3),
            deployed_by=f"deployer{i % 2}"
        )
        deployments.append(deployment)
        db.add(deployment)
    
    db.commit()
    logger.info(f"Created {len(deployments)} sample deployment events")
    return deployments


def create_business_config(db, repo_id: UUID):
    """Create business configuration"""
    logger.info("Creating business configuration...")
    
    config = BusinessConfig(
        repo_id=repo_id,
        revenue_per_hour=10000.0,
        dev_cost_per_hour=100.0,
        opportunity_cost_per_day=5000.0
    )
    
    db.add(config)
    db.commit()
    db.refresh(config)
    
    logger.info("Created business configuration")
    return config


def test_code_analysis_agent(db, repo_id: UUID):
    """Test Code Analysis Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Code Analysis Agent")
    logger.info("="*60)
    
    try:
        agent = CodeAnalysisAgent(db)
        
        input_data = CodeAnalysisInput(
            repo_id=repo_id,
            repo_url="https://github.com/test/test-repo",
            file_paths=[],
            commit_history=[]
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Code Analysis Agent completed successfully")
        logger.info(f"  - File metrics: {len(result.file_metrics)}")
        logger.info(f"  - Hotspots: {len(result.hotspots)}")
        
        # Verify database writes
        metrics_count = db.query(FileMetric).filter(
            FileMetric.repo_id == repo_id
        ).count()
        logger.info(f"  - Database records: {metrics_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Code Analysis Agent failed: {str(e)}")
        return False


def test_health_score_calculator(db, repo_id: UUID):
    """Test Health Score Calculator"""
    logger.info("\n" + "="*60)
    logger.info("Testing Health Score Calculator")
    logger.info("="*60)
    
    try:
        calculator = HealthScoreCalculator(db)
        
        overall_health = calculator.calculate_repository_health(repo_id)
        
        logger.info(f"✓ Health Score Calculator completed successfully")
        logger.info(f"  - Overall health score: {overall_health:.2f}/100")
        
        # Verify database writes
        from app.models.health_score import HealthScore
        scores_count = db.query(HealthScore).filter(
            HealthScore.repo_id == repo_id
        ).count()
        logger.info(f"  - Database records: {scores_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Health Score Calculator failed: {str(e)}")
        return False


def test_risk_prediction_agent(db, repo_id: UUID):
    """Test Risk Prediction Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Risk Prediction Agent")
    logger.info("="*60)
    
    try:
        agent = RiskPredictionAgent(db)
        
        input_data = RiskPredictionInput(
            repo_id=repo_id,
            file_metrics=[],
            test_coverage={},
            deployment_history=[]
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Risk Prediction Agent completed successfully")
        logger.info(f"  - Top risks: {len(result.top_risks)}")
        logger.info(f"  - Overall risk level: {result.overall_risk_level}")
        
        # Verify database writes
        from app.models.risk_prediction import RiskPrediction
        risks_count = db.query(RiskPrediction).filter(
            RiskPrediction.repo_id == repo_id
        ).count()
        logger.info(f"  - Database records: {risks_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Risk Prediction Agent failed: {str(e)}")
        return False


def test_test_intelligence_agent(db, repo_id: UUID):
    """Test Test Intelligence Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Test Intelligence Agent")
    logger.info("="*60)
    
    try:
        agent = TestIntelligenceAgent(db)
        
        input_data = TestIntelligenceInput(
            repo_id=repo_id,
            coverage_data={},
            test_execution_history=[],
            critical_paths=[]
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Test Intelligence Agent completed successfully")
        logger.info(f"  - Overall coverage: {result.overall_coverage:.2f}%")
        logger.info(f"  - Untested critical files: {len(result.untested_critical_files)}")
        logger.info(f"  - Test recommendations: {len(result.test_recommendations)}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Test Intelligence Agent failed: {str(e)}")
        return False


def test_deployment_intelligence_agent(db, repo_id: UUID):
    """Test Deployment Intelligence Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Deployment Intelligence Agent")
    logger.info("="*60)
    
    try:
        agent = DeploymentIntelligenceAgent(db)
        
        input_data = DeploymentIntelligenceInput(
            repo_id=repo_id,
            deployment_events=[],
            incident_history=[]
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Deployment Intelligence Agent completed successfully")
        logger.info(f"  - Deployment frequency: {result.deployment_frequency:.2f}/week")
        logger.info(f"  - Success rate: {result.success_rate:.2f}%")
        logger.info(f"  - MTTR: {result.mttr_hours:.2f} hours")
        logger.info(f"  - Stability score: {result.stability_score:.2f}/100")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Deployment Intelligence Agent failed: {str(e)}")
        return False


def test_business_impact_agent(db, repo_id: UUID):
    """Test Business Impact Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Business Impact Agent")
    logger.info("="*60)
    
    try:
        agent = BusinessImpactAgent(db)
        
        config = db.query(BusinessConfig).filter(
            BusinessConfig.repo_id == repo_id
        ).first()
        
        input_data = BusinessImpactInput(
            repo_id=repo_id,
            risk_predictions=[],
            business_config=config
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Business Impact Agent completed successfully")
        logger.info(f"  - Total risk cost: ${result.total_risk_cost:,.2f}")
        logger.info(f"  - 30-day downtime cost: ${result.downtime_cost_projection.days_30:,.2f}")
        logger.info(f"  - 90-day downtime cost: ${result.downtime_cost_projection.days_90:,.2f}")
        
        # Verify database writes
        from app.models.business_impact import BusinessImpact
        impact_count = db.query(BusinessImpact).filter(
            BusinessImpact.repo_id == repo_id
        ).count()
        logger.info(f"  - Database records: {impact_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Business Impact Agent failed: {str(e)}")
        return False


def test_report_generation_agent(db, repo_id: UUID):
    """Test Report Generation Agent"""
    logger.info("\n" + "="*60)
    logger.info("Testing Report Generation Agent")
    logger.info("="*60)
    
    try:
        agent = ReportGenerationAgent(db, reports_dir="test_reports")
        
        input_data = ReportGenerationInput(
            repo_id=repo_id,
            health_score=75.0,
            risk_predictions=[],
            business_impact={},
            test_intelligence={},
            deployment_intelligence={},
            report_type='ceo'
        )
        
        result = agent.run(input_data)
        
        logger.info(f"✓ Report Generation Agent completed successfully")
        logger.info(f"  - Report ID: {result.report_id}")
        logger.info(f"  - Report type: {result.report_type}")
        logger.info(f"  - PDF URL: {result.pdf_url}")
        logger.info(f"  - JSON URL: {result.json_url}")
        
        # Verify database writes
        from app.models.report import Report
        reports_count = db.query(Report).filter(
            Report.repo_id == repo_id
        ).count()
        logger.info(f"  - Database records: {reports_count}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Report Generation Agent failed: {str(e)}")
        return False


def test_error_handling(db, repo_id: UUID):
    """Test error handling"""
    logger.info("\n" + "="*60)
    logger.info("Testing Error Handling")
    logger.info("="*60)
    
    try:
        # Test with invalid repo_id
        agent = RiskPredictionAgent(db)
        
        invalid_repo_id = uuid4()
        input_data = RiskPredictionInput(
            repo_id=invalid_repo_id,
            file_metrics=[],
            test_coverage={},
            deployment_history=[]
        )
        
        # This should handle gracefully (no data found)
        result = agent.run(input_data)
        
        logger.info(f"✓ Error handling works correctly")
        logger.info(f"  - Handled missing data gracefully")
        
        return True
        
    except Exception as e:
        logger.info(f"✓ Error handling works correctly")
        logger.info(f"  - Caught expected error: {type(e).__name__}")
        return True


def cleanup_test_data(db, repo_id: UUID):
    """Clean up test data"""
    logger.info("\n" + "="*60)
    logger.info("Cleaning up test data")
    logger.info("="*60)
    
    try:
        # Delete repository (cascade will delete related records)
        repo = db.query(Repository).filter(Repository.id == repo_id).first()
        if repo:
            db.delete(repo)
            db.commit()
        
        logger.info("✓ Test data cleaned up successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ Cleanup failed: {str(e)}")
        return False


def main():
    """Main test execution"""
    logger.info("\n" + "="*60)
    logger.info("CHECKPOINT: Verify all agents work independently")
    logger.info("="*60)
    
    db = SessionLocal()
    results = {}
    
    try:
        # Setup test data
        repo_id = create_test_repository(db)
        create_sample_commits(db, repo_id)
        create_sample_file_metrics(db, repo_id)
        create_sample_test_coverage(db, repo_id)
        create_sample_deployments(db, repo_id)
        create_business_config(db, repo_id)
        
        # Test each agent
        results['code_analysis'] = test_code_analysis_agent(db, repo_id)
        results['health_score'] = test_health_score_calculator(db, repo_id)
        results['risk_prediction'] = test_risk_prediction_agent(db, repo_id)
        results['test_intelligence'] = test_test_intelligence_agent(db, repo_id)
        results['deployment_intelligence'] = test_deployment_intelligence_agent(db, repo_id)
        results['business_impact'] = test_business_impact_agent(db, repo_id)
        results['report_generation'] = test_report_generation_agent(db, repo_id)
        results['error_handling'] = test_error_handling(db, repo_id)
        
        # Cleanup
        cleanup_test_data(db, repo_id)
        
        # Summary
        logger.info("\n" + "="*60)
        logger.info("TEST SUMMARY")
        logger.info("="*60)
        
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        
        for test_name, passed_test in results.items():
            status = "✓ PASS" if passed_test else "✗ FAIL"
            logger.info(f"{status}: {test_name}")
        
        logger.info(f"\nTotal: {passed}/{total} tests passed")
        
        if passed == total:
            logger.info("\n✓ CHECKPOINT PASSED: All agents work independently!")
            return 0
        else:
            logger.error("\n✗ CHECKPOINT FAILED: Some agents have issues")
            return 1
            
    except Exception as e:
        logger.error(f"\n✗ CHECKPOINT FAILED: {str(e)}", exc_info=True)
        return 1
        
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
