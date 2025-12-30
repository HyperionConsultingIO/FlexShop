# Frontend - Job Shop Scheduling System

React frontend with TypeScript for the flexible job shop scheduling system.

## Setup

### Prerequisites

- Node.js 18 or higher
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── main.tsx                # Application entry point
│   ├── App.tsx                 # Main app with routing
│   ├── index.css               # Global styles
│   │
│   ├── pages/                  # Application pages
│   │   ├── Dashboard.tsx       # Overview dashboard
│   │   ├── Configuration.tsx   # Simulation setup
│   │   ├── Simulation.tsx      # Live simulation view
│   │   ├── Statistics.tsx      # Analytics & charts
│   │   └── Journal.tsx         # Event log
│   │
│   ├── components/             # Reusable components
│   │   ├── Layout/
│   │   ├── Simulation/
│   │   └── Statistics/
│   │
│   ├── hooks/                  # Custom React hooks
│   │   └── useWebSocket.ts     # WebSocket connection
│   │
│   ├── services/               # API services
│   │   └── api.ts              # REST API client
│   │
│   ├── store/                  # State management
│   │   └── simulationStore.ts  # Zustand store
│   │
│   └── types/                  # TypeScript types
│       └── index.ts
│
├── public/                     # Static assets
├── index.html                  # HTML template
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
└── README.md
```

## Pages

### Dashboard (`/`)

Overview page showing:
- System health status
- Active simulations
- Quick statistics
- Available strategies

### Configuration (`/configuration`)

Setup page for:
- Basic simulation settings (name, mode, machines)
- Job type definitions
- Learning parameters (λ, θ, σ, μ)
- Product scheduling

### Simulation (`/simulation`)

Live simulation view with:
- Start/Pause/Stop/Step controls
- Machine status panel
- Product tracker
- Real-time Gantt chart
- Quick statistics

### Statistics (`/statistics`)

Analytics page showing:
- Performance summary cards
- Learning curves (line charts)
- Strategy usage (bar charts)
- Strategy performance (pie charts)
- Detailed metrics table

### Journal (`/journal`)

Event log with:
- Live events feed
- Historical event log
- Pagination
- Event type filtering
- Expandable details

## State Management

Using Zustand for global state:

```typescript
interface SimulationState {
  // Connection
  simulationId: string | null;
  simulationName: string;
  isConnected: boolean;

  // State
  state: 'IDLE' | 'RUNNING' | 'PAUSED' | 'COMPLETED';
  currentTime: number;

  // Data
  machines: Machine[];
  products: Product[];
  statistics: Statistics | null;

  // Events
  recentEvents: Event[];

  // Learning
  learningConfig: LearningConfig;

  // Strategies
  productStrategies: Strategy[];
  machineStrategies: Strategy[];
}
```

## API Client

The API client provides typed methods for all endpoints:

```typescript
// Simulation control
simulationApi.create(config)
simulationApi.get(id)
simulationApi.start(id)
simulationApi.pause(id)
simulationApi.stop(id)
simulationApi.step(id)

// Configuration
configurationApi.getStrategies()
configurationApi.updateLearning(id, params)

// Statistics
statisticsApi.getSummary(id)
statisticsApi.getMachineStats(id)
statisticsApi.getLearningCurve(id)
statisticsApi.getEvents(id, limit, offset)
```

## WebSocket

Real-time updates via WebSocket:

```typescript
const { isConnected, sendCommand } = useWebSocket({
  simulationId,
  onStateUpdate: (snapshot) => { /* handle update */ },
  onStateChange: (state) => { /* handle state change */ },
  onError: (error) => { /* handle error */ },
});

// Send commands
sendCommand('pause');
sendCommand('resume');
```

## Components

### UI Components

Built with Tailwind CSS:
- `StatCard` - Metric display card
- `Section` - Collapsible section
- `Input` / `Select` / `Toggle` / `Slider` - Form controls
- `ControlButton` - Simulation controls

### Charts

Using Recharts:
- `LineChart` - Learning curves
- `BarChart` - Strategy usage
- `PieChart` - Strategy distribution

### Simulation Components

- `MachineCard` - Machine status display
- `ProductCard` - Product progress display
- `GanttChart` - Task timeline
- `EventRow` - Event log entry

## Styling

Using Tailwind CSS with custom configuration:

```js
// tailwind.config.js
module.exports = {
  content: ['./src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        gray: {
          900: '#111827',
          800: '#1f2937',
          700: '#374151',
        },
      },
    },
  },
};
```

## TypeScript Types

Key interfaces:

```typescript
interface Machine {
  id: number;
  name: string;
  status: 'idle' | 'busy' | 'down';
  queue_length: number;
  current_task: Task | null;
  statistics: MachineStatistics;
}

interface Product {
  id: number;
  job_id: number;
  status: 'pending' | 'active' | 'waiting' | 'completed';
  current_task_index: number;
  entry_time: number;
  exit_time: number | null;
}

interface Task {
  id: number;
  job_id: number;
  operation_index: number;
  compatible_machines: number[];
  processing_times: Record<number, number>;
  status: 'pending' | 'in_queue' | 'processing' | 'completed';
}
```

## Development

### Available Scripts

```bash
# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Run tests
npm run test

# Lint code
npm run lint

# Type check
npm run typecheck
```

### Environment Variables

Create `.env` file:

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

### Proxy Configuration

Development proxy in `vite.config.ts`:

```typescript
export default defineConfig({
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true,
      },
    },
  },
});
```

## Dependencies

Core:
- React 18.2.0
- TypeScript 5.3.3
- React Router 6.21.3

State Management:
- Zustand 4.4.7

UI:
- Tailwind CSS 3.4.1
- Lucide React 0.303.0 (icons)

Charts:
- Recharts 2.10.4

Build:
- Vite 5.0.8

## Browser Support

- Chrome 90+
- Firefox 90+
- Safari 14+
- Edge 90+
