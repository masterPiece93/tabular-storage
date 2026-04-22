import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Button, Card, Alert, Loading, StatusBadge } from '../components/ui';
import { fileUploadsAPI, dataSourcesAPI, FileUpload, DataSource } from '../lib/api-client';
import { useAppStore } from '../store/appStore';
import { formatDistanceToNow } from 'date-fns';

export const FileUploadPage: React.FC = () => {
  const { dataSourceId } = useParams();
  const { setError, setSuccess, isLoading, setIsLoading, error, success } = useAppStore();
  const [dataSource, setDataSource] = useState<DataSource | null>(null);
  const [fileUploads, setFileUploads] = useState<FileUpload[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 3000);
    return () => clearInterval(interval);
  }, [dataSourceId]);

  const loadData = async () => {
    if (!dataSourceId) return;
    try {
      const [dsRes, uploadsRes] = await Promise.all([
        dataSourcesAPI.get(parseInt(dataSourceId)),
        fileUploadsAPI.list(parseInt(dataSourceId)),
      ]);
      setDataSource(dsRes.data);
      setFileUploads(uploadsRes.data);
    } catch (err) {
      setError('Failed to load data');
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !dataSourceId) return;

    setIsLoading(true);
    setUploadProgress(0);
    try {
      const response = await fileUploadsAPI.create(parseInt(dataSourceId), selectedFile);
      setFileUploads([response.data, ...fileUploads]);
      setSuccess('File uploaded successfully');
      setSelectedFile(null);
      setUploadProgress(0);
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Failed to upload file');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteFile = async (id: number) => {
    if (confirm('Delete this file?')) {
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

  if (isLoading && !dataSource) return <Loading />;

  return (
    <div className="space-y-6">
      {dataSource && (
        <>
          <div>
            <h2 className="text-3xl font-bold text-gray-900">{dataSource.name}</h2>
            <p className="text-sm text-gray-600">Table: {dataSource.bq_table_name}</p>
          </div>

          {error && <Alert type="error" message={error} onClose={() => setError(null)} />}
          {success && <Alert type="success" message={success} onClose={() => setSuccess(null)} />}

          {/* CSV File Requirements Disclaimer */}
          <Card className="bg-blue-50 border-l-4 border-blue-400">
            <div className="flex gap-3">
              <span className="text-2xl">📋</span>
              <div>
                <h3 className="font-semibold text-blue-900 mb-2">CSV File Requirements</h3>
                <ul className="text-sm text-blue-800 space-y-1">
                  <li><strong>✓ Header Row (Required):</strong> First row must contain column names matching the schema below</li>
                  <li><strong>✓ Column Names:</strong> {dataSource?.schema?.columns?.map((col: any) => col.name).join(', ') || 'Check schema'}</li>
                  <li><strong>✓ Required Columns:</strong> {dataSource?.schema?.columns?.filter((col: any) => col.mode === 'REQUIRED').map((col: any) => col.name).join(', ') || 'Check schema'}</li>
                  <li><strong>✓ Data Rows:</strong> File must contain at least one data row after the header</li>
                  <li><strong>✓ Example Format:</strong> <code className="bg-white px-2 py-1 rounded text-gray-700">transaction_id,date,amount,product</code></li>
                </ul>
              </div>
            </div>
          </Card>

          <Card title="Upload New File">
            <form onSubmit={handleUpload} className="space-y-4">
              <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
                <input
                  type="file"
                  id="file-input"
                  onChange={handleFileSelect}
                  accept=".csv,.xls,.xlsx"
                  className="hidden"
                />
                <label htmlFor="file-input" className="cursor-pointer block">
                  <div className="text-4xl mb-2">📁</div>
                  <p className="font-medium text-gray-700">
                    {selectedFile ? selectedFile.name : 'Click to select file'}
                  </p>
                  <p className="text-sm text-gray-500">CSV, XLS, or XLSX</p>
                </label>
              </div>
              {uploadProgress > 0 && (
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-primary-600 h-2 rounded-full transition-all" style={{ width: `${uploadProgress}%` }} />
                </div>
              )}
              <div className="flex gap-3">
                <Button type="submit" isLoading={isLoading} disabled={!selectedFile}>
                  Upload File
                </Button>
              </div>
            </form>
          </Card>

          <div>
            <h3 className="text-xl font-semibold text-gray-900 mb-4">Upload History</h3>
            <div className="grid gap-3">
              {fileUploads.length === 0 ? (
                <Card>
                  <p className="text-center text-gray-500 py-8">No files uploaded yet</p>
                </Card>
              ) : (
                fileUploads.map((upload) => (
                  <Card key={upload.id}>
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <div className="flex items-center gap-3">
                          <span>📄</span>
                          <div>
                            <h4 className="font-semibold text-gray-900">{upload.file_name}</h4>
                            <p className="text-sm text-gray-600">
                              {formatFileSize(upload.file_size)} • {upload.file_name.split('.').pop()?.toUpperCase()}
                            </p>
                          </div>
                        </div>
                        <div className="mt-3 flex items-center gap-3">
                          <StatusBadge status={upload.status} />
                          <span className="text-xs text-gray-500">
                            {formatDistanceToNow(new Date(upload.uploaded_at), { addSuffix: true })}
                          </span>
                        </div>
                        {upload.gcs_path && (
                          <p className="text-xs text-gray-500 mt-2">GCS Path: {upload.gcs_path}</p>
                        )}
                        {upload.error_message && (
                          <p className="text-xs text-red-600 mt-2">Error: {upload.error_message}</p>
                        )}
                      </div>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={() => handleDeleteFile(upload.id)}
                      >
                        Delete
                      </Button>
                    </div>
                  </Card>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
