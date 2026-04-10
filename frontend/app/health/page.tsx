'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepositories } from '@/hooks/use-repositories';
import { useHealthScoreComponents } from '@/hooks/use-health-scores';
import { Activity, TrendingUp, TrendingDown } from 'lucide-react';
import { useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

export default function HealthPage() {
  const { data: repositories } = useRepositories();
  const [selectedRepo, setSelectedRepo] = useState<string>('');

  const repoId = selectedRepo || repositories?.[0]?.id;
  const { data: components, isLoading } = useHealthScoreComponents(repoId);

  // Mock historical data
  const historicalData = [
    { month: 'Jan', overall: 65, complexity: 70, coverage: 60, ownership: 65 },
    { month: 'Feb', overall: 68, complexity: 72, coverage: 62, ownership: 67 },
    { month: 'Mar', overall: 70, complexity: 73, coverage: 65, ownership: 70 },
    { month: 'Apr', overall: 72, complexity: 75, coverage: 68, ownership: 72 },
    { month: 'May', overall: 74, complexity: 76, coverage: 70, ownership: 75 },
    { month: 'Jun', overall: 76, complexity: 78, coverage: 72, ownership: 77 },
  ];

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Health Scores
          </h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Component-level health breakdown and historical trends
          </p>
        </div>

        {/* Repository Selector */}
        {repositories && repositories.length > 0 && (
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Select Repository
            </label>
            <select
              value={selectedRepo}
              onChange={(e) => setSelectedRepo(e.target.value)}
              className="w-full max-w-md px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
            >
              {repositories.map((repo) => (
                <option key={repo.id} value={repo.id}>
                  {repo.name}
                </option>
              ))}
            </select>
          </div>
        )}

        {isLoading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading health scores...</p>
          </div>
        ) : components && components.length > 0 ? (
          <>
            {/* Historical Trends */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-8">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Historical Health Trends
              </h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={historicalData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200 dark:stroke-gray-700" />
                  <XAxis dataKey="month" className="text-gray-600 dark:text-gray-400" />
                  <YAxis className="text-gray-600 dark:text-gray-400" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgb(31 41 55)',
                      border: 'none',
                      borderRadius: '0.5rem',
                      color: 'white',
                    }}
                  />
                  <Legend />
                  <Line type="monotone" dataKey="overall" stroke="#3b82f6" strokeWidth={2} name="Overall" />
                  <Line type="monotone" dataKey="complexity" stroke="#10b981" strokeWidth={2} name="Complexity" />
                  <Line type="monotone" dataKey="coverage" stroke="#f59e0b" strokeWidth={2} name="Coverage" />
                  <Line type="monotone" dataKey="ownership" stroke="#8b5cf6" strokeWidth={2} name="Ownership" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Component Breakdown Table */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow">
              <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Component Health Breakdown
                </h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50 dark:bg-gray-700">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Component
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Overall Score
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Complexity
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Churn
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Coverage
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Trend
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                    {components.map((component, idx) => (
                      <tr key={idx} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-white">
                          {component.name}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                          <span className="font-semibold">{component.score.toFixed(0)}</span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-400">
                          {component.breakdown.complexity_score?.toFixed(0) || 'N/A'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-400">
                          {component.breakdown.churn_score?.toFixed(0) || 'N/A'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-400">
                          {component.breakdown.test_coverage_score?.toFixed(0) || 'N/A'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <span className={`px-2 py-1 text-xs font-medium rounded ${
                            component.status === 'healthy'
                              ? 'bg-green-100 dark:bg-green-900/20 text-green-600 dark:text-green-400'
                              : component.status === 'warning'
                              ? 'bg-yellow-100 dark:bg-yellow-900/20 text-yellow-600 dark:text-yellow-400'
                              : 'bg-red-100 dark:bg-red-900/20 text-red-600 dark:text-red-400'
                          }`}>
                            {component.status}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          {Math.random() > 0.5 ? (
                            <TrendingUp className="w-5 h-5 text-green-500" />
                          ) : (
                            <TrendingDown className="w-5 h-5 text-red-500" />
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Recommendations */}
            <div className="mt-8 bg-blue-50 dark:bg-blue-900/20 rounded-lg p-6">
              <h3 className="text-lg font-semibold text-blue-900 dark:text-blue-300 mb-4">
                Improvement Recommendations
              </h3>
              <ul className="space-y-2 text-sm text-blue-800 dark:text-blue-200">
                <li className="flex items-start gap-2">
                  <span className="font-medium">•</span>
                  <span>Focus on components with scores below 40 for immediate attention</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="font-medium">•</span>
                  <span>Increase test coverage for components with low coverage scores</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="font-medium">•</span>
                  <span>Refactor high-complexity components to improve maintainability</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="font-medium">•</span>
                  <span>Address ownership concentration in single-contributor components</span>
                </li>
              </ul>
            </div>
          </>
        ) : (
          <div className="text-center py-12 bg-white dark:bg-gray-800 rounded-lg shadow">
            <Activity className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              No health data available
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Run an analysis on a repository to see health scores
            </p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
