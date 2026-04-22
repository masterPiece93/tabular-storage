# ⚡ Quick Reference - React UI

## 🚀 Get Started in 60 Seconds

```bash
cd ui
npm install
npm run dev
```

**Open**: http://localhost:3000

---

## 📁 File Locations

| What | Where |
|------|-------|
| Pages | `src/pages/` |
| Components | `src/components/ui/` |
| API Methods | `src/lib/api-client.ts` |
| State Store | `src/store/appStore.ts` |
| Styles | `src/index.css` |
| Config | `vite.config.ts` |

---

## 🎨 Pages

```
/ (root)                                           → ProjectsPage
/projects/:projectId                               → AccountDetailPage
/accounts/:accountId/datasources/:dataSourceId     → FileUploadPage
```

---

## 🧩 Components

### Import
```typescript
import { Button, Input, Select, Card, Alert, StatusBadge, Loading } from '@/components/ui';
```

### Usage
```tsx
// Button
<Button variant="primary" size="md" onClick={handler}>
  Click me
</Button>

// Input
<Input label="Name" placeholder="..." required />

// Card
<Card title="My Card">
  Content here
</Card>

// Alert
<Alert type="success" message="Done!" onClose={handler} />

// StatusBadge
<StatusBadge status="COMPLETED" />

// Loading
<Loading fullScreen={true} />
```

---

## 🔌 API Methods

```typescript
import { 
  projectsAPI, 
  accountsAPI, 
  dataSourcesAPI, 
  fileUploadsAPI,
  cloudTasksAPI 
} from '@/lib/api-client';

// Projects
projectsAPI.list()
projectsAPI.get(id)
projectsAPI.create(data)
projectsAPI.update(id, data)
projectsAPI.delete(id)

// Accounts
accountsAPI.list(projectId?)
accountsAPI.create(data)
// ... etc

// File Uploads
fileUploadsAPI.create(dataSourceId, file)
fileUploadsAPI.list(dataSourceId?)
```

---

## 💾 State Management

```typescript
import { useAppStore } from '@/store/appStore';

const {
  projects,
  setProjects,
  selectedProject,
  setSelectedProject,
  isLoading,
  setIsLoading,
  error,
  setError,
  success,
  setSuccess,
  // ... more
} = useAppStore();
```

---

## 🔄 Common Patterns

### Fetch Data
```typescript
useEffect(() => {
  const load = async () => {
    setIsLoading(true);
    try {
      const res = await projectsAPI.list();
      setProjects(res.data);
    } catch (err) {
      setError('Failed to load');
    } finally {
      setIsLoading(false);
    }
  };
  load();
}, []);
```

### Create Resource
```typescript
const handleCreate = async (formData) => {
  setIsLoading(true);
  try {
    const res = await projectsAPI.create(formData);
    setProjects([...projects, res.data]);
    setSuccess('Created!');
  } catch (err) {
    setError('Failed to create');
  } finally {
    setIsLoading(false);
  }
};
```

### Delete Resource
```typescript
const handleDelete = async (id) => {
  if (!confirm('Delete?')) return;
  try {
    await projectsAPI.delete(id);
    setProjects(projects.filter(p => p.id !== id));
  } catch (err) {
    setError('Delete failed');
  }
};
```

### Real-time Polling
```typescript
useEffect(() => {
  const loadData = async () => {
    const res = await fileUploadsAPI.list(dataSourceId);
    setFileUploads(res.data);
  };

  loadData();
  const interval = setInterval(loadData, 3000);
  return () => clearInterval(interval);
}, [dataSourceId]);
```

---

## 📦 npm Scripts

```bash
npm run dev          # Dev server (hot reload)
npm run build        # Production build
npm run preview      # Preview prod build
npm run type-check   # TypeScript check
npm run lint         # ESLint (if configured)
```

---

## 🐳 Docker

### Development
```bash
docker build -f ui/Dockerfile.dev -t ui-dev .
docker run -p 3000:3000 -v $(pwd)/ui:/app ui-dev
```

### Production
```bash
docker build -f ui/Dockerfile -t ui-prod .
docker run -p 3000:3000 ui-prod
```

### Full Stack
```bash
docker-compose -f docker-compose.full.yml up
```

---

## 🌍 Environment Variables

Create `.env.local`:
```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_ENV=development
```

Access in code:
```typescript
const apiUrl = import.meta.env.VITE_API_BASE_URL;
```

---

## 📋 Status Values

```
PENDING              → File waiting to upload
UPLOADED_TO_GCS     → In Cloud Storage
PROCESSING          → Loading into BigQuery
COMPLETED           → Successfully done
FAILED              → Error occurred
```

---

## 🎨 Button Variants & Sizes

### Variants
- `primary` (blue)
- `secondary` (gray)
- `danger` (red)

### Sizes
- `sm` (small)
- `md` (medium)
- `lg` (large)

Example:
```tsx
<Button variant="danger" size="lg">Delete</Button>
```

---

## 🔍 Debugging

### Browser DevTools
1. Press F12 to open DevTools
2. React tab shows component tree
3. Network tab shows API calls
4. Console shows errors and logs

### Common Issues
```
API not responding
→ Check Django is running on localhost:8000

Port 3000 in use
→ npm run dev -- --port 3001

Module errors
→ npm install && npm run dev

TypeScript errors
→ npm run type-check

Styling issues
→ npm run build (Tailwind needs to process)
```

---

## 📚 Documentation

- **Full Guide**: `README.md`
- **Setup Steps**: `SETUP.md`
- **Implementation Details**: `IMPLEMENTATION_SUMMARY.md`
- **This Quickref**: You're reading it!

---

## 🚀 Deploy to Cloud Run

```bash
# Build image
docker build -f ui/Dockerfile -t gcr.io/PROJECT/ui .
docker push gcr.io/PROJECT/ui

# Deploy
gcloud run deploy ui \
  --image gcr.io/PROJECT/ui \
  --region us-central1 \
  --set-env-vars VITE_API_BASE_URL=https://api.example.com
```

---

## ✅ Verification Checklist

- [ ] Node.js 16+ installed
- [ ] npm install completed
- [ ] .env.local created
- [ ] npm run dev works
- [ ] http://localhost:3000 loads
- [ ] Projects page displays
- [ ] API calls work (DevTools Network tab)
- [ ] Django backend accessible

---

## 💡 Pro Tips

1. **Hot reload**: Changes to `.tsx` auto-update browser
2. **Proxy**: `/api` calls go to Django, no CORS
3. **Polling**: Real-time status every 3 seconds
4. **Offline**: App won't work without Django backend
5. **TypeScript**: Full type checking, catch errors early
6. **Components**: Reusable in any page
7. **State**: Zustand is simple and fast
8. **Tailwind**: Use class names for styling

---

## 🎯 Workflow

1. **Start servers**
   ```bash
   # Terminal 1: Django
   cd backend && python manage.py runserver
   
   # Terminal 2: React
   cd ui && npm run dev
   ```

2. **Open browser**: http://localhost:3000

3. **Create test data**
   - Create Project
   - Create Account
   - Create DataSource
   - Upload file

4. **Monitor progress**: Watch real-time status updates

5. **Check admin**: http://localhost:8000/admin (admin/admin123)

---

## 📞 Need Help?

- Check `README.md` for detailed docs
- See `SETUP.md` for installation help
- Review `IMPLEMENTATION_SUMMARY.md` for overview
- Check browser console for error messages
- Verify Django is running: http://localhost:8000/api/projects/

---

**Happy coding! 🚀**
