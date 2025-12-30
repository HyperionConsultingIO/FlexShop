/**
 * Zustand store for simulation state management.
 */

import { create } from 'zustand';
import type {
  SimulationState,
  SimulationMode,
  Machine,
  Product,
  Job,
  GanttItem,
  SimulationStatistics,
  LearningConfig,
  Strategy,
} from '../types';

interface SimulationStore {
  // Simulation identity
  simulationId: string | null;
  simulationName: string;

  // State
  state: SimulationState;
  currentTime: number;
  isConnected: boolean;

  // Configuration
  mode: SimulationMode;
  learningConfig: LearningConfig;

  // Entities
  machines: Machine[];
  products: Product[];
  jobs: Job[];

  // Statistics
  statistics: SimulationStatistics | null;
  ganttData: GanttItem[];

  // Available strategies
  productStrategies: Strategy[];
  machineStrategies: Strategy[];

  // Events
  recentEvents: Array<{ time: number; type: string; data: Record<string, unknown> }>;

  // Actions
  setSimulation: (id: string, name: string) => void;
  clearSimulation: () => void;
  setState: (state: SimulationState) => void;
  setCurrentTime: (time: number) => void;
  setIsConnected: (connected: boolean) => void;
  setMode: (mode: SimulationMode) => void;
  setLearningConfig: (config: LearningConfig) => void;
  setMachines: (machines: Machine[]) => void;
  setProducts: (products: Product[]) => void;
  setJobs: (jobs: Job[]) => void;
  setStatistics: (stats: SimulationStatistics) => void;
  setGanttData: (data: GanttItem[]) => void;
  setStrategies: (product: Strategy[], machine: Strategy[]) => void;
  addEvent: (event: { time: number; type: string; data: Record<string, unknown> }) => void;
  clearEvents: () => void;

  // Full state update (from WebSocket)
  updateFromSnapshot: (snapshot: {
    state: SimulationState;
    time: number;
    workshop: {
      machines: Machine[];
      products: { active: Product[] };
    };
    statistics: SimulationStatistics;
  }) => void;
}

const defaultLearningConfig: LearningConfig = {
  enabled: true,
  forgetting_factor: 0.9,
  performance_threshold: 0.7,
  reinforcement_signal: 0.1,
  mutation_rate: 0.05,
};

export const useSimulationStore = create<SimulationStore>((set) => ({
  // Initial state
  simulationId: null,
  simulationName: 'New Simulation',
  state: 'IDLE',
  currentTime: 0,
  isConnected: false,
  mode: 'fast',
  learningConfig: defaultLearningConfig,
  machines: [],
  products: [],
  jobs: [],
  statistics: null,
  ganttData: [],
  productStrategies: [],
  machineStrategies: [],
  recentEvents: [],

  // Actions
  setSimulation: (id, name) => set({ simulationId: id, simulationName: name }),

  clearSimulation: () => set({
    simulationId: null,
    simulationName: 'New Simulation',
    state: 'IDLE',
    currentTime: 0,
    machines: [],
    products: [],
    statistics: null,
    ganttData: [],
    recentEvents: [],
  }),

  setState: (state) => set({ state }),
  setCurrentTime: (time) => set({ currentTime: time }),
  setIsConnected: (connected) => set({ isConnected: connected }),
  setMode: (mode) => set({ mode }),
  setLearningConfig: (config) => set({ learningConfig: config }),
  setMachines: (machines) => set({ machines }),
  setProducts: (products) => set({ products }),
  setJobs: (jobs) => set({ jobs }),
  setStatistics: (stats) => set({ statistics: stats }),
  setGanttData: (data) => set({ ganttData: data }),

  setStrategies: (product, machine) => set({
    productStrategies: product,
    machineStrategies: machine,
  }),

  addEvent: (event) => set((state) => ({
    recentEvents: [...state.recentEvents.slice(-99), event],
  })),

  clearEvents: () => set({ recentEvents: [] }),

  updateFromSnapshot: (snapshot) => set({
    state: snapshot.state,
    currentTime: snapshot.time,
    machines: snapshot.workshop.machines,
    products: snapshot.workshop.products.active,
    statistics: snapshot.statistics,
  }),
}));
