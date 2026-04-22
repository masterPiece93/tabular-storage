import React, { useEffect, useState } from 'react';
import { Card, Alert } from './ui';
import { bigQueryAPI } from '../lib/api-client';

interface Column {
  id: string;
  name: string;
  type: string;
  mode: string;
  description: string;
}

interface SchemaBuilderProps {
  onReady?: (getSchema: () => string) => void;
  initialSchema?: { columns: Column[] };
}

export const SchemaBuilder: React.FC<SchemaBuilderProps> = ({
  onReady,
  initialSchema,
}) => {
  const [columns, setColumns] = useState<Column[]>(
    initialSchema?.columns || [{ id: '1', name: '', type: 'STRING', mode: 'NULLABLE', description: '' }]
  );
  const [datatypes, setDatatypes] = useState<Array<{ name: string; description: string; examples: string[] }>>([]);
  const [modes, setModes] = useState<Array<{ name: string; description: string; default: boolean }>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showVisualBuilder, setShowVisualBuilder] = useState(true);

  useEffect(() => {
    loadDatatypes();
  }, []);

  // Expose getSchema method to parent component via callback
  useEffect(() => {
    if (onReady) {
      const getSchema = () => JSON.stringify({ columns });
      onReady(getSchema);
    }
  }, [columns, onReady]);

  const loadDatatypes = async () => {
    try {
      const response = await bigQueryAPI.getDatatypes();
      setDatatypes(response.data.datatypes);
      setModes(response.data.modes);
      setLoading(false);
    } catch (err) {
      setError('Failed to load BigQuery data types');
      setLoading(false);
    }
  };

  const handleColumnChange = (id: string, field: keyof Column, value: string) => {
    const updated = columns.map((col) =>
      col.id === id ? { ...col, [field]: value } : col
    );
    setColumns(updated);
  };

  const addColumn = () => {
    const newId = String(Math.max(...columns.map((c) => parseInt(c.id) || 0), 0) + 1);
    const newColumn: Column = {
      id: newId,
      name: '',
      type: 'STRING',
      mode: 'NULLABLE',
      description: '',
    };
    const updated = [...columns, newColumn];
    setColumns(updated);
  };

  const deleteColumn = (id: string) => {
    const updated = columns.filter((col) => col.id !== id);
    setColumns(updated);
  };

  const moveColumn = (id: string, direction: 'up' | 'down') => {
    const index = columns.findIndex((col) => col.id === id);
    if (
      (direction === 'up' && index > 0) ||
      (direction === 'down' && index < columns.length - 1)
    ) {
      const updated = [...columns];
      const newIndex = direction === 'up' ? index - 1 : index + 1;
      [updated[index], updated[newIndex]] = [updated[newIndex], updated[index]];
      setColumns(updated);
    }
  };

  if (loading) {
    return <div className="text-center py-4">Loading data types...</div>;
  }

  return (
    <div className="space-y-4">
      {error && <Alert type="error" message={error} onClose={() => setError(null)} />}

      {/* Toggle Button */}
      <div className="flex gap-2">
        <button
          onClick={() => setShowVisualBuilder(true)}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            showVisualBuilder
              ? 'bg-primary-500 text-white'
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
          }`}
        >
          📋 Visual Builder
        </button>
        <button
          onClick={() => setShowVisualBuilder(false)}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            !showVisualBuilder
              ? 'bg-primary-500 text-white'
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
          }`}
        >
          {} JSON Editor
        </button>
      </div>

      {showVisualBuilder ? (
        <>
          {/* Visual Schema Builder */}
          <div className="space-y-4">
            {columns.map((column, index) => (
              <Card key={column.id} className="bg-gray-50">
                <div className="space-y-3">
                  {/* Column Name and Type */}
                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-gray-700 mb-1">
                        Column Name *
                      </label>
                      <input
                        type="text"
                        value={column.name}
                        onChange={(e) => handleColumnChange(column.id, 'name', e.target.value)}
                        placeholder="e.g., customer_id"
                        className="w-full px-2 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-700 mb-1">
                        Data Type *
                      </label>
                      <select
                        value={column.type}
                        onChange={(e) => handleColumnChange(column.id, 'type', e.target.value)}
                        className="w-full px-2 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      >
                        {datatypes.map((dt) => (
                          <option key={dt.name} value={dt.name}>
                            {dt.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-700 mb-1">
                        Mode *
                      </label>
                      <select
                        value={column.mode}
                        onChange={(e) => handleColumnChange(column.id, 'mode', e.target.value)}
                        className="w-full px-2 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      >
                        {modes.map((m) => (
                          <option key={m.name} value={m.name}>
                            {m.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Description */}
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">
                      Description (optional)
                    </label>
                    <input
                      type="text"
                      value={column.description}
                      onChange={(e) => handleColumnChange(column.id, 'description', e.target.value)}
                      placeholder="e.g., Unique customer identifier"
                      className="w-full px-2 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>

                  {/* Type Description */}
                  <div className="bg-blue-50 p-2 rounded border border-blue-200 text-xs">
                    <p className="text-blue-900 font-medium">
                      {datatypes.find((dt) => dt.name === column.type)?.description}
                    </p>
                  </div>

                  {/* Actions */}
                  <div className="flex gap-2 pt-2 border-t border-gray-300">
                    <button
                      type="button"
                      onClick={() => moveColumn(column.id, 'up')}
                      disabled={index === 0}
                      className="px-2 py-1 text-sm bg-gray-300 hover:bg-gray-400 disabled:opacity-50 rounded text-gray-700"
                    >
                      ↑
                    </button>
                    <button
                      type="button"
                      onClick={() => moveColumn(column.id, 'down')}
                      disabled={index === columns.length - 1}
                      className="px-2 py-1 text-sm bg-gray-300 hover:bg-gray-400 disabled:opacity-50 rounded text-gray-700"
                    >
                      ↓
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteColumn(column.id)}
                      className="px-2 py-1 text-sm bg-red-500 hover:bg-red-600 text-white rounded"
                    >
                      Delete
                    </button>
                    <div className="flex-1"></div>
                    <span className="text-xs text-gray-500 py-1">Column {index + 1}</span>
                  </div>
                </div>
              </Card>
            ))}

            {/* Add Column Button */}
            <button
              type="button"
              onClick={addColumn}
              className="w-full px-4 py-2 border-2 border-dashed border-gray-300 rounded-lg text-gray-700 hover:border-primary-500 hover:bg-primary-50 transition-colors font-medium"
            >
              + Add Column
            </button>
          </div>
        </>
      ) : (
        <>
          {/* JSON Editor Mode */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Schema JSON
            </label>
            <textarea
              value={JSON.stringify({ columns }, null, 2)}
              onChange={(e) => {
                try {
                  const parsed = JSON.parse(e.target.value);
                  if (Array.isArray(parsed.columns)) {
                    setColumns(parsed.columns);
                  }
                } catch {
                  // Invalid JSON, keep the textarea content as is
                }
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              rows={12}
            />
          </div>
        </>
      )}

      {/* Summary */}
      <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
        <h4 className="text-sm font-medium text-blue-900 mb-2">Schema Summary</h4>
        <div className="text-sm text-blue-800">
          <p>
            <strong>{columns.length}</strong> column{columns.length !== 1 ? 's' : ''} defined
          </p>
          <div className="mt-2 space-y-1">
            {columns.map((col, idx) => (
              <p key={col.id} className="text-xs">
                {idx + 1}. <strong>{col.name || '(empty)'}</strong> ({col.type}, {col.mode})
              </p>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
