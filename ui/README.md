# 🎨 GCP Data Storage UI - React TypeScript Application

A modern, responsive React TypeScript web UI for managing multi-project GCP data storage operations. Built with Vite, TailwindCSS, and React Router.

## 🚀 Quick Start

### Prerequisites
- Node.js 16+ and npm
- Django backend running on http://localhost:8000

### Installation & Setup

```bash
cd ui
npm install
```

### Development

```bash
npm run dev
```

The application will be available at **http://localhost:3000**

The Vite dev server automatically proxies `/api` requests to the Django backend at `http://localhost:8000`.

### Build for Production

```bash
npm run build
```

Outputs optimized build to `dist/` directory.

### Preview Production Build

```bash
npm run preview
```

---

## 📁 Project Structure

```
ui/
├── src/
│   ├── pages/              # Page components
│   │   ├── ProjectsPage.tsx           # Projects list and creation
│   │   ├── AccountDetailPage.tsx      # Account and DataSource management
│   │   └── FileUploadPage.tsx         # File upload and status tracking
│   ├── components/
│   │   └── ui/             # Reusable UI components
│   │       └── index.tsx    # Button, Input, Alert, Card, etc.
│   ├── lib/
│   │   ├── api.ts          # Axios instance with interceptors
│   │   └── api-client.ts   # API endpoints and TypeScript interfaces
│   ├── store/
│   │   └── appStore.ts     # Zustand global state management
│   ├── App.tsx             # Main app with routing
│   ├── main.tsx            # Entry point
│   └── index.css           # Global styles with Tailwind
├── index.html              # HTML template
├── package.json            # Dependencies
├── tsconfig.json           # TypeScript configuration
├── vite.config.ts          # Vite configuration
├── tailwind.config.js      # TailwindCSS configuration
└── postcss.config.js       # PostCSS configuration
```

---

## 🔌 API Integration

### Base Configuration

- **API Base URL**: http://localhost:8000/api
- **Dev Proxy**: Vite proxies `/api` to Django backend
- **Configurable**: Set `VITE_API_BASE_URL` environment variable for different endpoints

### API Client (src/lib/api-client.ts)

Provides TypeScript-typed API methods for all endpoints:

```typescript
// Projects
projectsAPI.list()
projectsAPI.get(id)
projectsAPI.create(data)
projectsAPI.update(id, data)
projectsAPI.delete(id)

// Accounts
accountsAPI.list(projectId?)
accountsAPI.get(id)
accountsAPI.create(data)
// ... etc

// DataSources
dataSourcesAPI.list(accountId?)
dataSourcesAPI.get(id)
dataSourcesAPI.create(data)
dataSourcesAPI.updateSchema(id, schema)
// ... etc

// File Uploads
fileUploadsAPI.list(dataSourceId?)
fileUploadsAPI.get(id)
fileUploadsAPI.create(dataSourceId, file)
fileUploadsAPI.delete(id)

// Cloud Tasks
cloudTasksAPI.list(fileUploadId?)
cloudTasksAPI.get(id)
```

### Axios Interceptors

- **Request**: Automatically adds Bearer token from localStorage
- **Response**: Handles 401 errors by clearing token and redirecting to login

---

## 🎨 UI Components

All reusable components are in `src/components/ui/index.tsx`:

### Button
```tsx
<Button variant="primary" size="md" isLoading={false}>
  Click me
</Button>
```
**Variants**: primary, secondary, danger  
**Sizes**: sm, md, lg

### Input
```tsx
<Input
  label="Email"
  placeholder="user@example.com"
  error={errorMessage}
  onChange={handleChange}
/>
```

### Select
```tsx
<Select
  label="Project"
  options={[
    { value: 1, label: 'Project A' },
    { value: 2, label: 'Project B' },
  ]}
  onChange={handleChange}
/>
```

### Card
```tsx
<Card title="My Card">
  Card content here
</Card>
```

### Alert
```tsx
<Alert
  type="success" // success, error, info, warning
  message="Operation completed!"
  onClose={handleClose}
/>
```

### StatusBadge
```tsx
<StatusBadge status="COMPLETED" />
```
**Statuses**: PENDING, UPLOADED_TO_GCS, PROCESSING, COMPLETED, FAILED

### Loading
```tsx
<Loading fullScreen={false} />
```

---

## 🌐 Pages

### Projects Page (`/`)
- List all GCP projects
- Create new project
- Delete projects
- Navigate to account management

**Features**:
- Form validation
- Error handling
- Success notifications
- Card-based layout

### Account Detail Page (`/projects/:projectId`)
- View account details (dataset, bucket)
- Create new DataSources
- List all DataSources in account
- Navigate to file uploads

**Features**:
- JSON schema editor
- Schema versioning
- DataSource navigation

### File Upload Page (`/accounts/:accountId/datasources/:dataSourceId`)
- Drag-and-drop file upload
- Support for CSV, XLS, XLSX files
- Real-time status updates (3-second polling)
- Upload history with timestamps
- File deletion

**Features**:
- File type validation
- File size tracking
- Status badges (PENDING → UPLOADED_TO_GCS → PROCESSING → COMPLETED)
- Error message display
- GCS path tracking
- Time-relative display (e.g., "5 minutes ago")

---

## 💾 State Management

### Zustand Store (src/store/appStore.ts)

Global state management for:
- **Projects**: List, selected project
- **Accounts**: List, selected account
- **DataSources**: List, selected datasource
- **File Uploads**: List with polling support
- **Cloud Tasks**: Background job tracking
- **UI State**: Loading, error, success messages

