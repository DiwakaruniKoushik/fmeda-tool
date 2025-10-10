# Frontend File Structure

Complete listing of all files to be created in the `frontend/` directory.

## Directory Tree

```
frontend/
├── public/
│   └── index.html                        # HTML template
│
├── src/
│   ├── api/
│   │   └── client.js                     # Axios instance and API methods
│   │
│   ├── components/
│   │   ├── Common/
│   │   │   ├── EmptyState.jsx           # Empty state component
│   │   │   ├── ErrorBoundary.jsx        # Error boundary for error handling
│   │   │   └── LoadingOverlay.jsx       # Loading spinner overlay
│   │   │
│   │   ├── Layout/
│   │   │   └── Navigation.jsx           # Top navigation bar
│   │   │
│   │   ├── TierStatus/
│   │   │   └── TierStatusBadge.jsx      # Tier status badge in nav
│   │   │
│   │   ├── Projects/
│   │   │   ├── ProjectCard.jsx          # Project card for dashboard
│   │   │   └── CreateProjectModal.jsx   # Modal to create new project
│   │   │
│   │   ├── SafetyGoals/
│   │   │   ├── SafetyGoalsList.jsx      # List of safety goals
│   │   │   └── SafetyGoalForm.jsx       # Form to add safety goal
│   │   │
│   │   ├── SafetyMechanisms/
│   │   │   ├── SafetyMechanismsList.jsx # List of safety mechanisms
│   │   │   └── SafetyMechanismForm.jsx  # Form to add mechanism
│   │   │
│   │   ├── Netlist/
│   │   │   ├── NetlistUpload.jsx        # Netlist file upload
│   │   │   └── ComponentConfiguration.jsx # Component config table
│   │   │
│   │   ├── Processing/
│   │   │   └── ProcessingPanel.jsx      # Processing panel with WebSocket
│   │   │
│   │   └── Results/
│   │       ├── FMEDAResultsTable.jsx    # Results table
│   │       └── ExportButton.jsx         # Excel export button
│   │
│   ├── hooks/
│   │   ├── useTierStatus.js             # Tier status hook
│   │   └── useProjects.js               # Project management hook
│   │
│   ├── pages/
│   │   ├── Dashboard.jsx                # Dashboard page (project list)
│   │   ├── ProjectDetail.jsx            # Project detail page (tabs)
│   │   └── Settings.jsx                 # Settings page (tier info)
│   │
│   ├── utils/
│   │   ├── constants.js                 # App constants (tiers, limits, etc.)
│   │   └── helpers.js                   # Helper functions
│   │
│   ├── App.jsx                          # Main App component
│   ├── index.js                         # Entry point
│   └── theme.js                         # Mantine theme configuration
│
├── .env.example                         # Example environment variables
├── .eslintrc.cjs                        # ESLint configuration
├── .gitignore                           # Git ignore file
├── Dockerfile                           # Production Dockerfile
├── Dockerfile.dev                       # Development Dockerfile
├── docker-compose.dev.yml               # Docker Compose dev override
├── install.sh                           # Installation script
├── nginx.conf                           # Nginx configuration
├── package.json                         # NPM dependencies
├── vite.config.js                       # Vite configuration
├── FILE_STRUCTURE.md                    # This file
├── README.md                            # Frontend README
└── SETUP.md                             # Setup guide
```

## File Descriptions

### Core Configuration Files

- **package.json**: NPM dependencies including React, Mantine, and all required libraries
- **vite.config.js**: Vite build configuration with proxy setup
- **.eslintrc.cjs**: ESLint rules for code quality
- **.gitignore**: Files to ignore in version control
- **.env.example**: Example environment variables

### Docker Files

- **Dockerfile**: Multi-stage production build with Nginx
- **Dockerfile.dev**: Development build for hot reload
- **nginx.conf**: Nginx configuration for serving frontend and proxying API
- **docker-compose.dev.yml**: Docker Compose override for development

### Source Code

#### API Layer (`src/api/`)
- **client.js**: Axios instance, API methods, and WebSocket helper

#### Components (`src/components/`)

**Common Components:**
- **EmptyState.jsx**: Reusable empty state UI
- **ErrorBoundary.jsx**: React error boundary for error handling
- **LoadingOverlay.jsx**: Loading spinner with optional overlay

