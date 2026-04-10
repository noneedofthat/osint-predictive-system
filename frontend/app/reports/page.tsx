'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepositories } from '@/hooks/use-repositories';
import { useReports, useGenerateReport } from '@/hooks/use-reports';
import { FileText, Download, Plus } from 'lucide-react';
import { useState } from 'react';

export default function ReportsPage() {
  const { data: repositories } = useRepositories();
  const [selectedRepo, setSelectedRepo] = useState<string>('');
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [reportType, setReportType] = useState<'ceo' | 'technical'>('ceo');

  const repoId = selectedRepo || repositories?.[0]?.id;
  const { data: reports, isLoading } = useReports(repoId);
  const generateReport = useGenerateReport(repoId || '');

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await generateReport.mutateAsync({ report_type: reportType });
      setShowGenerateModal(false);
    } catch (error) {
      console.error('Failed to generate report:', error);
    }
  };

  const handleDownload = (reportId: string, reportName: string) => {
    // In a real implementation, this would download the file
    window.open(`/api/v1/reports/${reportId}/download`, '_blank');
  };

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              Reports
            </h1>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              Generate and download CEO and technical reports
            </p>
          </div>
          <button
            onClick={() => setShowGenerateModal(true)}
            disabled={!repoId}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Generate Report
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
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading reports...</p>
          </div>
        ) : reports && reports.length > 0 ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {reports.map((report) => (
              <div
                key={report.id}
                className="bg-white dark:bg-gray-800 rounded-lg shadow p-6"
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
                      <FileText className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white capitalize">
                        {report.report_type} Report
                      </h3>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {new Date(report.generated_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                  <span className={`px-2 py-1 text-xs font-medium rounded ${
                    report.report_type === 'ceo'
                      ? 'bg-purple-100 dark:bg-purple-900/20 text-purple-600 dark:text-purple-400'
                      : 'bg-green-100 dark:bg-green-900/20 text-green-600 dark:text-green-400'
                  }`}>
                    {report.report_type.toUpperCase()}
                  </span>
                </div>

                <p className="text-sm text-gray-600 dark:text-gray-400 mb-4 line-clamp-2">
                  {report.summary}
                </p>

                <div className="flex gap-2">
                  {report.pdf_path && (
                    <button
                      onClick={() => handleDownload(report.id, 'PDF')}
                      className="flex-1 flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
                    >
                      <Download className="w-4 h-4" />
                      Download PDF
                    </button>
                  )}
                  {report.json_path && (
                    <button
                      onClick={() => handleDownload(report.id, 'JSON')}
                      className="flex-1 px-4 py-2 text-sm font-medium text-center text-blue-600 dark:text-blue-400 border border-blue-600 dark:border-blue-400 rounded-lg hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors"
                    >
                      Download JSON
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-12 bg-white dark:bg-gray-800 rounded-lg shadow">
            <FileText className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              No reports yet
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              Generate your first report to get started
            </p>
            <button
              onClick={() => setShowGenerateModal(true)}
              disabled={!repoId}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
            >
              <Plus className="w-4 h-4" />
              Generate Report
            </button>
          </div>
        )}

        {/* Generate Report Modal */}
        {showGenerateModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-md w-full p-6">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
                Generate Report
              </h2>
              <form onSubmit={handleGenerate} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Report Type
                  </label>
                  <select
                    value={reportType}
                    onChange={(e) => setReportType(e.target.value as 'ceo' | 'technical')}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  >
                    <option value="ceo">CEO Report (Executive Summary)</option>
                    <option value="technical">Technical Report (Detailed Analysis)</option>
                  </select>
                </div>
                <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
                  <p className="text-sm text-blue-800 dark:text-blue-200">
                    {reportType === 'ceo'
                      ? 'Executive summary with high-level insights, business impact, and strategic recommendations.'
                      : 'Detailed technical analysis with component breakdowns, risk factors, and actionable improvements.'}
                  </p>
                </div>
                <div className="flex gap-3 pt-4">
                  <button
                    type="button"
                    onClick={() => setShowGenerateModal(false)}
                    className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={generateReport.isPending}
                    className="flex-1 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    {generateReport.isPending ? 'Generating...' : 'Generate'}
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
