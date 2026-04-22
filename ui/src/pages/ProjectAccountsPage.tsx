import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Input, Alert, Loading } from '../components/ui';
import { projectsAPI, accountsAPI, GCPProject, Account } from '../lib/api-client';
import { useAppStore } from '../store/appStore';

export const ProjectAccountsPage: React.FC = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { isLoading, setIsLoading, error, setError, success, setSuccess } = useAppStore();
  
  const [project, setProject] = useState<GCPProject | null>(null);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
  });

  useEffect(() => {
    loadProjectAndAccounts();
  }, [projectId]);

  const loadProjectAndAccounts = async () => {
    if (!projectId) return;
    setIsLoading(true);
    try {
      const [projectRes, accountsRes] = await Promise.all([
        projectsAPI.get(parseInt(projectId)),
        accountsAPI.list(parseInt(projectId)),
      ]);
      setProject(projectRes.data);
      setAccounts(accountsRes.data);
    } catch (err) {
      setError('Failed to load project or accounts');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    
    setIsLoading(true);
    try {
      const response = await accountsAPI.create({
        project: parseInt(projectId),
        ...formData,
      });
      setAccounts([...accounts, response.data]);
      setSuccess('Account created successfully');
      setFormData({
        name: '',
        description: '',
      });
      setShowForm(false);
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Failed to create account');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteAccount = async (id: number) => {
    const account = accounts.find((a) => a.id === id);
    const accountName = account?.name ?? 'this account';
    if (
      confirm(
        `⚠️ Delete "${accountName}"?\n\n` +
        `This will permanently delete:\n` +
        `  • All datasources inside this account\n` +
        `  • All uploaded files\n` +
        `  • The BigQuery dataset and all its tables\n` +
        `  • The GCS bucket and all its files\n\n` +
        `This action cannot be undone.`
      )
    ) {
      try {
        await accountsAPI.delete(id);
        setAccounts(accounts.filter((a) => a.id !== id));
        setSuccess('Account deleted');
        setTimeout(() => setSuccess(null), 3000);
      } catch (err) {
        setError('Failed to delete account');
      }
    }
  };

  const handleViewAccount = (accountId: number) => {
    navigate(`/project/${projectId}/account/${accountId}`);
  };

  if (isLoading && !project) {
    return <Loading />;
  }

  return (
    <div className="space-y-6">
      {/* Header with Accounts label and Project name */}
      <div className="flex items-center gap-4 mb-6">
        <div className="flex flex-col items-start">
          <div className="text-3xl font-bold text-gray-900 mb-3">Accounts</div>
          <Button 
            variant="secondary" 
            onClick={() => navigate('/')}
          >
            ← Back to Projects
          </Button>
        </div>
        
        {/* Vertical Separator */}
        <div className="h-24 w-px bg-gray-300"></div>
        
        {/* Project Info */}
        <div>
          <h2 className="text-2xl font-bold text-gray-900">{project?.name || 'Project'}</h2>
          <p className="text-gray-600 mt-1">{project?.description}</p>
          <p className="text-sm text-gray-500 mt-1">GCP Project ID: <code className="bg-gray-100 px-2 py-1 rounded">{project?.gcp_project_id}</code></p>
        </div>
      </div>

      {/* Status and Actions */}
      <div className="flex justify-between items-center">
        <div>
          <h3 className="text-xl font-semibold text-gray-900">
            Accounts ({accounts.length})
          </h3>
        </div>
        <Button onClick={() => setShowForm(!showForm)} variant="primary">
          {showForm ? '✕ Cancel' : '+ New Account'}
        </Button>
      </div>

      {error && <Alert type="error" message={error} onClose={() => setError(null)} />}
      {success && <Alert type="success" message={success} onClose={() => setSuccess(null)} />}

      {/* Create Form */}
      {showForm && (
        <Card title="Create New Account">
          <form onSubmit={handleCreateAccount} className="space-y-4">
            <Input
              label="Account Name"
              placeholder="Finance Account"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
            <Input
              label="Description"
              placeholder="Account description"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
            <div className="flex gap-3">
              <Button type="submit" isLoading={isLoading}>
                Create Account
              </Button>
              <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* Accounts List */}
      {accounts.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <p className="text-gray-500 mb-4">No accounts yet. Create one to get started.</p>
            <Button onClick={() => setShowForm(true)} variant="primary">
              + Create First Account
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {accounts.map((account) => (
            <Card key={account.id} className="hover:shadow-lg transition-shadow">
              <div className="flex justify-between items-start gap-4">
                <div 
                  className="flex-1 cursor-pointer hover:opacity-70"
                  onClick={() => handleViewAccount(account.id)}
                >
                  <h4 className="text-lg font-semibold text-gray-900">{account.name}</h4>
                  {account.description && (
                    <p className="text-gray-600 mt-1">{account.description}</p>
                  )}
                  <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
                    <div>
                      <p className="text-gray-500">BigQuery Dataset</p>
                      <code className="bg-gray-100 px-2 py-1 rounded text-xs">{account.bq_dataset_name}</code>
                    </div>
                    <div>
                      <p className="text-gray-500">GCS Bucket</p>
                      <code className="bg-gray-100 px-2 py-1 rounded text-xs">{account.gcs_bucket_name}</code>
                    </div>
                  </div>
                  <div className="mt-3 text-xs text-gray-400">
                    Created: {new Date(account.created_at).toLocaleDateString()}
                  </div>
                </div>
                <div className="flex gap-2 flex-shrink-0">
                  <Button
                    variant="primary"
                    onClick={() => handleViewAccount(account.id)}
                  >
                    View Details
                  </Button>
                  <Button
                    variant="danger"
                    onClick={() => handleDeleteAccount(account.id)}
                  >
                    Delete
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
