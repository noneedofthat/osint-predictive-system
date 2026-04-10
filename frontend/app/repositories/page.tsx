'use client';

import { DashboardLayout } from '@/components/dashboard-layout';
import { useRepositories, useConnectRepository, useDeleteRepository } from '@/hooks/use-repositories';
import { useTriggerAnalysis } from '@/hooks/use-analysis';
import { GitBranch, Plus, Trash2, Play } from 'lucide-react';
import { useState } from 'react';

export default function RepositoriesPage() {
  const { data: repositories, isLoading } = useRepositories();
  const connectRepo = useConnectRepository();
  const deleteRepo = useDeleteRepository();
  const triggerAnalysis = useTriggerAnalysis();

  const [showConnectModal, setShowConnectModal] = useState(false);
  const [provider, setProvider] = useState<'github' | 'gitlab'>('github');
  const [repoUrl, setRepoUrl] = useState('');
  const [accessToken, setAccessToken] = useState('');

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await connectRepo.mutateAsync({ provider, repo_url: repoUrl, access_token: accessToken });
      setShowConnectModal(false);
      setRepoUrl('');
      setAccessToken('');
    } catch (error) {
      console.error('Failed to connect repository:', error);
    }
  };

  const handleDelete = async (repoId: string) => {
    if (confirm('Are you sure you want to remove this repository?')) {
      try {
        await deleteRepo.mutateAsync(repoId);
      } catch (error) {
        console.error('Failed to delete repository:', error);
      }
    }
  };

  const handleAnalyze = async (repoId: string) => {
    try {
      await triggerAnalysis.mutateAsync({ repo_id: repoId, full_scan: false });
      alert('Analysis started! Check back in a few minutes.');
    } catch (error) {
      console.error('Failed to trigger analysis:', error);
    }
  };

  return (
    <DashboardLayout>
      <div className="p-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
            Repositories
          </h1>
          <button
            onClick={() => setShowConnectModal(true)}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Connect Repository
          </button>
        </div>

        {isLoading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading repositories...</p>
          </div>
        ) : repositories && repositories.length > 0 ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {repositories.map((repo) => (
              <div
                key={repo.id}
                className="bg-white dark:bg-gray-800 rounded-lg shadow p-6"
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-blue-100 dark:bg-blue-900/20 rounded-lg">
                      <GitBranch className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-gray-900 dark:text-white">
                        {repo.name}
                      </h3>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {repo.provider}
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(repo.id)}
                    className="p-2 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">Health Score</span>
                    <span className="font-medium text-gray-900 dark:text-white">
                      {repo.health_score !== null ? repo.health_score.toFixed(0) : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600 dark:text-gray-400">Last Analyzed</span>
                    <span className="font-medium text-gray-900 dark:text-white">
                      {repo.last_analyzed_at
                        ? new Date(repo.last_analyzed_at).toLocaleDateString()
                        : 'Never'}
                    </span>
                  </div>
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => handleAnalyze(repo.id)}
                    disabled={triggerAnalysis.isPending}
                    className="flex-1 flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
                  >
                    <Play className="w-4 h-4" />
                    Analyze
                  </button>
                  <a
                    href={`/repositories/${repo.id}`}
                    className="flex-1 px-4 py-2 text-sm font-medium text-center text-blue-600 dark:text-blue-400 border border-blue-600 dark:border-blue-400 rounded-lg hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors"
                  >
                    View Details
                  </a>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-12 bg-white dark:bg-gray-800 rounded-lg shadow">
            <GitBranch className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              No repositories yet
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              Connect your first repository to start analyzing
            </p>
            <button
              onClick={() => setShowConnectModal(true)}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
            >
              <Plus className="w-4 h-4" />
              Connect Repository
            </button>
          </div>
        )}

        {/* Connect Repository Modal */}
        {showConnectModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
            <div className="bg-white dark:bg-gray-800 rounded-lg shadow-xl max-w-md w-full p-6">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
                Connect Repository
              </h2>
              <form onSubmit={handleConnect} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Provider
                  </label>
                  <select
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as 'github' | 'gitlab')}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  >
                    <option value="github">GitHub</option>
                    <option value="gitlab">GitLab</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Repository URL
                  </label>
                  <input
                    type="url"
                    value={repoUrl}
                    onChange={(e) => setRepoUrl(e.target.value)}
                    placeholder="https://github.com/user/repo"
                    required
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Access Token
                  </label>
                  <input
                    type="password"
                    value={accessToken}
                    onChange={(e) => setAccessToken(e.target.value)}
                    placeholder="ghp_..."
                    required
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                  />
                </div>
                <div className="flex gap-3 pt-4">
                  <button
                    type="button"
                    onClick={() => setShowConnectModal(false)}
                    className="flex-1 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={connectRepo.isPending}
                    className="flex-1 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    {connectRepo.isPending ? 'Connecting...' : 'Connect'}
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
