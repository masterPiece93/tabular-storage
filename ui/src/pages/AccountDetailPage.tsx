import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Input, Alert, Loading } from '../components/ui';
import { SchemaBuilder } from '../components/SchemaBuilder';
import { accountsAPI, dataSourcesAPI, Account, DataSource } from '../lib/api-client';
import { useAppStore } from '../store/appStore';

export const AccountDetailPage: React.FC = () => {
  const { projectId, accountId } = useParams();
  const navigate = useNavigate();
  const { setError, setSuccess, isLoading, setIsLoading, error, success } = useAppStore();
  const [account, setAccount] = useState<Account | null>(null);
  const [dataSources, setDataSources] = useState<DataSource[]>([]);
  const [showDataSourceForm, setShowDataSourceForm] = useState(false);
  const [getSchema, setGetSchema] = useState<(() => string) | null>(null);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
  });

  useEffect(() => {
    loadAccountData();
  }, [accountId]);

  const loadAccountData = async () => {
    if (!accountId) return;
    setIsLoading(true);
    try {
      const [accountRes, dataSourcesRes] = await Promise.all([
        accountsAPI.get(parseInt(accountId)),
        dataSourcesAPI.list(parseInt(accountId)),
      ]);
      setAccount(accountRes.data);
      setDataSources(dataSourcesRes.data);
    } catch (err) {
      setError('Failed to load account data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateDataSource = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accountId || !getSchema) return;
    
    setIsLoading(true);
    try {
      const schemaJson = getSchema();
      const response = await dataSourcesAPI.create({
        account: parseInt(accountId),
        ...formData,
        schema: JSON.parse(schemaJson),
      });
      setDataSources([...dataSources, response.data]);
      setSuccess('Data Source created successfully');
      setFormData({
        name: '',
        description: '',
      });
      setGetSchema(null);
      setShowDataSourceForm(false);
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Failed to create data source');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteDataSource = async (id: number) => {
    const ds = dataSources.find((d) => d.id === id);
    const dsName = ds?.name ?? 'this data source';
    if (
      confirm(
        `⚠️ Delete "${dsName}"?\n\n` +
        `This will permanently delete:\n` +
        `  • All uploaded files for this datasource\n` +
        `  • The BigQuery table (${ds?.bq_table_name ?? ''})\n` +
        `  • All rows in that table\n` +
        `  • The GCS folder (${ds?.gcs_folder_path ?? ''})\n\n` +
        `This action cannot be undone.`
      )
    ) {
      try {
        await dataSourcesAPI.delete(id);
        setDataSources(dataSources.filter((ds) => ds.id !== id));
        setSuccess('Data source deleted');
        setTimeout(() => setSuccess(null), 3000);
      } catch (err) {
        setError('Failed to delete data source');
      }
    }
  };

  if (isLoading && !account) {
    return <Loading />;
  }

  return (
    <div className="space-y-6">
      {/* Header with Datasources label and Account name */}
      <div className="flex items-center gap-4 mb-6">
        <div className="flex flex-col items-start">
          <div className="text-3xl font-bold text-gray-900 mb-3">Datasources</div>
          <Button 
            variant="secondary" 
            onClick={() => navigate(`/project/${projectId}/accounts`)}
          >
            ← Back to Accounts
          </Button>
        </div>
        
        {/* Vertical Separator */}
        <div className="h-24 w-px bg-gray-300"></div>
        
        {/* Account Info */}
        {account && (
          <div>
            <h2 className="text-3xl font-bold text-gray-900">{account.name}</h2>
            {account.description && <p className="text-gray-600 mt-1">{account.description}</p>}
            <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
              <div>
                <p className="text-gray-500">BigQuery Dataset</p>
                <code className="bg-gray-100 px-2 py-1 rounded text-xs">{account.bq_dataset_name}</code>
              </div>
              <div>
                <p className="text-gray-500">GCS Bucket</p>
                <code className="bg-gray-100 px-2 py-1 rounded text-xs">{account.gcs_bucket_name}</code>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Status and Actions */}
      <div className="flex justify-between items-center">
        <div>
          <h3 className="text-xl font-semibold text-gray-900">
            Data Sources ({dataSources.length})
          </h3>
        </div>
        <Button onClick={() => setShowDataSourceForm(!showDataSourceForm)} variant="primary">
          {showDataSourceForm ? '✕ Cancel' : '+ New Data Source'}
        </Button>
      </div>

      {error && <Alert type="error" message={error} onClose={() => setError(null)} />}
      {success && <Alert type="success" message={success} onClose={() => setSuccess(null)} />}

      {/* Create Form */}
      {showDataSourceForm && (
        <Card title="Create New Data Source">
          <form onSubmit={handleCreateDataSource} className="space-y-4">
            <Input
              label="Data Source Name"
              placeholder="Sales Transactions"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
            <Input
              label="Description"
              placeholder="Description of this data source"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-3">Schema Definition</label>
              <SchemaBuilder
                onReady={(fn: () => string) => setGetSchema(() => fn)}
              />
            </div>
            <div className="flex gap-3">
              <Button type="submit" isLoading={isLoading}>
                Create Data Source
              </Button>
              <Button type="button" variant="secondary" onClick={() => setShowDataSourceForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* Data Sources List */}
      {dataSources.length === 0 ? (
        <Card>
          <div className="text-center py-8">
            <p className="text-gray-500 mb-4">No data sources yet. Create one to get started.</p>
            <Button onClick={() => setShowDataSourceForm(true)} variant="primary">
              + Create First Data Source
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {dataSources.map((ds) => (
            <Card key={ds.id} className="hover:shadow-lg transition-shadow">
              <div className="flex justify-between items-start gap-4">
                <div 
                  className="flex-1 cursor-pointer hover:opacity-70"
                  onClick={() => navigate(`/account/${accountId}/datasource/${ds.id}`)}
                >
                  <h4 className="text-lg font-semibold text-gray-900">{ds.name}</h4>
                  {ds.description && (
                    <p className="text-gray-600 mt-1">{ds.description}</p>
                  )}
                  <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
                    <div>
                      <p className="text-gray-500">BigQuery Table</p>
                      <code className="bg-gray-100 px-2 py-1 rounded text-xs">{ds.bq_table_name}</code>
                    </div>
                    <div>
                      <p className="text-gray-500">GCS Folder</p>
                      <code className="bg-gray-100 px-2 py-1 rounded text-xs">{ds.gcs_folder_path}</code>
                    </div>
                  </div>
                  <div className="mt-3 text-xs text-gray-400">
                    Created: {new Date(ds.created_at).toLocaleDateString()}
                  </div>
                </div>
                <div className="flex gap-2 flex-shrink-0">
                  <Button
                    variant="primary"
                    onClick={() => navigate(`/account/${accountId}/datasource/${ds.id}`)}
                  >
                    View Details
                  </Button>
                  <Button
                    variant="danger"
                    onClick={() => handleDeleteDataSource(ds.id)}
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
