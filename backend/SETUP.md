# MongoDB Integration Setup Guide

## Overview

This project now uses a **hybrid database architecture** for optimal performance and flexibility:

- **PostgreSQL** (Layer 1 & 3): Circuit data, projects, FMEDA results
- **MongoDB** (Layer 2): MIL-HDBK-217F calculation formulas and component parameters

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Layer 1: Universal Circuit              │
│                         (PostgreSQL)                        │
│  Projects, Components, Nodes, Parameters                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│              Layer 2: Reliability Calculation               │
│                         (MongoDB)                           │
│  • mil217f_styles (44+ component styles)                    │
│  • mil217f_component_calculations (per-component state)     │
│  • mil217f_project_config (project-level settings)          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                 Layer 3: FMEDA Analysis                     │
│                      (PostgreSQL)                           │
│  FMEDA Rows, Safety Goals, Safety Mechanisms                │
└─────────────────────────────────────────────────────────────┘
```

## Installation Steps

### 1. Install MongoDB

#### macOS
```bash
brew tap mongodb/brew
brew install mongodb-community@7.0
brew services start mongodb-community@7.0
```

#### Linux (Ubuntu/Debian)
```bash
# Import MongoDB GPG key
curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | \
   sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg \
   --dearmor

# Add MongoDB repository
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list

# Install MongoDB
sudo apt-get update
sudo apt-get install -y mongodb-org

# Start MongoDB
sudo systemctl start mongod
sudo systemctl enable mongod
```

#### Windows
Download from: https://www.mongodb.com/try/download/community

#### Using Docker
```bash
docker-compose up mongodb
```

### 2. Install Python Dependencies

```bash
cd backend
pip install motor==3.6.0 pymongo==4.10.1 sympy==1.13.3
# Or install all dependencies
pip install -r requirements.txt
```

### 3. Configure Environment

Copy the example environment file and update MongoDB settings:

```bash
cp .env.example .env
```

Edit `.env`:
```bash
# MongoDB Configuration
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=fmeda_mil217f
```

### 4. Verify Installation

Start the API server:
```bash
cd backend
python main.py
```

Check health endpoints:
```bash
# Basic health check
curl http://localhost:8000/api/health

# Detailed readiness check (includes MongoDB)
curl http://localhost:8000/api/health/ready

# Database details (development only)
curl http://localhost:8000/api/health/databases
```

Expected response from `/api/health/ready`:
```json
{
  "status": "ready",
  "checks": {
    "postgresql": true,
    "mongodb": true,
    "storage": true,
    "llm": true
  },
  "databases": {
    "postgresql": {
      "connected": true,
      "purpose": "Layer 1 (Circuit Data) & Layer 3 (FMEDA Results)"
    },
    "mongodb": {
      "connected": true,
      "purpose": "Layer 2 (MIL-HDBK-217F Calculation Data)",
      "database": "fmeda_mil217f"
    }
  }
}
```

## MongoDB Collections

The system uses three MongoDB collections:

### 1. `mil217f_styles`
Reference data for 44+ component styles. Defines:
- Required user inputs
- Calculation pipeline (step-by-step formulas)
- Lookup tables for π factors
- Environment support

**Example document:**
```javascript
{
  "style_code": "RCR",
  "component_type": "resistor",
  "section": "9.1",
  "description": "Fixed, Composition (Insulated)",
  "required_user_inputs": [...],
  "calculation_pipeline": [
    {
      "step": 1,
      "type": "equation",
      "formula": "P_op / P_rated",
      "output": "S"
    },
    // ... more steps
  ]
}
```

### 2. `mil217f_component_calculations`
Current calculation state per component (no timestamps):
```javascript
{
  "component_id": "uuid-from-postgresql",
  "style_code": "RCR",
  "user_inputs": {
    "operating_temperature": 50,
    "operating_power": 0.1,
    "rated_power": 0.25
  },
  "calculated_values": {
    "power_stress_ratio": 0.4,
    "lambda_b": 0.0012,
    "pi_R": 1.0,
    "pi_Q": 0.3,
    "pi_E": 1.0
  },
  "fit_results": {
    "calculated_fit": 0.00036,
    "manual_fit": null,
    "active_fit": 0.00036,
    "source": "calculated"
  }
}
```

### 3. `mil217f_project_config`
Project-level configuration:
```javascript
{
  "project_id": "uuid-from-postgresql",
  "environmental_factor_id": "uuid",
  "default_quality": "Lower",
  "created_at": ISODate("2025-10-17T14:30:00Z")
}
```

## Accessing MongoDB

### Via MongoDB Compass (GUI)
1. Download: https://www.mongodb.com/try/download/compass
2. Connect: `mongodb://localhost:27017`
3. Database: `fmeda_mil217f`

### Via Mongo Express (Web UI - Docker)
```bash
docker-compose --profile development up mongo-express
```
Access: http://localhost:8081
- Username: `admin`
- Password: `admin123`

### Via mongosh (CLI)
```bash
mongosh
use fmeda_mil217f
db.mil217f_styles.find().pretty()
```

## Data Synchronization

**Key Principle:** PostgreSQL `component.id` (UUID) is the primary key.

### Component Lifecycle

1. **CREATE**: PostgreSQL first, then MongoDB
2. **UPDATE**: Both databases updated
3. **DELETE**: PostgreSQL first, MongoDB cleanup
4. **READ**: Join data from both sources

### Consistency Rules

- PostgreSQL is **always** source of truth for component existence
- MongoDB **cannot** have calculations for non-existent components
- FIT rate in PostgreSQL **always** matches `active_fit` in MongoDB
- Orphaned MongoDB documents cleaned up by background job

## Development Workflow

### Reset Databases
```bash
# In main.py, set:
# settings.environment = "development"

# Then run:
python main.py
```

This will:
1. Drop and recreate PostgreSQL schema
2. Create PostgreSQL tables
3. Drop MongoDB database (optional - comment out if needed)
4. Create MongoDB indexes
5. Seed initial data

### Query Examples

**Get component with calculation:**
```python
from infrastructure.database.common.connection import get_db
from infrastructure.database.common.mongo_connection import get_mongo_db_sync

# Get component from PostgreSQL
component = db.query(Component).get(component_id)

# Get calculation from MongoDB
mongo_db = get_mongo_db_sync()
calculation = mongo_db.mil217f_component_calculations.find_one({
    'component_id': str(component.id)
})

# Combine
result = {**component.__dict__, 'calculation': calculation}
```

## Troubleshooting

### MongoDB Connection Failed
```
Error: MongoDB connection check failed
```

**Solutions:**
1. Verify MongoDB is running: `brew services list` (macOS) or `sudo systemctl status mongod` (Linux)
2. Check connection string in `.env`
3. Try connecting with mongosh: `mongosh mongodb://localhost:27017`

### Collection Not Found
```
Error: Collection 'mil217f_styles' does not exist
```

**Solution:** Run in development mode to seed data:
```python
# Set in .env
ENVIRONMENT=development
```

### Slow Queries
```
Warning: MongoDB query taking too long
```

**Solution:** Ensure indexes are created:
```python
from infrastructure.database.common.mongo_connection import mongo_manager
mongo_manager.create_indexes_sync()
```

## Next Steps

Now that MongoDB is set up, we can proceed to:

1. ✅ MongoDB integration complete
2. 🔲 Build SymPy calculator (next step)
3. 🔲 Populate MongoDB with 44+ component styles
4. 🔲 Update calculation engine to use MongoDB
5. 🔲 Build dynamic UI form generation

See [PHASE1_PLAN.md](PHASE1_PLAN.md) for detailed roadmap.