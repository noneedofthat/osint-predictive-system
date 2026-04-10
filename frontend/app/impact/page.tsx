'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepositories } from '@/hooks/use-repositories';
import { useBusinessImpact, useConfigureBusinessImpact } from '@/hooks/use-business-impact';
import { DollarSign, TrendingUp, Settings } from 'lucide-react';
import { useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';

export default function ImpactPage() {
  const { data: repositories } = useRepositories();
  const [selectedRepo, setSelectedRepo] = useState<string>('');
  const [showConfig, setShowConfig] = useState(false);
  const [config, setConfig] = useState({
    revenue_per_hour: 1000,
    dev_cost_per_hour: 100,
    opportunity_cost_per_day: 5000,
  });

  const repoId = selectedRepo || repositories?.[0]?.id;
  const { data: impactData, isLoading } = useBusinessImpact(repoId);
  const configureImpact = useConfigureBusinessImpact(repoId || '');

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await configureImpact.mutateAsync(config);
      setShowConfig(false);
    } catch (error) {
      console.error('Failed to save configuration:', error);
    }
  };

  const projectionData = impactData ? [
    {
      period: '30 Days',
      downtime: impactData.projections.downtime_cost.days_30,
      bugs: impactData.projections.bug_cost.days_30,
      delays: impactData.projections.delay_cost.days_30,
    },
    {
      period: '60 Days',
      downtime: impactData.projections.downtime_cost.days_60,
      bugs: impactData.projections.bug_cost.days_60,
      delays: impactData.projections.delay_cost.days_60,
    },
    {
      period: '90 Days',
      downtime: impactData.projections.downtime_cost.days_90,
      bugs: impactData.projections.bug_cost.days_90,
      delays: impactData.projections.delay_cost.days_90,
    },
  ] : [];

  const costBreakdown = impactData ? [
    { name: 'Downtime', value: impactData.projections.downtime_cost.days_90 },
    { name: 'Bug Fixes', value: impactData.projections.bug_cost.days_90 },
    { name: 'Delays', value: impactData.projections.delay_cost.days_90 },
  ] : [];

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              Business Impact Report
            </h1>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              Financial projections and ROI analysis
            </p>
          </div>
          <button
            onClick={() => setShowConfig(true)}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Settings className="w-4 h-4" />
            Configure
          </button>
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
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading business impact...</p>
          </div>
        ) : impactData ? (
          <>
            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                      Total Risk Cost (90d)
                    </p>
                    <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">
                      ${impactData.total_risk_cost.toLocaleString()}
                    </p>
                  </div>
                  <div className="p-3 bg-red-100 dark:bg-red-900/20 rounded-lg">
                    <DollarSign className="w-6 h-6 text-red-600 dark:text-red-400" />
                  </div>
                </div>
              </div>

              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Downtime Cost (90d)
                </p>
                <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">
                  ${impactData.projections.downtime_cost.days_90.toLocaleString()}
                </p>
              </div>

              <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
                <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                  Bug Fix Cost (90d)
                </p>
                <p className="mt-2 text-2xl font-bold text-gray-900 dark:text-white">
                  ${impactData.projections.bug_cost.days_90.toLocaleString()}
                </p>
              </div>
            </div>

            {/* Cost Projections Chart */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-8">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Cost Projections (30/60/90 Days)
              </h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={projectionData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200 dark:stroke-gray-700" />
                  <XAxis dataKey="period" className="text-gray-600 dark:text-gray-400" />
                  <YAxis className="text-gray-600 dark:text-gray-400" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgb(31 41 55)',
                      border: 'none',
                      borderRadius: '0.5rem',
                      color: 'white',
                    }}
                    formatter={(value) => `$${Number(value).toLocaleString()}`}
                  />
                  <Legend />
                  <Line type="monotone" dataKey="downtime" stroke="#ef4444" strokeWidth={2} name="Downtime" />
                  <Line type="monotone" dataKey="bugs" stroke="#f59e0b" strokeWidth={2} name="Bug Fixes" />
                  <Line type="monotone" dataKey="delays" stroke="#8b5cf6" strokeWidth={2} name="Delays" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Cost Breakdown */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-8">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                90-Day Cost Breakdown
              </h2>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={costBreakdown}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200 dark:stroke-gray-700" />
                  <XAxis dataKey="name" className="text-gray-600 dark:text-gray-400" />
                  <YAxis className="text-gray-600 dark:text-gray-400" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgb(31 41 55)',
                      border: 'none',
                      borderRadius: '0.5rem',
                      color: 'white',
                    }}
                    formatter={(value) => `$${Number(value).toLocaleString()}`}
                  />
                  <Bar dataKey="value" fill="#3b82f6" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Recommendations */}
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Recommendations
              </h2>
              <ul className="space-y-3">
                {impactData.recommendations.map((rec, idx) => (
                  <li key={idx} className="flex items-start gap-3">
                    <TrendingUp className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" />
                    <span className="text-gray-700 dark:text-gray-300">{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          </>
        ) : (
          <div className="text-center py-12 bg-white dark:bg-gray-800 rounded-lg shadow">
            <DollarSign className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              No business impact data available
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-4">
              Configure business parameters and run an analysis
            </p>
            <button
              onClick={() => setShowConfig(true)}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
            >
              <Settings className="w-4 h-4" />
              Configure Now
            </button>
          </div>
        )}

        {/* Configuration Modal */}
        {showConfig && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-md w-full p-6">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
                Business Configuration
              </h2>
              <form onSubmit={handleSaveConfig} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Revenue per Hour ($)
                  </label>
                  <input
                    type="number"
                    value={config.revenue_per_hour}
                    onChange={(e) => setConfig({ ...config, revenue_per_hour: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Developer Cost per Hour ($)
                  </label>
                  <input
                    type="number"
                    value={config.dev_cost_per_hour}
                    onChange={(e) => setConfig({ ...config, dev_cost_per_hour: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Opportunity Cost per Day ($)
                  </label>
                  <input
                    type="number"
                    value={config.opportunity_cost_per_day}
                    onChange={(e) => setConfig({ ...config, opportunity_cost_per_day: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                </div>
                <div className="flex gap-3 pt-4">
                  <button
                    type="button"
                    onClick={() => setShowConfig(false)}
                    className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={configureImpact.isPending}
                    className="flex-1 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    {configureImpact.isPending ? 'Saving...' : 'Save'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
