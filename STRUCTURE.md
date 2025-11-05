# Project Structure

## Directory Tree

```
Air_Leakage_Test/
├── README.md                          # Project overview
├── STRUCTURE.md                       # This file
├── .gitignore                         # Git ignore rules
│
├── frontend/                          # React Frontend Application
│   ├── package.json                   # NPM dependencies
│   ├── vite.config.ts                # Vite configuration
│   ├── tsconfig.json                  # TypeScript config
│   ├── tsconfig.node.json             # TypeScript node config
│   ├── tailwind.config.js             # TailwindCSS config
│   ├── postcss.config.js              # PostCSS config
│   ├── .eslintrc.cjs                  # ESLint config
│   ├── .gitignore                     # Frontend git ignore
│   ├── .env.example                   # Environment variables template
│   ├── index.html                     # HTML entry point
│   │
│   └── src/
│       ├── main.tsx                   # React entry point
│       ├── App.tsx                    # Root component with routing
│       ├── App.css                    # Global app styles
│       │
│       ├── components/                # React components
│       │   ├── ui/                    # Reusable UI components
│       │   │   └── Header.tsx        # Navigation header
│       │   │
│       │   ├── auth/                  # Authentication components
│       │   │   └── LoginView.tsx     # Login screen
│       │   │
│       │   ├── main/                  # Main testing interface
│       │   │   └── MainView.tsx      # Main view (placeholder)
│       │   │
│       │   ├── reference/             # Reference management
│       │   │   └── ReferenceManagementView.tsx
│       │   │
│       │   ├── calibration/           # Calibration interface
│       │   │   └── CalibrationView.tsx
│       │   │
│       │   ├── settings/               # Settings interface
│       │   │   └── SettingsView.tsx
│       │   │
│       │   ├── history/                # Test history
│       │   │   └── HistoryView.tsx
│       │   │
│       │   └── diagnostics/            # Diagnostics view
│       │       └── DiagnosticsView.tsx
│       │
│       ├── services/                   # API and service clients
│       │   ├── api.ts                 # REST API client
│       │   └── websocket.ts           # WebSocket client
│       │
│       ├── hooks/                      # React hooks
│       │   └── useAuth.ts             # Authentication hook
│       │
│       ├── types/                      # TypeScript type definitions
│       │   ├── index.ts               # Type exports
│       │   ├── auth.types.ts          # Auth types
│       │   ├── barcode.types.ts       # Barcode types
│       │   ├── counter.types.ts        # Counter types
│       │   ├── test.types.ts          # Test types
│       │   ├── history.types.ts       # History types
│       │   ├── reference.types.ts     # Reference types
│       │   └── motor.types.ts         # Motor types
│       │
│       ├── config/                     # Configuration
│       │   └── constants.ts           # App constants
│       │
│       ├── styles/                      # Global styles
│       │   └── index.css              # TailwindCSS styles
│       │
│       ├── utils/                       # Utility functions
│       │   └── (to be created)
│       │
│       └── assets/                      # Static assets
│           └── (to be created)
│
├── backend/                            # FastAPI Backend (structure)
│   ├── api/                            # API routes
│   │   ├── routes/                    # Route handlers
│   │   └── middleware/                 # Middleware
│   ├── core/                           # Core business logic
│   ├── hardware/                       # Hardware interfaces
│   ├── database/                       # Database modules
│   └── config/                         # Configuration
│
├── docs/                               # Documentation
│   ├── ARCHITECTURE.md                 # System architecture
│   ├── FRONTEND_SETUP.md              # Frontend setup guide
│   └── DEPLOYMENT.md                  # Deployment guide
│
└── scripts/                            # Utility scripts
    └── setup-dev.sh                    # Development setup script
```

## Component Structure

### Frontend Components (To Be Implemented)

**Main Components:**
- `MainView.tsx` - Main testing interface with:
  - Test mode selector
  - Barcode scanner
  - Counter status display
  - Multi-chamber pressure gauges
  - Test controls
  - Quality override dialog

**Supporting Components:**
- `BarcodeScanner.tsx` - Barcode input component
- `CounterStatus.tsx` - Counter status display
- `QualityOverrideDialog.tsx` - Quality override authorization
- `TestModeSelector.tsx` - Test mode selection
- `ChamberGauges.tsx` - Multi-chamber pressure gauges
- `MotorControl.tsx` - Motor control interface
- `MotorPositionDisplay.tsx` - Motor position display
- `ExportDialog.tsx` - Export dialog

**UI Components:**
- `button.tsx` - Button component
- `card.tsx` - Card component
- `dialog.tsx` - Dialog component
- `table.tsx` - Table component
- `input.tsx` - Input component

## Services (To Be Implemented)

- `auth.ts` - Authentication service
- `barcode.ts` - Barcode service
- `counter.ts` - Counter service
- `history.ts` - History service
- `export.ts` - Export service
- `motor.ts` - Motor control service

## Hooks (To Be Implemented)

- `useBarcode.ts` - Barcode hook
- `useCounter.ts` - Counter hook
- `useHistory.ts` - History hook
- `useTestModes.ts` - Test modes hook
- `useReferences.ts` - Reference management
- `useWebSocket.ts` - WebSocket hook (enhance)
- `useTestStatus.ts` - Test status hook
- `useMotor.ts` - Motor control hook

## Configuration Files

- `package.json` - NPM dependencies and scripts
- `vite.config.ts` - Vite build configuration
- `tsconfig.json` - TypeScript compiler options
- `tailwind.config.js` - TailwindCSS styling configuration
- `.env.example` - Environment variables template

## Next Steps

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your API URLs
   ```

3. **Start development:**
   ```bash
   npm run dev
   ```

4. **Begin implementation:**
   - Start with authentication integration
   - Implement main view components
   - Add barcode scanning
   - Add counter validation
   - Integrate WebSocket for real-time updates

## Notes

- All view components are placeholders and need full implementation
- Services and hooks are structured but need implementation
- Backend structure is outlined but backend should be in separate repository or location
- See `docs/` directory for detailed documentation

