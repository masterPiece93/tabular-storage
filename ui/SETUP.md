# 🎨 React UI Setup Guide

This guide helps you set up and run the React TypeScript UI for the GCP Data Storage application.

## Prerequisites

- **Node.js**: Version 16 or higher
- **npm**: Comes with Node.js
- **Django Backend**: Running on http://localhost:8000

## ⚡ Quick Start (5 minutes)

### Option 1: Direct Installation

```bash
cd ui

# Install dependencies
npm install

# Start development server
npm run dev
```

**Access**: http://localhost:3000

The dev server automatically proxies API calls to http://localhost:8000/api

### Option 2: Using the Start Script

```bash
cd ui
chmod +x start.sh
./start.sh
```

This script:
- Installs dependencies if needed
- Creates `.env.local` from `.env.example`
- Starts the development server

### Option 3: Docker Development

```bash
# Build and run with Docker
docker build -f ui/Dockerfile.dev -t gcp-storage-ui-dev .

# Run with network access to Django
docker run -p 3000:3000 \
  -e VITE_API_BASE_URL=http://localhost:8000/api \
  -v $(pwd)/ui:/app \
  -v /app/node_modules \
  gcp-storage-ui-dev
```

### Option 4: Docker Compose (Full Stack)

```bash
# Run both Django backend and React UI together
docker-compose -f docker-compose.full.yml up
```

Access:
- **React UI**: http://localhost:3000
- **Django API**: http://localhost:8000/api
- **Django Admin**: http://localhost:8000/admin

---

## 📦 Installation

### 1. Navigate to UI Directory
```bash
cd ui
```

### 2. Install Dependencies
```bash
npm install
```

This installs all required packages:
- React 18.2
- React Router 6
- TypeScript
- Vite
- TailwindCSS
- Axios
- Zustand
- date-fns

### 3. Create Environment File
```bash
cp .env.example .env.local
```

Edit `.env.local` if needed:
```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_ENV=development
```

---

## 🚀 Development

### Start Development Server
```bash
npm run dev
```

**Output**:
```
VITE v5.1.2  ready in XXX ms

➜  Local:   http://localhost:3000/
➜  press h to show help
```

### Features
- **Hot Module Replacement**: Auto-refresh on code changes
- **API Proxy**: `/api` calls proxied to Django backend
- **Source Maps**: Full TypeScript debugging support

### Development Tips
1. Open http://localhost:3000 in browser
2. Open DevTools (F12)
3. React DevTools extension recommended for debugging
4. Changes to `.tsx` files auto-reload
5. Check Network tab to verify API calls

---

## 🏗️ Building for Production

### Build Optimized Bundle
```bash
npm run build
```

**Output**: Optimized files in `dist/` directory

### Test Production Build Locally
```bash
npm run preview
```

This serves the production build at http://localhost:4173

### Build with Custom API URL
```bash
VITE_API_BASE_URL=https://api.example.com npm run build
```

---

## 🐳 Docker Deployment

### Production Dockerfile

The `Dockerfile` includes multi-stage build for optimized size:

```bash
# Build image
docker build -t gcp-storage-ui:latest .

# Run container
docker run -p 3000:3000 \
  -e VITE_API_BASE_URL=https://api.example.com \
  gcp-storage-ui:latest
```

### Cloud Run Deployment

```bash
# Build and push to Google Container Registry
gcloud builds submit --tag gcr.io/YOUR_PROJECT/gcp-storage-ui ui/

# Deploy to Cloud Run
gcloud run deploy gcp-storage-ui \
  --image gcr.io/YOUR_PROJECT/gcp-storage-ui \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars VITE_API_BASE_URL=https://your-api-url.com/api
```

### Static Hosting (Firebase, Vercel, Netlify)

1. **Build**: `npm run build`
2. **Deploy `dist/` folder** to your hosting service
3. **Set environment variable**: `VITE_API_BASE_URL` to your API URL

---

## 📚 Project Structure

```
ui/
├── src/
│   ├── pages/              # Page components
│   │   ├── ProjectsPage.tsx
│   │   ├── AccountDetailPage.tsx
│   │   └── FileUploadPage.tsx
│   ├── components/
│   │   └── ui/
│   │       └── index.tsx    # Reusable UI components
│   ├── lib/
│   │   ├── api.ts          # Axios configuration
│   │   └── api-client.ts   # API methods and types
│   ├── store/
│   │   └── appStore.ts     # State management
│   ├── App.tsx             # Main app with routing
│   ├── main.tsx            # Entry point
│   └── index.css           # Global styles
├── index.html              # HTML template
├── package.json            # Dependencies
├── tsconfig.json           # TypeScript config
├── vite.config.ts          # Vite config
├── tailwind.config.js      # TailwindCSS config
├── Dockerfile              # Production build
├── Dockerfile.dev          # Development build
└── README.md               # Full documentation
```

