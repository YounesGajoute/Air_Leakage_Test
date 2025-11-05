# Frontend Setup Guide

## Prerequisites

- Node.js 18+ and npm
- Git

## Installation

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Create environment file:**
   ```bash
   cp .env.example .env
   ```

4. **Configure environment variables:**
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   VITE_WS_BASE_URL=ws://localhost:8000
   ```

## Development

Start development server:
```bash
npm run dev
```

The application will be available at `http://localhost:5173`

## Building for Production

```bash
npm run build
```

Output will be in `dist/` directory.

## Type Checking

```bash
npm run type-check
```

## Linting

```bash
npm run lint
```

## Project Structure

See [ARCHITECTURE.md](./ARCHITECTURE.md) for detailed structure.

