import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Card, Input, Alert, Loading } from '../components/ui';
import { projectsAPI } from '../lib/api-client';
import { useAppStore } from '../store/appStore';

export const ProjectsPage: React.FC = () => {
  const navigate = useNavigate();
  const { projects, setProjects, isLoading, setIsLoading, error, setError, success, setSuccess } = useAppStore();
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({ name: '', gcp_project_id: '', description: '' });

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    setIsLoading(true);
    try {
      const response = await projectsAPI.list();
      setProjects(response.data);
    } catch (err) {
      setError('Failed to load projects');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    try {
      const response = await projectsAPI.create(formData);
      setProjects([...projects, response.data]);
      setSuccess('Project created successfully');
      setFormData({ name: '', gcp_project_id: '', description: '' });
      setShowForm(false);
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError('Failed to create project');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteProject = async (id: number) => {
    const project = projects.find((p) => p.id === id);
    const projectName = project?.name ?? 'this project';
    if (
      confirm(
        `⚠️ Delete "${projectName}"?\n\n` +
        `This will permanently delete this project from the application.\n` +
        `Note: GCP resources (datasets, buckets) must be managed separately via GCP Console.\n\n` +
        `This action cannot be undone.`
      )
    ) {
      try {
        await projectsAPI.delete(id);
        setProjects(projects.filter((p) => p.id !== id));
        setSuccess('Project deleted');
        setTimeout(() => setSuccess(null), 3000);
      } catch (err) {
        setError('Failed to delete project');
      }
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">GCP Projects</h2>
        </div>
        <Button onClick={() => setShowForm(!showForm)} variant="primary">
          {showForm ? '✕ Cancel' : '+ New Project'}
        </Button>
      </div>

      {error && <Alert type="error" message={error} onClose={() => setError(null)} />}
      {success && <Alert type="success" message={success} onClose={() => setSuccess(null)} />}

      {showForm && (
        <Card title="Create New Project">
          <form onSubmit={handleCreateProject} className="space-y-4">
            <Input
              label="Project Name"
              placeholder="My Project"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
            <Input
              label="GCP Project ID"
              placeholder="my-gcp-project-123"
              value={formData.gcp_project_id}
              onChange={(e) => setFormData({ ...formData, gcp_project_id: e.target.value })}
              required
            />
            <Input
              label="Description"
              placeholder="Project description"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
            <div className="flex gap-3">
              <Button type="submit" isLoading={isLoading}>
                Create Project
              </Button>
              <Button type="button" variant="secondary" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {isLoading ? (
        <Loading />
      ) : (
        <div className="grid gap-4">
          {projects.length === 0 ? (
            <Card>
              <p className="text-center text-gray-500 py-8">No projects yet. Create one to get started.</p>
            </Card>
          ) : (
            projects.map((project) => (
              <Card key={project.id}>
                <div className="flex justify-between items-start">
                  <div
                    className="flex-1 cursor-pointer hover:opacity-70"
                    onClick={() => navigate(`/project/${project.id}/accounts`)}
                  >
                    <h3 className="text-lg font-semibold text-gray-900">{project.name}</h3>
                    <p className="text-sm text-gray-600">GCP Project ID: {project.gcp_project_id}</p>
                    {project.description && <p className="text-sm text-gray-500 mt-1">{project.description}</p>}
                    <p className="text-xs text-gray-500 mt-2">Created: {new Date(project.created_at).toLocaleString()}</p>
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => navigate(`/project/${project.id}/accounts`)}>
                      Manage Accounts
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => handleDeleteProject(project.id)}>
                      Delete
                    </Button>
                  </div>
                </div>
              </Card>
            ))
          )}
        </div>
      )}
    </div>
  );
};
