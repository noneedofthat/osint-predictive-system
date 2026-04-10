"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2026-04-10 06:05:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Repositories table
    op.create_table(
        'repositories',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('repo_url', sa.Text(), nullable=False),
        sa.Column('access_token_encrypted', sa.Text(), nullable=False),
        sa.Column('owner_id', UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.Column('last_analyzed_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('health_score', sa.Float(), nullable=True),
        sa.UniqueConstraint('repo_url', 'owner_id', name='uq_repo_owner')
    )
    
    # Commits table
    op.create_table(
        'commits',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('commit_hash', sa.String(40), nullable=False),
        sa.Column('author_name', sa.String(255), nullable=True),
        sa.Column('author_email', sa.String(255), nullable=True),
        sa.Column('commit_date', sa.TIMESTAMP(), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('files_changed', sa.Integer(), nullable=True),
        sa.Column('insertions', sa.Integer(), nullable=True),
        sa.Column('deletions', sa.Integer(), nullable=True),
        sa.UniqueConstraint('repo_id', 'commit_hash', name='uq_repo_commit')
    )
    op.create_index('idx_commits_repo_date', 'commits', ['repo_id', sa.text('commit_date DESC')])
    
    # File Metrics table
    op.create_table(
        'file_metrics',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('file_path', sa.Text(), nullable=False),
        sa.Column('complexity', sa.Integer(), nullable=False),
        sa.Column('churn', sa.Integer(), nullable=False),
        sa.Column('lines_of_code', sa.Integer(), nullable=False),
        sa.Column('last_modified', sa.TIMESTAMP(), nullable=False),
        sa.Column('primary_author', sa.String(255), nullable=True),
        sa.Column('unique_authors', sa.Integer(), nullable=True),
        sa.Column('change_frequency', sa.Integer(), nullable=True),
        sa.Column('analyzed_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.UniqueConstraint('repo_id', 'file_path', 'analyzed_at', name='uq_repo_file_analyzed')
    )
    op.create_index('idx_file_metrics_repo', 'file_metrics', ['repo_id'])
    op.create_index('idx_file_metrics_complexity', 'file_metrics', [sa.text('complexity DESC')])
    
    # Health Scores table
    op.create_table(
        'health_scores',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('component_name', sa.String(255), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('complexity_score', sa.Float(), nullable=True),
        sa.Column('churn_score', sa.Float(), nullable=True),
        sa.Column('test_coverage_score', sa.Float(), nullable=True),
        sa.Column('ownership_score', sa.Float(), nullable=True),
        sa.Column('deployment_stability_score', sa.Float(), nullable=True),
        sa.Column('calculated_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.CheckConstraint('score >= 0 AND score <= 100', name='ck_health_score_range')
    )
    op.create_index('idx_health_scores_repo', 'health_scores', ['repo_id', sa.text('calculated_at DESC')])
    
    # Risk Predictions table
    op.create_table(
        'risk_predictions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('component_name', sa.String(255), nullable=False),
        sa.Column('risk_score', sa.Float(), nullable=False),
        sa.Column('failure_likelihood', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('explanation', sa.Text(), nullable=False),
        sa.Column('contributing_factors', JSONB, nullable=True),
        sa.Column('data_sources', JSONB, nullable=True),
        sa.Column('predicted_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.CheckConstraint('risk_score >= 0 AND risk_score <= 100', name='ck_risk_score_range')
    )
    op.create_index('idx_risk_predictions_repo', 'risk_predictions', ['repo_id', sa.text('predicted_at DESC')])
    op.create_index('idx_risk_predictions_score', 'risk_predictions', [sa.text('risk_score DESC')])
    
    # Test Coverage table
    op.create_table(
        'test_coverage',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('file_path', sa.Text(), nullable=False),
        sa.Column('coverage_percentage', sa.Float(), nullable=False),
        sa.Column('lines_covered', sa.Integer(), nullable=True),
        sa.Column('lines_total', sa.Integer(), nullable=True),
        sa.Column('measured_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.CheckConstraint('coverage_percentage >= 0 AND coverage_percentage <= 100', name='ck_coverage_range')
    )
    op.create_index('idx_test_coverage_repo', 'test_coverage', ['repo_id'])
    
    # Deployment Events table
    op.create_table(
        'deployment_events',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('environment', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=True),
        sa.Column('deployed_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deployed_by', sa.String(255), nullable=True)
    )
    op.create_index('idx_deployment_events_repo', 'deployment_events', ['repo_id', sa.text('deployed_at DESC')])
    
    # Business Impact table
    op.create_table(
        'business_impact',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('total_risk_cost', sa.Float(), nullable=False),
        sa.Column('downtime_cost_30d', sa.Float(), nullable=True),
        sa.Column('downtime_cost_60d', sa.Float(), nullable=True),
        sa.Column('downtime_cost_90d', sa.Float(), nullable=True),
        sa.Column('bug_cost_30d', sa.Float(), nullable=True),
        sa.Column('bug_cost_60d', sa.Float(), nullable=True),
        sa.Column('bug_cost_90d', sa.Float(), nullable=True),
        sa.Column('delay_cost_30d', sa.Float(), nullable=True),
        sa.Column('delay_cost_60d', sa.Float(), nullable=True),
        sa.Column('delay_cost_90d', sa.Float(), nullable=True),
        sa.Column('confidence_lower', sa.Float(), nullable=True),
        sa.Column('confidence_upper', sa.Float(), nullable=True),
        sa.Column('calculated_at', sa.TIMESTAMP(), server_default=sa.text('NOW()'))
    )
    op.create_index('idx_business_impact_repo', 'business_impact', ['repo_id', sa.text('calculated_at DESC')])
    
    # Reports table
    op.create_table(
        'reports',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('report_type', sa.String(50), nullable=False),
        sa.Column('pdf_path', sa.Text(), nullable=True),
        sa.Column('json_path', sa.Text(), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('generated_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.Column('generated_by', UUID(as_uuid=True), nullable=True)
    )
    op.create_index('idx_reports_repo', 'reports', ['repo_id', sa.text('generated_at DESC')])
    
    # Background Jobs table
    op.create_table(
        'background_jobs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('job_id', sa.String(255), nullable=False, unique=True),
        sa.Column('task_name', sa.String(255), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('progress', sa.Integer(), server_default=sa.text('0')),
        sa.Column('result', JSONB, nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('NOW()'))
    )
    op.create_index('idx_background_jobs_status', 'background_jobs', ['status', 'created_at'])
    
    # Business Configuration table
    op.create_table(
        'business_config',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('repo_id', UUID(as_uuid=True), sa.ForeignKey('repositories.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('revenue_per_hour', sa.Float(), nullable=False),
        sa.Column('dev_cost_per_hour', sa.Float(), nullable=False),
        sa.Column('opportunity_cost_per_day', sa.Float(), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('NOW()'))
    )


def downgrade() -> None:
    op.drop_table('business_config')
    op.drop_table('background_jobs')
    op.drop_table('reports')
    op.drop_table('business_impact')
    op.drop_table('deployment_events')
    op.drop_table('test_coverage')
    op.drop_table('risk_predictions')
    op.drop_table('health_scores')
    op.drop_table('file_metrics')
    op.drop_table('commits')
    op.drop_table('repositories')
