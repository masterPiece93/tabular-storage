import api from './api';

export interface GCPProject {
  id: number;
  name: string;
  gcp_project_id: string;
  description?: string;
  is_active: boolean;
  created_at: string;
}

export interface Account {
  id: number;
  project: number;
  project_name?: string;
  name: string;
  description?: string;
  bq_dataset_name: string;
  gcs_bucket_name: string;
  is_active: boolean;
  created_at: string;
}

export interface DataSource {
  id: number;
  account: number;
  account_name?: string;
  project_name?: string;
  name: string;
  description?: string;
  bq_table_name: string;
  gcs_folder_path: string;
  schema: Record<string, any>;
  schema_version: number;
  is_active: boolean;
  created_at: string;
}

export interface FileUpload {
  id: number;
  upload_id: string;
  datasource: number;
  datasource_name?: string;
  file_name: string;
  file_size: number;
  status: 'PENDING' | 'UPLOADED_TO_GCS' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  gcs_path: string | null;
  rows_uploaded: number;
  rows_failed: number;
  error_message: string | null;
  uploaded_at: string;
}

export interface CloudTaskJob {
  id: number;
  file_upload: number;
  cloud_task_name: string;
  status: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

// Projects API
export const projectsAPI = {
  list: () => api.get<GCPProject[]>('/projects/'),
  get: (id: number) => api.get<GCPProject>(`/projects/${id}/`),
  create: (data: Partial<GCPProject>) => api.post<GCPProject>('/projects/', data),
  update: (id: number, data: Partial<GCPProject>) => api.put<GCPProject>(`/projects/${id}/`, data),
  delete: (id: number) => api.delete(`/projects/${id}/`),
};

// Accounts API
export const accountsAPI = {
  list: (projectId?: number) => api.get<Account[]>('/accounts/', { params: projectId ? { project: projectId } : {} }),
  get: (id: number) => api.get<Account>(`/accounts/${id}/`),
  create: (data: Partial<Account>) => api.post<Account>('/accounts/', data),
  update: (id: number, data: Partial<Account>) => api.put<Account>(`/accounts/${id}/`, data),
  delete: (id: number) => api.delete(`/accounts/${id}/`),
};

// DataSources API
export const dataSourcesAPI = {
  list: (accountId?: number) => api.get<DataSource[]>('/datasources/', { params: accountId ? { account: accountId } : {} }),
  get: (id: number) => api.get<DataSource>(`/datasources/${id}/`),
  create: (data: Partial<DataSource>) => api.post<DataSource>('/datasources/', data),
  update: (id: number, data: Partial<DataSource>) => api.put<DataSource>(`/datasources/${id}/`, data),
  updateSchema: (id: number, schema: Record<string, any>) => 
    api.post(`/datasources/${id}/update_schema/`, { schema }),
  delete: (id: number) => api.delete(`/datasources/${id}/`),
};

// File Uploads API
export const fileUploadsAPI = {
  list: (dataSourceId?: number) => api.get<FileUpload[]>('/file-uploads/', { params: dataSourceId ? { datasource: dataSourceId } : {} }),
  get: (id: number) => api.get<FileUpload>(`/file-uploads/${id}/`),
  create: (dataSourceId: number, file: File) => {
    const formData = new FormData();
    formData.append('datasource', dataSourceId.toString());
    formData.append('file', file);
    return api.post<FileUpload>('/file-uploads/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  delete: (id: number) => api.delete(`/file-uploads/${id}/`),
};

// Cloud Tasks API
export const cloudTasksAPI = {
  list: (fileUploadId?: number) => api.get<CloudTaskJob[]>('/cloud-tasks/', { params: fileUploadId ? { file_upload: fileUploadId } : {} }),
  get: (id: number) => api.get<CloudTaskJob>(`/cloud-tasks/${id}/`),
};

// BigQuery Datatypes API
export const bigQueryAPI = {
  getDatatypes: () => api.get<{
    datatypes: Array<{ name: string; description: string; examples: string[] }>,
    modes: Array<{ name: string; description: string; default: boolean }>
  }>('/bigquery/datatypes/'),
};