```typescript
import { useAppStore } from '@/store/appStore';

const { projects, setProjects, isLoading, setIsLoading } = useAppStore();
```

---

## 🔄 Real-time Updates

### File Upload Polling

The FileUploadPage polls the API every 3 seconds to update file statuses:

```typescript
useEffect(() => {
  loadData();
  const interval = setInterval(loadData, 3000);
  return () => clearInterval(interval);
}, [dataSourceId]);
```

This provides near-real-time status updates without WebSockets.

---

## 🎯 Key Features

### 1. Hierarchical Navigation
```
Projects → Accounts → DataSources → File Uploads
```

### 2. CRUD Operations
Full Create, Read, Update, Delete operations for all resources

### 3. File Upload Management
- Multiple file types support (CSV, XLS, XLSX)
- Drag-and-drop interface
- Progress tracking
- Status indicators
- Error messages

### 4. Schema Management
- JSON schema editing
- Schema versioning
- Schema validation integration

### 5. Status Tracking
Real-time pipeline status:
- PENDING: File awaiting upload
- UPLOADED_TO_GCS: In Cloud Storage
- PROCESSING: Being loaded into BigQuery
- COMPLETED: Successfully processed
- FAILED: Upload or processing failed

### 6. Error Handling
- API error display
- Form validation
- Success notifications
- Retry capabilities

---

## 🔐 Environment Variables

Create a `.env.local` file for development:

```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_ENV=development
```

For production, set via build environment:
```bash
VITE_API_BASE_URL=https://api.example.com npm run build
```

---

## 📦 Dependencies

### Core
- **React 18.2**: UI library
- **React Router 6.22**: Client-side routing
- **TypeScript**: Type safety

### UI & Styling
- **TailwindCSS 3.4**: Utility-first CSS
- **PostCSS**: CSS processing
- **Autoprefixer**: CSS vendor prefixes

### State & API
- **Zustand 4.4**: State management
- **Axios 1.6**: HTTP client

### Utilities
- **date-fns 3.3**: Date formatting and utilities

### Build Tools
- **Vite 5.1**: Lightning-fast dev server and build
- **@vitejs/plugin-react 4.2**: React plugin for Vite

---

## 🛠️ Development Tips

### Hot Module Replacement (HMR)
Vite enables HMR by default. Changes to `.tsx` files automatically refresh in the browser.

### TypeScript Development
- Full type checking with strict mode enabled
- Use `useAppStore()` for typed state access
- All API methods are fully typed with response interfaces

### Debugging
1. Open browser DevTools (F12)
2. React DevTools extension recommended
3. Check Network tab for API calls
4. Console for error messages and logs

### Adding New Pages
1. Create component in `src/pages/`
2. Add route in `src/App.tsx`
3. Add navigation link in Layout

### Adding New API Endpoints
1. Define types in `src/lib/api-client.ts`
2. Add API methods object
3. Use in components via `import { endpoint API } from '@/lib/api-client'`

---

## 🚀 Deployment

### Docker
```dockerfile
# Build stage
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Serve stage
FROM node:18-alpine
WORKDIR /app
RUN npm install -g serve
COPY --from=build /app/dist ./dist
EXPOSE 3000
CMD ["serve", "-s", "dist", "-l", "3000"]
```

### Cloud Run
```bash
# Build Docker image
docker build -t gcp-data-storage-ui .

# Push to Google Container Registry
docker tag gcp-data-storage-ui gcr.io/YOUR_PROJECT/gcp-data-storage-ui
docker push gcr.io/YOUR_PROJECT/gcp-data-storage-ui

# Deploy to Cloud Run
gcloud run deploy gcp-data-storage-ui \
  --image gcr.io/YOUR_PROJECT/gcp-data-storage-ui \
  --platform managed \
  --region us-central1 \
  --set-env-vars VITE_API_BASE_URL=https://your-api.com/api
```

### Static Hosting (Firebase, Vercel, Netlify)
1. Build: `npm run build`
2. Deploy `dist/` folder
3. Configure environment variable for API URL

---

## 📝 Notes

- **API Proxy**: Dev server proxies `/api` to Django backend - no CORS issues
- **Responsive**: Mobile-first TailwindCSS design works on all devices
- **Accessibility**: Semantic HTML, proper labels, keyboard navigation
- **Performance**: Lazy loading, code splitting, optimized builds

---

## ❓ Troubleshooting

### API Connection Issues
- Ensure Django backend is running on http://localhost:8000
- Check Vite proxy configuration in `vite.config.ts`
- Verify CORS settings in Django settings.py

### Build Errors
- Clear `node_modules/` and `package-lock.json`
- Run `npm install` again
- Ensure Node.js version is 16+

### TypeScript Errors
- All errors should resolve after `npm install`
- Run `npm run type-check` to verify types
- Check import paths match actual file locations

### Styling Issues
- Ensure TailwindCSS is built (check `dist/` after build)
- Clear browser cache (Ctrl+Shift+Delete)
- Verify CSS file is being loaded in Network tab

---

## 📚 Additional Resources

- [React Documentation](https://react.dev)
- [React Router Documentation](https://reactrouter.com)
- [TypeScript Handbook](https://www.typescriptlang.org/docs)
- [TailwindCSS Documentation](https://tailwindcss.com/docs)
- [Vite Documentation](https://vitejs.dev)
- [Zustand Documentation](https://github.com/pmndrs/zustand)

---

**Ready to use!** Start the dev server with `npm run dev` and begin building 🚀
