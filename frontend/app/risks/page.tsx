'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepositories } from '@/hooks/use-repositories';
import { useRiskPredictions } from '@/hooks/use-risk-predictions';
import { AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

export default function RisksPage() {
  const { data: repositories } = useRepositories();
  const [selectedRepo, setSelectedRepo] = useState<string>('');
  const [expandedRisk, setExpandedRisk] = useState<number | null>(null);

  const repoId = selectedRepo || repositories?.[0]?.id;
  const { data: riskData, isLoading } = useRiskPredictions(repoId);

  const getRiskColor = (score: number) => {
    if (score >= 75) return '#ef4444'; // red
    if (score >= 50) return '#f59e0b'; // orange
    if (score >= 25) return '#eab308'; // yellow
    return '#10b981'; // green
  };

  const chartData = riskData?.top_risks.slice(0, 10).map(risk => ({
    name: risk.component_name.length > 20 
      ? risk.component_name.substring(0, 20) + '...' 
      : risk.component_name,
    score: risk.risk_score,
    color: getRiskColor(risk.risk_score),
  })) || [];

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Risk Predictions
          </h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Identify high-risk components before they cause production incidents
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
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading risk predictions...</p>
          </div>
        ) : riskData ? (
          <>
            {/* Risk Level Summary */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                      Overall Risk Level
                    </p>
                    <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white capitalize">
                      {riskData.overall_risk_level}
                    </p>
                  </div>
                  <div className={`p-3 rounded-lg ${
                    riskData.overall_risk_level === 'critical' ? 'bg-red-100 dark:bg-red-900/20' :
                    riskData.overall_risk_level === 'high' ? 'bg-orange-100 dark:bg-orange-900/20' :
                    riskData.overall_risk_level === 'medium' ? 'bg-yellow-100 dark:bg-yellow-900/20' :
                    'bg-green-100 dark:bg-green-900/20'
                  }`}>
                    <AlertTriangle className={`w-6 h-6 ${
                      riskData.overall_risk_level === 'critical' ? 'text-red-600 dark:text-red-400' :
                      riskData.overall_risk_level === 'high' ? 'text-orange-600 dark:text-orange-400' :
                      riskData.overall_risk_level === 'medium' ? 'text-yellow-600 dark:text-yellow-400' :
                      'text-green-600 dark:text-green-400'
                    }`} />
                  </div>
                </div>
              </div>

              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  High Risk Components
                </p>
                <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">
                  {riskData.top_risks.filter(r => r.risk_score >= 75).length}
                </p>
              </div>

              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Components Analyzed
                </p>
                <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">
                  {riskData.total_components_analyzed}
                </p>
              </div>
            </div>

            {/* Risk Score Distribution Chart */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-8">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Top 10 Risky Components
              </h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200 dark:stroke-gray-700" />
                  <XAxis 
                    dataKey="name" 
                    angle={-45}
                    textAnchor="end"
                    height={100}
                    className="text-xs text-gray-600 dark:text-gray-400"
                  />
                  <YAxis className="text-gray-600 dark:text-gray-400" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgb(31 41 55)',
                      border: 'none',
                      borderRadius: '0.5rem',
                      color: 'white',
                    }}
                  />
                  <Bar dataKey="score" radius={[8, 8, 0, 0]}>
                    {chartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Detailed Risk List */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow">
              <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Risk Details
                </h2>
              </div>
              <div className="divide-y divide-gray-200 dark:divide-gray-700">
                {riskData.top_risks.map((risk, idx) => (
                  <div key={idx} className="p-6">
                    <div
                      className="flex items-center justify-between cursor-pointer"
                      onClick={() => setExpandedRisk(expandedRisk === idx ? null : idx)}
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className="font-medium text-gray-900 dark:text-white">
                            {risk.component_name}
                          </h3>
                          <span className={`px-2 py-1 text-xs font-medium rounded ${
                            risk.risk_score >= 75 ? 'bg-red-100 dark:bg-red-900/20 text-red-600 dark:text-red-400' :
                            risk.risk_score >= 50 ? 'bg-orange-100 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400' :
                            risk.risk_score >= 25 ? 'bg-yellow-100 dark:bg-yellow-900/20 text-yellow-600 dark:text-yellow-400' :
                            'bg-green-100 dark:bg-green-900/20 text-green-600 dark:text-green-400'
                          }`}>
                            Risk: {risk.risk_score.toFixed(0)}
                          </span>
                        </div>
                        <div className="flex gap-4 text-sm text-gray-600 dark:text-gray-400">
                          <span>Failure Likelihood: {risk.failure_likelihood.toFixed(0)}%</span>
                          <span>Confidence: {risk.confidence.toFixed(0)}%</span>
                        </div>
                      </div>
                      {expandedRisk === idx ? (
                        <ChevronUp className="w-5 h-5 text-gray-400" />
                      ) : (
                        <ChevronDown className="w-5 h-5 text-gray-400" />
                      )}
                    </div>

                    {expandedRisk === idx && (
                      <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 space-y-4">
                        <div>
                          <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                            Explanation
                          </h4>
                          <p className="text-sm text-gray-600 dark:text-gray-400">
                            {risk.explanation}
                          </p>
                        </div>
                        <div>
                          <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                            Contributing Factors
                          </h4>
                          <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                            {risk.contributing_factors.map((factor, i) => (
                              <li key={i}>{factor}</li>
                            ))}
                          </ul>
                        </div>
                        <div>
                          <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                            Data Sources
                          </h4>
                          <div className="flex flex-wrap gap-2">
                            {risk.data_sources.map((source, i) => (
                              <span
                                key={i}
                                className="px-2 py-1 text-xs bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 rounded"
                              >
                                {source}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </>
        ) : (
          <div className="text-center py-12 bg-white dark:bg-gray-800 rounded-lg shadow">
            <AlertTriangle className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              No risk data available
            </h3>
            <p className="text-gray-600 dark:text-gray-400">
              Run an analysis on a repository to see risk predictions
            </p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
