'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepository } from '@/hooks/use-repositories';
import { useHealthScore } from '@/hooks/use-health-scores';
import { useParams } from 'next/navigation';
import { Activity, TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

export default function RepositoryDetailsPage() {
  const params = useParams();
  const repoId = params.id as string;
  
  const { data: repository, isLoading: repoLoading } = useRepository(repoId);
  const { data: healthScore, isLoading: healthLoading } = useHealthScore(repoId);

  if (repoLoading || healthLoading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading repository details...</p>
          </div>
        </div>
      </DashboardLayout>
    );
  }

  if (!repository) {
    return (
      <DashboardLayout>
        <div className="p-8">
          <div className="text-center">
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Repository not found</h2>
          </div>
        </div>
      </DashboardLayout>
    );
  }

  // Mock data for charts (replace with real data when available)
  const complexityTrend = [
    { date: '2024-01', complexity: 45 },
    { date: '2024-02', complexity: 52 },
    { date: '2024-03', complexity: 48 },
    { date: '2024-04', complexity: 55 },
    { date: '2024-05', complexity: 51 },
    { date: '2024-06', complexity: 49 },
  ];

  const componentDistribution = healthScore?.components.slice(0, 5).map((comp, idx) => ({
    name: comp.name,
    value: comp.score,
    color: COLORS[idx % COLORS.length],
  })) || [];

  const getScoreStatus = (score: number) => {
    if (score >= 70) return { text: 'Healthy', color: 'text-green-600 dark:text-green-400', icon: TrendingUp };
    if (score >= 40) return { text: 'Warning', color: 'text-yellow-600 dark:text-yellow-400', icon: Minus };
    return { text: 'Critical', color: 'text-red-600 dark:text-red-400', icon: TrendingDown };
  };

  const scoreStatus = healthScore ? getScoreStatus(healthScore.overall_score) : null;

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            {repository.name}
          </h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            {repository.provider} • Last analyzed:{' '}
            {repository.last_analyzed_at
              ? new Date(repository.last_analyzed_at).toLocaleString()
              : 'Never'}
          </p>
        </div>

        {/* Health Score Gauge */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <div className="lg:col-span-1 bg-white dark:bg-gray-800 rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Overall Health Score
            </h2>
            <div className="flex flex-col items-center justify-center py-8">
              <div className="relative">
                <svg className="w-40 h-40">
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="12"
                    className="text-gray-200 dark:text-gray-700"
                  />
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="12"
                    strokeDasharray={`${(healthScore?.overall_score || 0) * 4.4} 440`}
                    strokeLinecap="round"
                    className={
                      (healthScore?.overall_score || 0) >= 70
                        ? 'text-green-500'
                        : (healthScore?.overall_score || 0) >= 40
                        ? 'text-yellow-500'
                        : 'text-red-500'
                    }
                    transform="rotate(-90 80 80)"
                  />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                  <span className="text-4xl font-bold text-gray-900 dark:text-white">
                    {healthScore?.overall_score.toFixed(0) || 'N/A'}
                  </span>
                </div>
              </div>
              {scoreStatus && (
                <div className={`mt-4 flex items-center gap-2 ${scoreStatus.color}`}>
                  <scoreStatus.icon className="w-5 h-5" />
                  <span className="font-medium">{scoreStatus.text}</span>
                </div>
              )}
            </div>
          </div>

          {/* Component Breakdown */}
          <div className="lg:col-span-2 bg-white dark:bg-gray-800 rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Component Distribution
            </h2>
            {componentDistribution.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={componentDistribution}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, value }) => `${name}: ${value.toFixed(0)}`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {componentDistribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-64 text-gray-500 dark:text-gray-400">
                No component data available
              </div>
            )}
          </div>
        </div>

        {/* Complexity Trends */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Complexity Trends
          </h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={complexityTrend}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200 dark:stroke-gray-700" />
              <XAxis dataKey="date" className="text-gray-600 dark:text-gray-400" />
              <YAxis className="text-gray-600 dark:text-gray-400" />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgb(31 41 55)',
                  border: 'none',
                  borderRadius: '0.5rem',
                  color: 'white',
                }}
              />
              <Line type="monotone" dataKey="complexity" stroke="#3b82f6" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Component Details */}
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow">
          <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Component Health Breakdown
            </h2>
          </div>
          <div className="p-6">
            {healthScore?.components && healthScore.components.length > 0 ? (
              <div className="space-y-4">
                {healthScore.components.map((component, idx) => (
                  <div
                    key={idx}
                    className="p-4 border border-gray-200 dark:border-gray-700 rounded-lg"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="font-medium text-gray-900 dark:text-white">
                        {component.name}
                      </h3>
                      <span className={`text-sm font-medium ${
                        component.status === 'healthy'
                          ? 'text-green-600 dark:text-green-400'
                          : component.status === 'warning'
                          ? 'text-yellow-600 dark:text-yellow-400'
                          : 'text-red-600 dark:text-red-400'
                      }`}>
                        {component.status.toUpperCase()}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400">
                      <span>Score: {component.score.toFixed(0)}</span>
                      {component.breakdown.complexity_score && (
                        <span>Complexity: {component.breakdown.complexity_score.toFixed(0)}</span>
                      )}
                      {component.breakdown.test_coverage_score && (
                        <span>Coverage: {component.breakdown.test_coverage_score.toFixed(0)}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                No component data available. Run an analysis to see details.
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
