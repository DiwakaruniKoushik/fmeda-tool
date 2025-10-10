# FMEDA Automation Tool - Frontend

A modern, tier-aware frontend for the FMEDA (Failure Mode, Effects, and Diagnostic Analysis) automation tool built with React and Mantine.

## Features

- **Tier-Aware UI**: Adapts interface based on system tier (Core, Residual, or Latent)
- **Project Management**: Create and manage multiple FMEDA projects
- **Safety Configuration**: Define safety goals (1-3) and safety mechanisms (1-5)
- **Netlist Processing**: Upload and parse LTSpice netlists automatically
- **Component Configuration**: Configure FIT rates and failure mode distributions
- **Real-Time Processing**: WebSocket-based progress updates during analysis
- **Results Visualization**: Tier-appropriate FMEDA results table
- **Excel Export**: Export results to Excel format

## Tech Stack

- **React 18**: Modern React with hooks
- **Mantine 8.3.0**: Comprehensive UI component library
- **React Router 6**: Client-side routing
- **Axios**: HTTP client for API calls
- **Vite**: Fast build tool and dev server

## Prerequisites

- Node.js 18+ and npm/yarn
- Backend API running on `http://localhost:8000`

## Installation

```bash
# Install dependencies
npm install

# Or with yarn
yarn install
```

## Development

```bash
# Start development server
npm run dev

# The app will be available at http://localhost:3000
# API calls are proxied to http://localhost:8000
```

## Build for Production

```bash
# Create production build
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
frontend/
├── public/              # Static files
│   └── index.html      # HTML template
├── src/
│   ├── api/            # API client and HTTP utilities
│   │   └── client.js   # Axios instance and API methods
│   ├── components/     # Reusable React components
│   │   ├── Layout/     # Layout components (Navigation, etc.)
│   │   ├── TierStatus/ # Tier status badge
│   │   ├── Projects/   # Project list and cards
│   │   ├── SafetyGoals/    # Safety goal management
│   │   ├── SafetyMechanisms/ # Safety mechanism management
│   │   ├── Netlist/    # Netlist upload and component config
│   │   ├── Processing/ # Processing panel with WebSocket
│   │   └── Results/    # FMEDA results table and export
│   ├── hooks/          # Custom React hooks
│   │   ├── useTierStatus.js  # Tier status management
│   │   └── useProjects.js    # Project data management
│   ├── pages/          # Page components
│   │   ├── Dashboard.jsx     # Project list page
│   │   ├── ProjectDetail.jsx # Single project view
│   │   └── Settings.jsx      # System settings and tier info
│   ├── utils/          # Utility functions and constants
│   │   ├── constants.js  # App-wide constants
│   │   └── helpers.js    # Helper functions
│   ├── App.jsx         # Main App component
│   ├── index.js        # Entry point
│   └── theme.js        # Mantine theme configuration
├── package.json
├── vite.config.js
└── README.md
```

## Key Components

### Dashboard
- Lists all projects with basic statistics
- Create new projects
- Navigate to project details

### ProjectDetail
- Tabbed interface for project management:
  - **Setup**: Safety goals and mechanisms
  - **Netlist**: Upload and parse netlist files
  - **Components**: Configure FIT rates and failure modes
  - **Process**: Run FMEDA analysis with real-time progress
  - **Results**: View and export analysis results

### Settings
- Current tier information and features
- Tier history (when upgrades occurred)
- Comparison of all available tiers

## Tier System

The frontend adapts to three product tiers:

### Tier 1: Core Product
- Basic FMEDA analysis
- Safety goals configuration
- AI-generated failure analysis (cause and effect)
- Mechanisms optional (not used in analysis)

### Tier 2: Residual Analysis
- All Tier 1 features
- Safety mechanism management (1-5 required)
- AI-powered mechanism selection
- Coverage assessment and residual FIT calculation

### Tier 3: Latent Analysis
- All Tier 2 features
- Latent fault analysis
- Latent mechanism selection
- Complete safety metrics (SPFM + LFM)

## API Integration

The frontend communicates with the FastAPI backend through:

- **REST API**: Standard CRUD operations
- **WebSocket**: Real-time processing updates
- **File Upload**: Multipart form data for netlist files
- **File Download**: Binary blob for Excel exports

## Environment Variables

Create a `.env` file in the frontend directory (optional):

```bash
# API base URL (default: proxied to localhost:8000)
VITE_API_URL=http://localhost:8000/api/v1
```

## Development Notes

### API Proxy
The Vite dev server proxies `/api` requests to `http://localhost:8000` automatically. No CORS configuration needed during development.

### WebSocket Connection
WebSocket connections use the same host as the frontend with protocol upgrade (`ws://` or `wss://`).

### Styling
Uses Mantine v8.3.0 components with custom theme. Styles are imported from Mantine CSS files.

## Troubleshooting

### API Connection Issues
- Ensure backend is running on `http://localhost:8000`
- Check browser console for CORS errors
- Verify proxy configuration in `vite.config.js`

### WebSocket Not Connecting
- Check WebSocket URL construction in processing panel
- Verify backend WebSocket endpoint is accessible
- Check browser console for connection errors

### Build Failures
- Clear `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Clear Vite cache: `rm -rf .vite`
- Check Node.js version (18+ required)

## Contributing

This frontend is part of the FMEDA Automation Tool project. Follow these guidelines:

1. Use functional components with hooks
2. Follow Mantine component conventions
3. Add comments for complex logic
4. Test tier-specific behavior at all three tiers
5. Ensure responsive design works on mobile

## License

Copyright (c) 2025 SafeLink Innovations