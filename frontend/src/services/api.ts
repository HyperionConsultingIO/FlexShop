/**
 * API service for communicating with the backend.
 */

import type {
  CreateSimulationRequest,
  ScheduleProductsRequest,
  SimulationSnapshot,
  GanttItem,
  Strategy,
  LearningConfig,
  SimulationStatistics,
  Product,
  Machine,
  Job,
} from '../types';

const API_BASE = '/api';

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }));
    throw new ApiError(response.status, error.detail || 'API request failed');
  }
  return response.json();
}

// Simulation endpoints
export const simulationApi = {
  async create(request: CreateSimulationRequest): Promise<{ id: string; name: string; state: string }> {
    const response = await fetch(`${API_BASE}/simulation/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });
    return handleResponse(response);
  },

  async get(simulationId: string): Promise<SimulationSnapshot> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}`);
    return handleResponse(response);
  },

  async list(): Promise<{ simulations: Array<{ id: string; name: string; state: string; current_time: number }> }> {
    const response = await fetch(`${API_BASE}/simulation`);
    return handleResponse(response);
  },

  async scheduleProducts(simulationId: string, request: ScheduleProductsRequest): Promise<{ status: string; products_scheduled: number }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/schedule`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });
    return handleResponse(response);
  },

  async start(simulationId: string, maxTime?: number): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ max_time: maxTime }),
    });
    return handleResponse(response);
  },

  async pause(simulationId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/pause`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async resume(simulationId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/resume`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async stop(simulationId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/stop`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async step(simulationId: string): Promise<{ status: string; event?: unknown; current_time: number }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/step`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async reset(simulationId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/reset`, {
      method: 'POST',
    });
    return handleResponse(response);
  },

  async delete(simulationId: string): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}`, {
      method: 'DELETE',
    });
    return handleResponse(response);
  },

  async getGantt(simulationId: string): Promise<{ gantt_data: GanttItem[] }> {
    const response = await fetch(`${API_BASE}/simulation/${simulationId}/gantt`);
    return handleResponse(response);
  },
};

// Configuration endpoints
export const configurationApi = {
  async getStrategies(): Promise<{ product_strategies: Strategy[]; machine_strategies: Strategy[] }> {
    const response = await fetch(`${API_BASE}/configuration/strategies`);
    return handleResponse(response);
  },

  async configureMachines(simulationId: string, machines: Array<{ name: string; capabilities?: number[] }>): Promise<{ status: string; machines_count: number }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/machines`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(machines),
    });
    return handleResponse(response);
  },

  async getMachines(simulationId: string): Promise<{ machines: Machine[] }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/machines`);
    return handleResponse(response);
  },

  async configureJobs(simulationId: string, jobs: Array<{ id: number; name: string; tasks: Array<{ operation_type: number; processing_times: Record<string, number> }> }>): Promise<{ status: string; jobs_count: number }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/jobs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(jobs),
    });
    return handleResponse(response);
  },

  async getJobs(simulationId: string): Promise<{ jobs: Job[] }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/jobs`);
    return handleResponse(response);
  },

  async configureLearning(simulationId: string, config: LearningConfig): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/learning`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config),
    });
    return handleResponse(response);
  },

  async getLearning(simulationId: string): Promise<LearningConfig> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/learning`);
    return handleResponse(response);
  },

  async triggerBreakdown(simulationId: string, machineId: number, repairTime: number = 10): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE}/configuration/${simulationId}/perturbations/breakdown?machine_id=${machineId}&repair_time=${repairTime}`, {
      method: 'POST',
    });
    return handleResponse(response);
  },
};

// Statistics endpoints
export const statisticsApi = {
  async getSummary(simulationId: string): Promise<{ summary: SimulationStatistics['summary'] }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/summary`);
    return handleResponse(response);
  },

  async getProducts(simulationId: string): Promise<{ products: Product[] }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/products`);
    return handleResponse(response);
  },

  async getMachines(simulationId: string): Promise<{ machines: Machine[] }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/machines`);
    return handleResponse(response);
  },

  async getStrategies(simulationId: string): Promise<{ product_strategies: Record<string, unknown>; machine_strategies: Record<string, unknown> }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/strategies`);
    return handleResponse(response);
  },

  async getLearning(simulationId: string): Promise<{ enabled: boolean; learning_updates: number; weight_history: Array<Record<string, number>> }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/learning`);
    return handleResponse(response);
  },

  async getTimeline(simulationId: string, start?: number, end?: number): Promise<{ timeline: GanttItem[] }> {
    const params = new URLSearchParams();
    if (start !== undefined) params.set('start', start.toString());
    if (end !== undefined) params.set('end', end.toString());
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/timeline?${params}`);
    return handleResponse(response);
  },

  async getSnapshots(simulationId: string, limit: number = 100): Promise<{ snapshots: Array<Record<string, number>> }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/snapshots?limit=${limit}`);
    return handleResponse(response);
  },

  async getLearningCurve(simulationId: string): Promise<{ time_points: number[]; metrics: Record<string, number[]>; strategy_weights: Array<Record<string, number>> }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/learning-curve`);
    return handleResponse(response);
  },

  async getStrategyComparison(simulationId: string): Promise<{ product_strategies: Record<string, unknown>; machine_strategies: Record<string, unknown> }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/strategy-comparison`);
    return handleResponse(response);
  },

  async getEvents(simulationId: string, limit: number = 100, offset: number = 0): Promise<{ events: Array<Record<string, unknown>>; total_events: number }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/events?limit=${limit}&offset=${offset}`);
    return handleResponse(response);
  },

  async export(simulationId: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/export`);
    return handleResponse(response);
  },

  async getInsights(simulationId: string): Promise<{
    simulation_id: string;
    insights: Array<{
      category: string;
      title: string;
      description: string;
      level: 'info' | 'warning' | 'critical' | 'success';
      metric_value?: number;
    }>
  }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/insights`);
    return handleResponse(response);
  },

  async getRecommendations(simulationId: string): Promise<{
    simulation_id: string;
    recommendations: Array<{
      title: string;
      description: string;
      action: string;
      priority: 'high' | 'medium' | 'low';
      category: string;
      expected_impact: string;
    }>
  }> {
    const response = await fetch(`${API_BASE}/statistics/${simulationId}/recommendations`);
    return handleResponse(response);
  },
};

// General API info
export const generalApi = {
  async getInfo(): Promise<{ version: string; strategies: { product: string[]; machine: string[] } }> {
    const response = await fetch(`${API_BASE}/info`);
    return handleResponse(response);
  },

  async healthCheck(): Promise<{ status: string; active_simulations: number }> {
    const response = await fetch('/health');
    return handleResponse(response);
  },
};

export { ApiError };