**Layout:**
- **Navigation.jsx**: Top navigation with tier badge and links

**Tier Status:**
- **TierStatusBadge.jsx**: Badge showing current tier

**Projects:**
- **ProjectCard.jsx**: Card displaying project summary
- **CreateProjectModal.jsx**: Modal for creating new projects

**Safety Goals:**
- **SafetyGoalsList.jsx**: List of safety goals with add button
- **SafetyGoalForm.jsx**: Form to add new safety goal

**Safety Mechanisms:**
- **SafetyMechanismsList.jsx**: List of mechanisms with add button
- **SafetyMechanismForm.jsx**: Form to add new mechanism

**Netlist:**
- **NetlistUpload.jsx**: Drag-and-drop netlist upload
- **ComponentConfiguration.jsx**: Table for configuring components

**Processing:**
- **ProcessingPanel.jsx**: Processing UI with WebSocket progress

**Results:**
- **FMEDAResultsTable.jsx**: Tier-aware results table
- **ExportButton.jsx**: Button to export results to Excel

#### Hooks (`src/hooks/`)
- **useTierStatus.js**: Hook for fetching and managing tier status
- **useProjects.js**: Hook for project CRUD operations

#### Pages (`src/pages/`)
- **Dashboard.jsx**: Main dashboard with project list
- **ProjectDetail.jsx**: Single project view with tabs
- **Settings.jsx**: System settings and tier information

#### Utilities (`src/utils/`)
- **constants.js**: App-wide constants (tiers, limits, column definitions)
- **helpers.js**: Helper functions (formatting, validation, calculations)

### Documentation

- **README.md**: Overview, features, and basic usage
- **SETUP.md**: Detailed setup and integration guide
- **FILE_STRUCTURE.md**: This file - complete file listing

### Scripts

- **install.sh**: Automated installation script

## Component Hierarchy

```
App
├── ErrorBoundary
└── AppShell
    ├── Navigation
    │   ├── TierStatusBadge
    │   └── ActionIcons
    └── Routes
        ├── Dashboard
        │   ├── ProjectCard (multiple)
        │   └── CreateProjectModal
        │
        ├── ProjectDetail
        │   ├── Tabs
        │   │   ├── SafetyGoalsList
        │   │   │   └── SafetyGoalForm
        │   │   ├── SafetyMechanismsList
        │   │   │   └── SafetyMechanismForm
        │   │   ├── NetlistUpload
        │   │   ├── ComponentConfiguration
        │   │   ├── ProcessingPanel
        │   │   └── FMEDAResultsTable
        │   │       └── ExportButton
        │
        └── Settings
            └── Tier information cards
```

## Dependencies

### Production Dependencies
```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "react-router-dom": "^6.20.0",
  "@mantine/core": "^8.3.0",
  "@mantine/hooks": "^8.3.0",
  "@mantine/notifications": "^8.3.0",
  "@mantine/modals": "^8.3.0",
  "@mantine/dropzone": "^8.3.0",
  "@tabler/icons-react": "^2.44.0",
  "axios": "^1.6.2",
  "date-fns": "^2.30.0"
}
```

### Development Dependencies
```json
{
  "@vitejs/plugin-react": "^4.2.1",
  "vite": "^5.0.8",
  "eslint": "^8.55.0",
  "eslint-plugin-react": "^7.33.2",
  "eslint-plugin-react-hooks": "^4.6.0"
}
```

## Total File Count

- **Configuration**: 9 files
- **Source Code**: 29 files
- **Documentation**: 3 files
- **Scripts**: 1 file

**Total: 42 files**

## Quick Setup

1. Create the `frontend/` directory structure
2. Copy all file contents to their respective locations
3. Run installation:
   ```bash
   cd frontend
   chmod +x install.sh
   ./install.sh
   ```
4. Start development:
   ```bash
   npm run dev
   ```

## Notes

- All `.jsx` files use functional components with hooks
- No class components are used
- All files include comprehensive comments
- Components follow Mantine v8.3.0 conventions
- API integration is centralized in `src/api/client.js`
- State management uses React hooks (no Redux/MobX)
- Tier-specific logic is handled throughout the app
- WebSocket support for real-time processing updates

## Related Documentation

- See `README.md` for feature overview
- See `SETUP.md` for integration with backend
- See Phase 4 completion document for API details