---

## 🎯 Available Scripts

```bash
npm run dev         # Start development server (hot reload)
npm run build       # Build for production
npm run preview     # Preview production build
npm run type-check  # Check TypeScript types
npm run lint        # Run ESLint (if configured)
```

---

## 🔌 API Integration

The React app communicates with Django API at `/api`:

### Proxied in Development
- **Local Request**: http://localhost:3000/api/projects/
- **Proxies to**: http://localhost:8000/api/projects/
- **No CORS issues** in development

### Production
Set `VITE_API_BASE_URL` environment variable to your API URL.

### API Methods
All available in `src/lib/api-client.ts`:

```typescript
// Projects
projectsAPI.list()
projectsAPI.create(data)
projectsAPI.update(id, data)
projectsAPI.delete(id)

// Accounts
accountsAPI.list()
accountsAPI.create(data)
// ... etc

// File Uploads
fileUploadsAPI.create(dataSourceId, file)
fileUploadsAPI.list()
// ... etc
```

---

## 🎨 UI Components

Reusable components in `src/components/ui/index.tsx`:

### Available Components
- **Button**: Primary, secondary, danger variants
- **Input**: Text input with validation
- **Select**: Dropdown selection
- **TextArea**: Multi-line text input
- **Card**: Container component
- **Alert**: Success, error, info, warning messages
- **StatusBadge**: Status indicator
- **Loading**: Loading spinner

### Example Usage
```tsx
import { Button, Card, Input, Alert } from '../components/ui';

<Card title="My Form">
  <Input label="Name" placeholder="Enter name" />
  <Button onClick={handleSubmit}>Submit</Button>
</Card>
```

---

## 🔄 State Management

Global state using Zustand:

```typescript
import { useAppStore } from '@/store/appStore';

const { projects, setProjects, isLoading } = useAppStore();
```

Manages:
- Projects list and selection
- Accounts and DataSources
- File uploads
- UI state (loading, error, success)

---

## 🚨 Troubleshooting

### Issue: Cannot connect to API
**Solution**: Ensure Django is running on http://localhost:8000
```bash
cd backend
python manage.py runserver 0.0.0.0:8000
```

### Issue: Port 3000 already in use
**Solution**: Kill the process or use different port
```bash
npm run dev -- --port 3001
```

### Issue: Module not found errors
**Solution**: Clear node_modules and reinstall
```bash
rm -rf node_modules package-lock.json
npm install
```

### Issue: TypeScript errors
**Solution**: Check tsconfig.json and run type checking
```bash
npm run type-check
```

### Issue: Styling not appearing
**Solution**: Clear browser cache and rebuild
```bash
npm run build
```

### Issue: Hot reload not working
**Solution**: Restart dev server
```bash
# Stop current server (Ctrl+C)
npm run dev
```

---

## 📖 Documentation

- **Full Guide**: See `README.md` in ui/ directory
- **React Docs**: https://react.dev
- **TypeScript**: https://www.typescriptlang.org/docs
- **TailwindCSS**: https://tailwindcss.com/docs
- **Vite**: https://vitejs.dev
- **React Router**: https://reactrouter.com

---

## ✅ Verification Checklist

After setup, verify:

- [ ] Node.js 16+ installed: `node --version`
- [ ] npm installed: `npm --version`
- [ ] Dependencies installed: `ls node_modules | head`
- [ ] .env.local created
- [ ] Dev server starts: `npm run dev`
- [ ] Access http://localhost:3000 in browser
- [ ] Projects page loads
- [ ] API calls work (check Network tab in DevTools)
- [ ] Django backend running: http://localhost:8000/api/projects/

---

## 🎉 Next Steps

1. **Run the dev server**: `npm run dev`
2. **Open browser**: http://localhost:3000
3. **Create a GCP Project** in the UI
4. **Create an Account** under the project
5. **Create a DataSource** under the account
6. **Upload a file** to test the pipeline
7. **Monitor status** as file moves through pipeline

---

**Happy coding! 🚀**
