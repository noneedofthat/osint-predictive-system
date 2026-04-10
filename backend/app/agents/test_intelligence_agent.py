"""
Test Intelligence Agent - Analyzes test coverage and quality

This agent is responsible for:
1. Analyzing test coverage from coverage reports
2. Identifying untested critical paths
3. Calculating test-to-code ratio
4. Detecting flaky tests from historical data
5. Recommending testing priorities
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

logger = logging.getLogger(__name__)


class TestRecommendation:
    """Data class for test recommendation"""
    def __init__(
        self,
        file_path: str,
        priority: str,
        reason: str,
        estimated_effort: str
    ):
        self.file_path = file_path
        self.priority = priority
        self.reason = reason
        self.estimated_effort = estimated_effort


class TestIntelligenceInput:
    """Input data for test intelligence agent"""
    def __init__(
        self,
        repo_id: UUID,
        coverage_data: dict[str, float],
        test_execution_history: list[dict],
        critical_paths: list[str]
    ):
        self.repo_id = repo_id
        self.coverage_data = coverage_data
        self.test_execution_history = test_execution_history
        self.critical_paths = critical_paths


class TestIntelligenceOutput:
    """Output data from test intelligence agent"""
    def __init__(
        self,
        repo_id: UUID,
        overall_coverage: float,
        untested_critical_files: list[str],
        flaky_tests: list[str],
        test_recommendations: list[TestRecommendation]
    ):
        self.repo_id = repo_id
        self.overall_coverage = overall_coverage
        self.untested_critical_files = untested_critical_files
        self.flaky_tests = flaky_tests
        self.test_recommendations = test_recommendations


class TestIntelligenceAgent:
    """
    Agent for analyzing test coverage and quality
    
    Provides insights on:
    - Overall test coverage
    - Untested critical paths
    - Flaky test detection
    - Testing priorities
    """
    
    # Thresholds
    CRITICAL_COVERAGE_THRESHOLD = 50  # percentage
    HIGH_COMPLEXITY_THRESHOLD = 15
    FLAKY_FAILURE_RATE = 0.2  # 20% failure rate
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Test Intelligence Agent"
    
    def run(self, input_data: TestIntelligenceInput) -> TestIntelligenceOutput:
        """
        Execute the test intelligence analysis
        
        Args:
            input_data: TestIntelligenceInput with coverage and test data
            
        Returns:
            TestIntelligenceOutput with analysis results
        """
        logger.info(f"Starting test intelligence analysis for repo {input_data.repo_id}")
        
        # Get file metrics
        file_metrics = self.db.query(FileMetric).filter(
            FileMetric.repo_id == input_data.repo_id
        ).order_by(FileMetric.analyzed_at.desc()).all()
        
        # Get test coverage data
        coverage_data = self.db.query(TestCoverage).filter(
            TestCoverage.repo_id == input_data.repo_id
        ).all()
        
        # Calculate overall coverage
        overall_coverage = self._calculate_overall_coverage(coverage_data)
        
        # Identify untested critical files
        untested_critical_files = self._identify_untested_critical_files(
            file_metrics,
            coverage_data
        )
        
        # Detect flaky tests (placeholder - would need test execution history)
        flaky_tests = self._detect_flaky_tests(input_data.repo_id)
        
        # Generate test recommendations
        test_recommendations = self._generate_test_recommendations(
            file_metrics,
            coverage_data
        )
        
        logger.info(
            f"Test intelligence complete: {overall_coverage:.1f}% coverage, "
            f"{len(untested_critical_files)} untested critical files, "
            f"{len(flaky_tests)} flaky tests"
        )
        
        return TestIntelligenceOutput(
            repo_id=input_data.repo_id,
            overall_coverage=overall_coverage,
            untested_critical_files=untested_critical_files,
            flaky_tests=flaky_tests,
            test_recommendations=test_recommendations
        )
    
    def _calculate_overall_coverage(
        self,
        coverage_data: list[TestCoverage]
    ) -> float:
        """
        Calculate overall test coverage percentage
        
        Args:
            coverage_data: List of TestCoverage objects
            
        Returns:
            Overall coverage percentage (0-100)
        """
        if not coverage_data:
            return 0.0
        
        total_lines = sum(c.lines_total for c in coverage_data)
        covered_lines = sum(c.lines_covered for c in coverage_data)
        
        if total_lines == 0:
            return 0.0
        
        return (covered_lines / total_lines) * 100
    
    def _identify_untested_critical_files(
        self,
        file_metrics: list[FileMetric],
        coverage_data: list[TestCoverage]
    ) -> list[str]:
        """
        Identify critical files with low or no test coverage
        
        Critical files are those with:
        - High complexity (>= threshold)
        - High churn (>= threshold)
        - Low coverage (< threshold)
        
        Args:
            file_metrics: List of FileMetric objects
            coverage_data: List of TestCoverage objects
            
        Returns:
            List of file paths
        """
        # Build coverage map
        coverage_map = {c.file_path: c.coverage_percentage for c in coverage_data}
        
        untested_critical = []
        
        for metric in file_metrics:
            # Check if file is critical
            is_critical = (
                metric.complexity >= self.HIGH_COMPLEXITY_THRESHOLD or
                metric.churn >= 300  # High churn threshold
            )
            
            if not is_critical:
                continue
            
            # Check coverage
            coverage = coverage_map.get(metric.file_path, 0.0)
            
            if coverage < self.CRITICAL_COVERAGE_THRESHOLD:
                untested_critical.append(metric.file_path)
        
        return untested_critical
    
    def _detect_flaky_tests(self, repo_id: UUID) -> list[str]:
        """
        Detect flaky tests from execution history
        
        A flaky test is one that:
        - Sometimes passes, sometimes fails
        - Has inconsistent behavior across runs
        
        Args:
            repo_id: Repository UUID
            
        Returns:
            List of flaky test names
        """
        # Placeholder implementation
        # In real implementation, would analyze test execution history
        # from CI/CD system or test runner logs
        
        # For now, return empty list
        return []
    
    def _generate_test_recommendations(
        self,
        file_metrics: list[FileMetric],
        coverage_data: list[TestCoverage]
    ) -> list[TestRecommendation]:
        """
        Generate prioritized test recommendations
        
        Args:
            file_metrics: List of FileMetric objects
            coverage_data: List of TestCoverage objects
            
        Returns:
            List of TestRecommendation objects
        """
        # Build coverage map
        coverage_map = {c.file_path: c.coverage_percentage for c in coverage_data}
        
        recommendations = []
        
        for metric in file_metrics:
            coverage = coverage_map.get(metric.file_path, 0.0)
            
            # Skip well-tested files
            if coverage >= 80:
                continue
            
            # Determine priority
            priority = self._determine_test_priority(metric, coverage)
            
            # Generate reason
            reason = self._generate_test_reason(metric, coverage)
            
            # Estimate effort
            effort = self._estimate_test_effort(metric)
            
            recommendations.append(TestRecommendation(
                file_path=metric.file_path,
                priority=priority,
                reason=reason,
                estimated_effort=effort
            ))
        
        # Sort by priority (high -> medium -> low)
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda r: priority_order[r.priority])
        
        # Return top 20 recommendations
        return recommendations[:20]
    
    def _determine_test_priority(
        self,
        metric: FileMetric,
        coverage: float
    ) -> str:
        """
        Determine test priority based on metrics
        
        Returns:
            'high', 'medium', or 'low'
        """
        # High priority: critical files with low coverage
        if (metric.complexity >= self.HIGH_COMPLEXITY_THRESHOLD or
            metric.churn >= 500) and coverage < 30:
            return 'high'
        
        # Medium priority: moderately complex files with low coverage
        if (metric.complexity >= 10 or metric.churn >= 300) and coverage < 50:
            return 'medium'
        
        # Low priority: everything else
        return 'low'
    
    def _generate_test_reason(
        self,
        metric: FileMetric,
        coverage: float
    ) -> str:
        """Generate human-readable reason for test recommendation"""
        reasons = []
        
        if metric.complexity >= self.HIGH_COMPLEXITY_THRESHOLD:
            reasons.append(f"high complexity ({metric.complexity})")
        
        if metric.churn >= 500:
            reasons.append(f"high churn ({metric.churn} lines)")
        
        if coverage < 30:
            reasons.append(f"very low coverage ({coverage:.1f}%)")
        elif coverage < 50:
            reasons.append(f"low coverage ({coverage:.1f}%)")
        
        if metric.unique_authors == 1:
            reasons.append("single contributor")
        
        if not reasons:
            reasons.append("improve test coverage")
        
        return "Test needed: " + ", ".join(reasons)
    
    def _estimate_test_effort(self, metric: FileMetric) -> str:
        """
        Estimate effort to write tests
        
        Returns:
            'small', 'medium', or 'large'
        """
        # Based on complexity and LOC
        if metric.complexity >= 20 or metric.lines_of_code >= 500:
            return 'large'
        elif metric.complexity >= 10 or metric.lines_of_code >= 200:
            return 'medium'
        else:
            return 'small'
    
    def store_coverage_data(
        self,
        repo_id: UUID,
        coverage_report: dict[str, dict]
    ) -> None:
        """
        Store test coverage data in database
        
        Args:
            repo_id: Repository UUID
            coverage_report: Coverage data (file_path -> {coverage, lines_covered, lines_total})
        """
        measured_at = datetime.utcnow()
        
        for file_path, data in coverage_report.items():
            # Check if coverage already exists
            existing = self.db.query(TestCoverage).filter(
                and_(
                    TestCoverage.repo_id == repo_id,
                    TestCoverage.file_path == file_path
                )
            ).first()
            
            if existing:
                # Update existing
                existing.coverage_percentage = data['coverage']
                existing.lines_covered = data['lines_covered']
                existing.lines_total = data['lines_total']
                existing.measured_at = measured_at
            else:
                # Create new
                coverage = TestCoverage(
                    repo_id=repo_id,
                    file_path=file_path,
                    coverage_percentage=data['coverage'],
                    lines_covered=data['lines_covered'],
                    lines_total=data['lines_total'],
                    measured_at=measured_at
                )
                self.db.add(coverage)
        
        self.db.commit()
