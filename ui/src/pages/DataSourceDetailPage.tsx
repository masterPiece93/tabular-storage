import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Alert, Loading } from '../components/ui';
import { fileUploadsAPI, dataSourcesAPI, DataSource, FileUpload } from '../lib/api-client';
import { useAppStore } from '../store/appStore';
import { formatDistanceToNow } from 'date-fns';

export const DataSourceDetailPage: React.FC = () => {
  const { datasourceId } = useParams();
  const navigate = useNavigate();
  const { setError, setSuccess, isLoading, setIsLoading, error, success } = useAppStore();
  
  const [dataSource, setDataSource] = useState<DataSource | null>(null);
  const [fileUploads, setFileUploads] = useState<FileUpload[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [showSchema, setShowSchema] = useState(true);
  const [initialLoading, setInitialLoading] = useState(true);
  const [initialError, setInitialError] = useState<string | null>(null);

  useEffect(() => {
    const performInitialLoad = async () => {
      setInitialLoading(true);
      setInitialError(null);
      try {
        await loadData();
      } catch (err: any) {
        setInitialError('Failed to load data source');
      } finally {
        setInitialLoading(false);
      }
    };
    
    performInitialLoad();
    
    // Poll for updates every 3 seconds, but only if there are processing files
    const interval = setInterval(() => {
      // Check if any files are still processing
      const hasProcessingFiles = fileUploads.some(
        (f) => f.status === 'PENDING' || f.status === 'UPLOADED_TO_GCS' || f.status === 'PROCESSING'
      );
      if (hasProcessingFiles) {
        loadData();
      }
    }, 3000);
    
    return () => clearInterval(interval);
  }, [datasourceId]);

  const loadData = async () => {
    if (!datasourceId) return;
    
    try {
      const [dsRes, uploadsRes] = await Promise.all([
        dataSourcesAPI.get(parseInt(datasourceId)),
        fileUploadsAPI.list(parseInt(datasourceId)),
      ]);
      setDataSource(dsRes.data);
      setFileUploads(uploadsRes.data);
      setInitialError(null);
    } catch (err: any) {
      // Don't show error on polling failures, just log them
      console.error('Failed to load data source:', err);
      throw err;
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      // Validate file type
      const allowedTypes = ['.csv', '.xls', '.xlsx'];
      const fileExt = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
      
      if (!allowedTypes.includes(fileExt)) {
        setError(`Invalid file type. Allowed: ${allowedTypes.join(', ')}`);
        return;
      }
      
      setSelectedFile(file);
      setError(null);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !datasourceId) return;

    setIsLoading(true);
    try {
      const response = await fileUploadsAPI.create(parseInt(datasourceId), selectedFile);
      setFileUploads([response.data, ...fileUploads]);
      setSuccess('File uploaded successfully! Processing may take a few moments.');
      setSelectedFile(null);
      // Reset file input
      const fileInput = document.getElementById('file-input') as HTMLInputElement;
      if (fileInput) fileInput.value = '';
      setTimeout(() => setSuccess(null), 5000);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to upload file');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteFile = async (id: number) => {
    const fu = fileUploads.find((f) => f.id === id);
    const fileName = fu?.file_name ?? 'this file';
    if (
      confirm(
        `⚠️ Delete "${fileName}"?\n\n` +
        `This will permanently delete:\n` +
        `  • The file from GCS (${fu?.gcs_path ?? ''})\n` +
        `  • All rows in BigQuery that belong to this upload\n\n` +
        `This action cannot be undone.`
      )
    ) {
      try {
        await fileUploadsAPI.delete(id);
        setFileUploads(fileUploads.filter((f) => f.id !== id));
        setSuccess('File deleted');
        setTimeout(() => setSuccess(null), 3000);
      } catch (err) {
        setError('Failed to delete file');
      }
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'PENDING':
        return 'bg-yellow-100 text-yellow-800';
      case 'UPLOADED_TO_GCS':
        return 'bg-blue-100 text-blue-800';
      case 'PROCESSING':
        return 'bg-purple-100 text-purple-800';
      case 'COMPLETED':
        return 'bg-green-100 text-green-800';
      case 'FAILED':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  if (initialLoading) {
    return <Loading />;
  }

  if (initialError) {
    return (
      <div className="space-y-6">
        <Button 
          variant="secondary" 
          onClick={() => navigate(-1)}
        >
          ← Back
        </Button>
        <Alert type="error" message={initialError} onClose={() => setInitialError(null)} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header with Files label and DataSource name */}
      <div className="flex items-center gap-4 mb-6">
        <div className="flex flex-col items-start">
          <div className="text-3xl font-bold text-gray-900 mb-3">Files</div>
          <Button 
            variant="secondary" 
            onClick={() => navigate(-1)}
          >
            ← Back to Datasources
          </Button>
        </div>
        
        {/* Vertical Separator */}
        <div className="h-24 w-px bg-gray-300"></div>
        
        {/* DataSource Info */}
        {dataSource && (
          <div>
            <h2 className="text-3xl font-bold text-gray-900">{dataSource.name}</h2>
            {dataSource.description && <p className="text-gray-600 mt-1">{dataSource.description}</p>}
          </div>
        )}
      </div>

      {error && <Alert type="error" message={error} onClose={() => setError(null)} />}
      {success && <Alert type="success" message={success} onClose={() => setSuccess(null)} />}

      {dataSource && (
        <>
          {/* DataSource Info */}
          <Card className="bg-blue-50">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-600 font-medium">BigQuery Table</p>
                <code className="bg-white px-3 py-2 rounded text-sm border border-gray-200 block mt-1">
                  {dataSource.bq_table_name}
                </code>
              </div>
              <div>
                <p className="text-sm text-gray-600 font-medium">GCS Folder Path</p>
                <code className="bg-white px-3 py-2 rounded text-sm border border-gray-200 block mt-1">
                  {dataSource.gcs_folder_path}
                </code>
              </div>
              <div className="col-span-2">
                <p className="text-sm text-gray-600 font-medium">Created</p>
                <p className="text-sm text-gray-700 mt-1">
                  {new Date(dataSource.created_at).toLocaleDateString()} at {new Date(dataSource.created_at).toLocaleTimeString()}
                </p>
              </div>
            </div>
          </Card>

          {/* Schema Section */}
          <div>
            <button
              onClick={() => setShowSchema(!showSchema)}
              className="w-full flex items-center justify-between p-4 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <div className="flex items-center gap-3">
                <span className="text-xl">{showSchema ? '▼' : '▶'}</span>
                <h3 className="text-lg font-semibold text-gray-900">Schema Definition</h3>
              </div>
              <span className="text-sm text-gray-500">
                {dataSource.schema && Object.keys(dataSource.schema).length > 0 ? '✓ Defined' : '○ Empty'}
              </span>
            </button>
            
            {showSchema && (
              <div className="mt-2 bg-white border border-gray-200 rounded-lg p-4">
                {dataSource.schema && Object.keys(dataSource.schema).length > 0 ? (
                  <div className="space-y-3">
                    {dataSource.schema.columns ? (
                      <div>
                        <h4 className="font-medium text-gray-900 mb-3">Columns:</h4>
                        <div className="grid grid-cols-1 gap-2">
                          {dataSource.schema.columns.map((column: any, idx: number) => (
                            <div key={idx} className="bg-gray-50 p-3 rounded border border-gray-200">
                              <div className="flex justify-between items-start">
                                <div>
                                  <p className="font-medium text-gray-900">{column.name}</p>
                                  <p className="text-sm text-gray-600">Type: {column.type}</p>
                                </div>
                                <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                                  {column.mode || 'NULLABLE'}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <div className="bg-gray-50 p-4 rounded border border-gray-200 font-mono text-sm">
                        <pre className="overflow-auto max-h-96">
                          {JSON.stringify(dataSource.schema, null, 2)}
                        </pre>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-6 text-gray-500">
                    <p>No schema defined for this data source</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* File Upload Section */}
          <Card title="📤 Upload New File">
            <form onSubmit={handleUpload} className="space-y-4">
              <div>
                <label htmlFor="file-input" className="block">
                  <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-primary-400 hover:bg-primary-50 transition-colors cursor-pointer">
                    <div className="text-4xl mb-2">📁</div>
                    <input
                      id="file-input"
                      type="file"
                      onChange={handleFileSelect}
                      accept=".csv,.xls,.xlsx"
                      className="hidden"
                    />
                    <p className="font-medium text-gray-700">
                      {selectedFile ? selectedFile.name : 'Click to select or drag and drop'}
                    </p>
                    <p className="text-sm text-gray-500 mt-1">Supported formats: CSV, XLS, XLSX</p>
                    {selectedFile && (
                      <p className="text-sm text-green-600 mt-2">
                        ✓ {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    )}
                  </div>
                </label>
              </div>
              <div className="flex gap-3">
                <Button 
                  type="submit" 
                  isLoading={isLoading} 
                  disabled={!selectedFile}
                  variant="primary"
                >
                  {isLoading ? 'Uploading...' : 'Upload File'}
                </Button>
                {selectedFile && (
                  <Button 
                    type="button"
                    variant="secondary"
                    onClick={() => {
                      setSelectedFile(null);
                      const fileInput = document.getElementById('file-input') as HTMLInputElement;
                      if (fileInput) fileInput.value = '';
                    }}
                  >
                    Clear Selection
                  </Button>
                )}
              </div>
              <p className="text-xs text-gray-500">
                Files will be uploaded to: <code className="bg-gray-100 px-2 py-1 rounded">{dataSource.gcs_folder_path}</code>
              </p>
            </form>
          </Card>

          {/* Upload History Section */}
          <div>
            <h3 className="text-xl font-semibold text-gray-900 mb-4">📋 Upload History ({fileUploads.length})</h3>
            
            {fileUploads.length === 0 ? (
              <Card>
                <div className="text-center py-8">
                  <p className="text-gray-500">No files uploaded yet</p>
                </div>
              </Card>
            ) : (
              <div className="grid gap-4">
                {fileUploads.map((upload) => (
                  <Card key={upload.id} className="hover:shadow-md transition-shadow cursor-pointer">
                    <div className="space-y-3">
                      {/* File Header */}
                      <div className="flex justify-between items-start gap-4">
                        <div className="flex items-start gap-3 flex-1">
                          <div className="text-2xl">📄</div>
                          <div className="flex-1">
                            <h4 className="font-semibold text-gray-900">{upload.file_name}</h4>
                            <p className="text-sm text-gray-600 mt-1">
                              Size: {formatFileSize(upload.file_size)}
                            </p>
                          </div>
                        </div>
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => handleDeleteFile(upload.id)}
                        >
                          Delete
                        </Button>
                      </div>

                      {/* Status and Metadata */}
                      <div className="grid grid-cols-3 gap-4 pt-3 border-t border-gray-200">
                        <div>
                          <p className="text-xs text-gray-500 font-medium">Status</p>
                          <div className={`inline-block px-3 py-1 rounded-full text-sm font-medium mt-1 ${getStatusColor(upload.status)}`}>
                            {upload.status}
                          </div>
                        </div>
                        <div>
                          <p className="text-xs text-gray-500 font-medium">Uploaded</p>
                          <p className="text-sm text-gray-700 mt-1">
                            {formatDistanceToNow(new Date(upload.uploaded_at), { addSuffix: true })}
                          </p>
                        </div>
                        <div>
                          <p className="text-xs text-gray-500 font-medium">Rows</p>
                          <p className="text-sm text-gray-700 mt-1">
                            {upload.rows_uploaded > 0 ? (
                              <>
                                ✓ {upload.rows_uploaded} uploaded
                                {upload.rows_failed > 0 && (
                                  <span className="text-red-600"> • ✕ {upload.rows_failed} failed</span>
                                )}
                              </>
                            ) : (
                              'Pending'
                            )}
                          </p>
                        </div>
                      </div>

                      {/* GCS Path */}
                      {upload.gcs_path && (
                        <div className="bg-gray-50 p-3 rounded border border-gray-200">
                          <p className="text-xs text-gray-500 font-medium mb-1">GCS Path</p>
                          <code className="text-xs text-gray-700 break-all">{upload.gcs_path}</code>
                        </div>
                      )}

                      {/* Error Message */}
                      {upload.error_message && (
                        <div className="bg-red-50 p-3 rounded border border-red-200">
                          <p className="text-sm text-red-700">
                            <span className="font-medium">Error:</span> {upload.error_message}
                          </p>
                        </div>
                      )}

                      {/* Processing Status */}
                      {upload.status === 'PROCESSING' && (
                        <div className="bg-purple-50 p-3 rounded border border-purple-200">
                          <div className="flex items-center gap-2">
                            <div className="animate-spin">⟳</div>
                            <p className="text-sm text-purple-700">Processing file and loading into BigQuery...</p>
                          </div>
                        </div>
                      )}

                      {upload.status === 'COMPLETED' && (
                        <div className="bg-green-50 p-3 rounded border border-green-200">
                          <p className="text-sm text-green-700">✓ Successfully loaded into BigQuery</p>
                        </div>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
