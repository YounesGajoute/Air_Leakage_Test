# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    React Frontend                             │
│  - React 18 + TypeScript                                     │
│  - Vite Build System                                          │
│  - TailwindCSS Styling                                        │
│  - Radix UI Components                                        │
└───────────────────────┬───────────────────────────────────────┘
                        │
                        │ HTTP REST + WebSocket
                        │
┌───────────────────────▼───────────────────────────────────────┐
│                    FastAPI Backend                             │
│  - REST API Endpoints                                         │
│  - WebSocket Server                                           │
│  - Business Logic                                              │
└───────────────────────┬───────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│   Hardware   │ │  Database   │ │   Core      │
│   Modules    │ │   Modules   │ │   Modules   │
│              │ │             │ │             │
│ - GPIO       │ │ - UnifiedDB │ │ - TestMgr  │
│ - Pressure   │ │ - Counter   │ │ - Counter  │
│ - Valves     │ │ - Results   │ │ - Quality  │
│ - Physical   │ │ - Reference │ │ - Roles    │
│ - Printer    │ │             │ │             │
└──────────────┘ └─────────────┘ └─────────────┘
```

## Frontend Architecture

### Component Structure

```
src/
├── components/
│   ├── ui/              # Reusable UI components
│   ├── main/             # Main testing interface
│   ├── reference/        # Reference management
│   ├── calibration/      # Calibration interface
│   ├── settings/         # Settings interface
│   ├── auth/            # Authentication
│   ├── history/         # Test history
│   └── diagnostics/     # Diagnostics
├── services/            # API and service clients
├── hooks/               # React hooks
├── types/               # TypeScript type definitions
├── utils/               # Utility functions
└── styles/              # Global styles
```

### State Management

- **React Context** for global state (auth, test status)
- **Custom Hooks** for domain logic
- **Local State** for component-specific state

### Communication

- **REST API** for CRUD operations
- **WebSocket** for real-time updates

## Backend Architecture

See [BACKEND_API_DOCUMENTATION.md](../BACKEND_API_DOCUMENTATION.md) for detailed backend architecture.

