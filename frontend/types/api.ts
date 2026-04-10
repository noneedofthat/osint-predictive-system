// Repository Types
export interface Repository {
  id: string;
  name: string;
  provider: 'github' | 'gitlab';
  repo_url: string;
  owner_id: string;
  created_at: string;
  last_analyzed_at: string | null;
  health_score: number | null;
}

export interface RepositoryConnectRequest {
  provider: 'github' | 'gitlab';
  repo_url: string;
  access_token: string;
}

// Health Score Types
export interface ComponentHealth {
  name: string;
  score: number;
  breakdown: {
    complexity_score?: number;
    churn_score?: number;
    test_coverage_score?: number;
    ownership_score?: number;
    deployment_stability_score?: number;
  };
  status: 'healthy' | 'warning' | 'critical';
}

export interface HealthScoreResponse {
  repo_id: string;
  overall_score: number;
  components: ComponentHealth[];
  last_updated: string;
}

// Risk Prediction Types
export interface RiskComponent {
  component_name: string;
  risk_score: number;
  failure_likelihood: number;
  confidence: number;
  explanation: string;
  contributing_factors: string[];
  data_sources: string[];
}

export interface RiskPredictionResponse {
  repo_id: string;
  overall_risk_level: 'low' | 'medium' | 'high' | 'critical';
  top_risks: RiskComponent[];
  total_components_analyzed: number;
  last_updated: string;
}

// Business Impact Types
export interface ProjectionData {
  days_30: number;
  days_60: number;
  days_90: number;
  confidence_interval: [number, number];
}

export interface BusinessImpactResponse {
  repo_id: string;
  total_risk_cost: number;
  projections: {
    downtime_cost: ProjectionData;
    bug_cost: ProjectionData;
    delay_cost: ProjectionData;
  };
  recommendations: string[];
  last_updated: string;
}

export interface BusinessConfig {
  revenue_per_hour: number;
  dev_cost_per_hour: number;
  opportunity_cost_per_day: number;
}

// Report Types
export interface Report {
  id: string;
  repo_id: string;
  report_type: 'ceo' | 'technical';
  pdf_path: string | null;
  json_path: string | null;
  summary: string;
  generated_at: string;
  generated_by: string;
}

export interface ReportGenerateRequest {
  report_type: 'ceo' | 'technical';
}

// Analysis Types
export interface AnalysisTriggerRequest {
  repo_id: string;
  full_scan?: boolean;
}

export interface AnalysisStatusResponse {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  progress: number;
  started_at: string;
  completed_at: string | null;
  error?: string;
}

// Admin Types
export interface User {
  id: string;
  email: string;
  role: 'admin' | 'viewer';
  created_at: string;
}

export interface CreateUserRequest {
  email: string;
  password: string;
  role: 'admin' | 'viewer';
}

export interface UpdateUserRoleRequest {
  role: 'admin' | 'viewer';
}

// Dashboard Types
export interface DashboardSummary {
  total_repositories: number;
  average_health_score: number;
  total_high_risks: number;
  recent_analyses: AnalysisStatusResponse[];
}
