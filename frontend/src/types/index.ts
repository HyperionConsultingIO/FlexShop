/**
 * TypeScript type definitions for the Job Shop Scheduling System.
 */

// Simulation state
export type SimulationState =
  | 'IDLE'
  | 'RUNNING'
  | 'PAUSED'
  | 'COMPLETED'
  | 'ERROR';

export type SimulationMode = 'fast' | 'real_time' | 'step';

export type ProductEntryMode = 'one_by_one' | 'batch' | 'constant' | 'random';

// Machine types
export type MachineStatus = 'idle' | 'busy' | 'down';

export interface Machine {
  id: number;
  name: string;
  capabilities: number[];
  status: MachineStatus;
  queue_length: number;
  current_task: number | null;
  statistics: MachineStatistics;
  strategy_weights: Record<string, number>;
}

export interface MachineStatistics {
  utilization: number;
  total_processing_time: number;
  total_idle_time: number;
  total_down_time: number;
  tasks_completed: number;
  breakdowns: number;
}

// Task and Job types
export type TaskStatus = 'pending' | 'in_queue' | 'processing' | 'completed';

export interface Task {
  id: number;
  job_id: number;
  operation_index: number;
  operation_type: number;
  compatible_machines: number[];
  processing_times: Record<number, number>;
  status: TaskStatus;
  assigned_machine: number | null;
  start_time: number | null;
  end_time: number | null;
  arrival_time: number | null;
}

export interface Job {
  id: number;
  name: string;
  tasks: Task[];
}

// Product types
export type ProductStatus = 'pending' | 'active' | 'waiting' | 'completed';

export interface Product {
  id: number;
  job_id: number;
  status: ProductStatus;
  current_task_index: number;
  entry_time: number | null;
  exit_time: number | null;
  due_date: number | null;
  flow_time: number | null;
  tardiness: number;
  strategy_weights: Record<string, number>;
  statistics: ProductStatistics;
}

export interface ProductStatistics {
  total_processing_time: number;
  total_queue_time: number;
  machines_visited: number[];
  decisions_made: number;
}

// Learning configuration
export interface LearningConfig {
  enabled: boolean;
  forgetting_factor: number;
  performance_threshold: number;
  reinforcement_signal: number;
  mutation_rate: number;
}

// Statistics types
export interface SimulationStatistics {
  summary: StatisticsSummary;
  machine_utilizations: Record<number, number>;
  product_strategies: Record<string, StrategyStats>;
  machine_strategies: Record<string, StrategyStats>;
  learning_updates: number;
  snapshots: PerformanceSnapshot[];
}

export interface StatisticsSummary {
  total_products_entered: number;
  total_products_completed: number;
  total_tardy_products: number;
  makespan: number;
  avg_flow_time: number;
  std_flow_time: number;
  avg_tardiness: number;
  avg_wait_time: number;
  throughput: number;
  tardiness_rate: number;
  avg_utilization: number;
}

export interface StrategyStats {
  times_selected: number;
  times_successful: number;
  avg_performance: number;
  success_rate: number;
  recent_performance: number[];
}

export interface PerformanceSnapshot {
  time: number;
  makespan: number;
  avg_flow_time: number;
  avg_tardiness: number;
  avg_utilization: number;
  throughput: number;
  products_completed: number;
  tardy_products: number;
}

// Gantt chart types
export interface GanttItem {
  machine_id: number;
  machine_name: string;
  product_id: number;
  task_id: number;
  operation_index: number;
  start: number;
  end: number;
  status: TaskStatus;
}

// Strategy types
export interface Strategy {
  code: string;
  name: string;
  description: string;
}

// Event types
export interface SimulationEvent {
  time: number;
  event_type: string;
  entity_id: number | null;
  data: Record<string, unknown>;
}

// API request/response types
export interface CreateSimulationRequest {
  name: string;
  mode: SimulationMode;
  num_machines?: number;
  machine_names?: string[];
  jobs?: JobConfig[];
  learning?: LearningConfig;
  learning_enabled?: boolean;
  speed_factor?: number;
  snapshot_interval?: number;
}

export interface JobConfig {
  id: number;
  name: string;
  tasks: TaskConfig[];
}

export interface TaskConfig {
  operation_index?: number;
  operation_type: number;
  compatible_machines?: number[];
  processing_times: Record<string, number> | Record<number, number>;
}

export interface ScheduleProductsRequest {
  job_ids: number[];
  entry_mode: ProductEntryMode;
  interval?: number;
  batch_size?: number;
  lambda_param?: number;
}

export interface SimulationSnapshot {
  state: SimulationState;
  time: number;
  clock: {
    current_time: number;
    start_time: number | null;
    end_time: number | null;
    is_paused: boolean;
  };
  workshop: {
    machines: Machine[];
    products: {
      active: Product[];
      pending: number;
      completed: number;
    };
    statistics: Record<string, number>;
  };
  statistics: SimulationStatistics;
  events_pending: number;
  learning: {
    enabled: boolean;
    updates: number;
    learner_stats: {
      total_updates: number;
      reinforcements: number;
      penalizations: number;
      reinforcement_rate: number;
    };
  };
}

// WebSocket message types
export interface WSMessage {
  type: 'state_update' | 'event' | 'state_change' | 'statistics_update' | 'gantt_update' | 'command_response' | 'error';
  data?: unknown;
  message?: string;
}

export interface WSCommand {
  command: 'pause' | 'resume' | 'step' | 'get_state' | 'get_gantt' | 'get_statistics';
}
