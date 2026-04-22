import React from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import { ProjectsPage } from './pages/ProjectsPage';
import { ProjectAccountsPage } from './pages/ProjectAccountsPage';
import { AccountDetailPage } from './pages/AccountDetailPage';
import { DataSourceDetailPage } from './pages/DataSourceDetailPage';
import { FileUploadPage } from './pages/FileUploadPage';

function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation();

  const navItems = [
    { label: 'Projects', path: '/' },
    { label: 'API Docs', path: '/docs' },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-8">
              <Link to="/" className="font-bold text-xl text-primary-600">
                🗄️ GCP Data Storage
              </Link>
              <div className="flex gap-4">
                {navItems.map((item) => (
                  <Link
                    key={item.path}
                    to={item.path}
                    className={`px-3 py-2 rounded-md text-sm font-medium ${
                      location.pathname === item.path
                        ? 'bg-primary-100 text-primary-700'
                        : 'text-gray-700 hover:bg-gray-100'
                    }`}
                  >
                    {item.label}
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>

      <footer className="bg-gray-100 border-t border-gray-200 mt-12 py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-center text-gray-600 text-sm">
            GCP Data Storage Application • <a href="/docs" className="text-primary-600 hover:underline">API Documentation</a>
          </p>
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<ProjectsPage />} />
          <Route path="/project/:projectId/accounts" element={<ProjectAccountsPage />} />
          <Route path="/project/:projectId/account/:accountId" element={<AccountDetailPage />} />
          <Route path="/account/:accountId/datasource/:datasourceId" element={<DataSourceDetailPage />} />
          <Route path="/accounts/:accountId/datasources/:dataSourceId" element={<FileUploadPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
