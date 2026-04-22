import { create } from 'zustand';
import { GCPProject, Account, DataSource, FileUpload, CloudTaskJob } from './api-client';

interface AppStore {
  // Projects
  projects: GCPProject[];
  selectedProject: GCPProject | null;
  setProjects: (projects: GCPProject[]) => void;
  setSelectedProject: (project: GCPProject | null) => void;

  // Accounts
  accounts: Account[];
  selectedAccount: Account | null;
  setAccounts: (accounts: Account[]) => void;
  setSelectedAccount: (account: Account | null) => void;

  // DataSources
  dataSources: DataSource[];
  selectedDataSource: DataSource | null;
  setDataSources: (dataSources: DataSource[]) => void;
  setSelectedDataSource: (dataSource: DataSource | null) => void;

  // File Uploads
  fileUploads: FileUpload[];
  setFileUploads: (fileUploads: FileUpload[]) => void;

  // Cloud Tasks
  cloudTasks: CloudTaskJob[];
  setCloudTasks: (cloudTasks: CloudTaskJob[]) => void;

  // UI State
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
  error: string | null;
  setError: (error: string | null) => void;
  success: string | null;
  setSuccess: (success: string | null) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  // Projects
  projects: [],
  selectedProject: null,
  setProjects: (projects) => set({ projects }),
  setSelectedProject: (selectedProject) => set({ selectedProject }),

  // Accounts
  accounts: [],
  selectedAccount: null,
  setAccounts: (accounts) => set({ accounts }),
  setSelectedAccount: (selectedAccount) => set({ selectedAccount }),

  // DataSources
  dataSources: [],
  selectedDataSource: null,
  setDataSources: (dataSources) => set({ dataSources }),
  setSelectedDataSource: (selectedDataSource) => set({ selectedDataSource }),

  // File Uploads
  fileUploads: [],
  setFileUploads: (fileUploads) => set({ fileUploads }),

  // Cloud Tasks
  cloudTasks: [],
  setCloudTasks: (cloudTasks) => set({ cloudTasks }),

  // UI State
  isLoading: false,
  setIsLoading: (isLoading) => set({ isLoading }),
  error: null,
  setError: (error) => set({ error }),
  success: null,
  setSuccess: (success) => set({ success }),
}));
