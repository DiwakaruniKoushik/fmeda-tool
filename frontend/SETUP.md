# Frontend Setup Guide

Complete guide to set up and integrate the FMEDA frontend with your existing backend.

## Quick Start

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Start Development Server

```bash
npm run dev
```

The frontend will be available at `http://localhost:3000` and will automatically proxy API requests to `http://localhost:8000`.

## Project Structure

All frontend files should be placed in the `frontend/` directory:

```
frontend/
├── public/
│   └── index.html
├── src/
│   ├── api/
│   │   └── client.js
│   ├── components/
│   │   ├── Common/
│   │   │   ├── EmptyState.jsx
│   │   │   ├── ErrorBoundary.jsx
│   │   │   └── LoadingOverlay.jsx
│   │   ├── Layout/
│   │   │   └── Navigation.jsx
│   │   ├── TierStatus/
│   │   │   └── TierStatusBadge.jsx
│   │   ├── Projects/
│   │   │   ├── ProjectCard.jsx
│   │   │   └── CreateProjectModal.jsx
│   │   ├── SafetyGoals/
│   │   │   ├── SafetyGoalsList.jsx
│   │   │   └── SafetyGoalForm.jsx
│   │   ├── SafetyMechanisms/
│   │   │   ├── SafetyMechanismsList.jsx
│   │   │   └── SafetyMechanismForm.jsx
│   │   ├── Netlist/
│   │   │   ├── NetlistUpload.jsx
│   │   │   └── ComponentConfiguration.jsx
│   │   ├── Processing/
│   │   │   └── ProcessingPanel.jsx
│   │   └── Results/
│   │       ├── FMEDAResultsTable.jsx
│   │       └── ExportButton.jsx
│   ├── hooks/
│   │   ├── useTierStatus.js
│   │   └── useProjects.js
│   ├── pages/
│   │   ├── Dashboard.jsx
│   │   ├── ProjectDetail.jsx
│   │   └── Settings.jsx
│   ├── utils/
│   │   ├── constants.js
│   │   └── helpers.js
│   ├── App.jsx
│   ├── index.js
│   └── theme.js
├── .env.example
├── .eslintrc.cjs
├── .gitignore
├── Dockerfile
├── nginx.conf
├── package.json
├── vite.config.js
├── README.md
└── SETUP.md (this file)
```

## Integration with Existing Project

### Update docker-compose.yml

Add the frontend service to your existing `docker-compose.yml`:

```yaml
services:
  # ... existing backend and postgres services ...

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: fmeda_frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
    environment:
      - NODE_ENV=production
    networks:
      - fmeda_network
```

For **development**, create `docker-compose.dev.yml`:

```yaml
services:
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    container_name: fmeda_frontend_dev
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    environment:
      - NODE_ENV=development
    command: npm run dev
    depends_on:
      - backend
    networks:
      - fmeda_network
```

And create `frontend/Dockerfile.dev`:

```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host"]
```

### Update Backend CORS Settings

Ensure your backend allows requests from the frontend. In `backend/main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:80"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Development Workflow

### Option 1: Run Separately (Recommended for Frontend Development)

**Terminal 1 - Backend:**
```bash
docker-compose up backend postgres
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

This approach gives you:
- ✅ Hot module replacement (instant updates)
- ✅ Faster rebuild times
- ✅ Better debugging experience
- ✅ Direct access to React DevTools

### Option 2: Run Everything in Docker

**Development:**
```bash
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

**Production:**
```bash
docker-compose up --build
```

## Environment Configuration

### Development (.env)

Create `frontend/.env` for local development:

```bash
# API URL (optional - uses proxy by default)
VITE_API_URL=http://localhost:8000/api/v1

# Development mode
NODE_ENV=development
```

### Production

For production, the frontend is built as static files and served by Nginx, which proxies API requests to the backend container.

## Testing API Integration

### 1. Check Backend Health

```bash
curl http://localhost:8000/api/v1/health
```

Should return:
```json
{"status": "healthy"}
```

### 2. Check Tier Status

```bash
curl http://localhost:8000/api/v1/system/tier-status
```

### 3. Test from Frontend

Open browser to `http://localhost:3000` and check:
- Settings page shows current tier
- Dashboard loads without errors
- Browser console shows no CORS errors

## Common Issues and Solutions

### Issue: "Failed to fetch" errors

**Cause:** Backend not running or CORS not configured

**Solution:**
1. Verify backend is running: `curl http://localhost:8000/api/v1/health`
2. Check CORS configuration in `backend/main.py`
3. Check browser console for specific error messages

### Issue: WebSocket connection fails

**Cause:** WebSocket protocol mismatch or proxy configuration

**Solution:**
1. Check WebSocket URL in `src/api/client.js`
2. Verify backend WebSocket endpoint is accessible
3. Check nginx configuration for WebSocket proxy headers

### Issue: Hot reload not working in Docker

**Cause:** Volume mounting issues

**Solution:**
Use `docker-compose.dev.yml` with proper volume configuration, or run frontend locally with `npm run dev`

### Issue: Build fails with "Cannot find module"

**Cause:** Dependencies not installed or outdated

**Solution:**
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Issue: "Port 3000 already in use"

**Cause:** Another process using port 3000

**Solution:**
```bash
# Find and kill the process
lsof -ti:3000 | xargs kill -9

# Or use a different port
npm run dev -- --port 3001
```

## Building for Production

### Build locally

```bash
cd frontend
npm run build
```

Output will be in `frontend/dist/`

### Build with Docker

```bash
docker build -t fmeda-frontend ./frontend
docker run -p 80:80 fmeda-frontend
```

### Test production build locally

```bash
cd frontend
npm run build
npm run preview
```

## Deployment Checklist

- [ ] Backend API is running and accessible
- [ ] CORS is configured correctly
- [ ] Environment variables are set
- [ ] Frontend builds without errors (`npm run build`)
- [ ] All tests pass (`npm test` if you add tests)
- [ ] API endpoints return expected data
- [ ] WebSocket connection works
- [ ] File uploads work (netlist parsing)
- [ ] Excel export works
- [ ] All three tiers display correctly

## Performance Optimization

### 1. Code Splitting

React Router automatically code-splits by route. For further optimization, use dynamic imports:

```javascript
const HeavyComponent = lazy(() => import('./HeavyComponent'));
```

### 2. Memoization

Use React.memo for components that receive the same props:

```javascript
const MemoizedComponent = memo(ExpensiveComponent);
```

### 3. Production Build

Always use production builds for deployment:

```bash
npm run build
```

This enables:
- Minification
- Tree shaking
- Dead code elimination
- Optimized chunk splitting

## Browser Support

The frontend supports:
- Chrome/Edge (last 2 versions)
- Firefox (last 2 versions)
- Safari (last 2 versions)

For IE11 support, additional polyfills would be needed.

## Next Steps

1. **Add Tests**: Install `@testing-library/react` and add unit tests
2. **Add E2E Tests**: Use Playwright or Cypress for end-to-end testing
3. **Add Analytics**: Integrate analytics tracking
4. **Add Error Reporting**: Integrate Sentry or similar
5. **Add CI/CD**: Set up GitHub Actions or similar for automated builds

## Resources

- [Mantine Documentation](https://mantine.dev/)
- [React Router Documentation](https://reactrouter.com/)
- [Vite Documentation](https://vitejs.dev/)
- [Axios Documentation](https://axios-http.com/)

## Support

For issues or questions:
1. Check browser console for errors
2. Check backend logs: `docker-compose logs backend`
3. Review this setup guide
4. Check the Phase 4 completion document for API details