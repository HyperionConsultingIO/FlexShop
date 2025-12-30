import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Server,
  Package,
  Brain,
  Play,
  Plus,
  Trash2,
  Settings,
} from 'lucide-react';
import { simulationApi, configurationApi } from '../services/api';
import { useSimulationStore } from '../store/simulationStore';
import type { SimulationMode, ProductEntryMode, JobConfig } from '../types';

export default function Configuration() {
  const navigate = useNavigate();
  const {
    setSimulation,
    setMachines,
    setJobs,
    setLearningConfig,
    learningConfig,
    productStrategies,
    machineStrategies,
  } = useSimulationStore();

  // Form state
  const [name, setName] = useState('My Simulation');
  const [mode, setMode] = useState<SimulationMode>('fast');
  const [numMachines, setNumMachines] = useState(5);
  const [machineNames, setMachineNames] = useState<string[]>([]);

  // Learning config
  const [learningEnabled, setLearningEnabled] = useState(true);
  const [forgettingFactor, setForgettingFactor] = useState(0.9);
  const [performanceThreshold, setPerformanceThreshold] = useState(0.7);
  const [reinforcementSignal, setReinforcementSignal] = useState(0.1);
  const [mutationRate, setMutationRate] = useState(0.05);

  // Jobs
  const [jobs, setJobsState] = useState<JobConfig[]>([
    {
      id: 1,
      name: 'Job Type A',
      tasks: [
        { operation_index: 0, operation_type: 1, compatible_machines: [1, 2], processing_times: { 1: 10, 2: 12 } },
        { operation_index: 1, operation_type: 2, compatible_machines: [3, 4], processing_times: { 3: 8, 4: 10 } },
      ],
    },
  ]);

  // Product scheduling
  const [productJobIds, setProductJobIds] = useState<number[]>([1, 1, 1, 1, 1]);
  const [entryMode, setEntryMode] = useState<ProductEntryMode>('one_by_one');
  const [entryInterval, setEntryInterval] = useState(10);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreateSimulation = async () => {
    setLoading(true);
    setError(null);

    try {
      // Create simulation
      const result = await simulationApi.create({
        name,
        mode,
        num_machines: numMachines,
        machine_names: machineNames.length > 0 ? machineNames : undefined,
        jobs,
        learning: {
          enabled: learningEnabled,
          forgetting_factor: forgettingFactor,
          performance_threshold: performanceThreshold,
          reinforcement_signal: reinforcementSignal,
          mutation_rate: mutationRate,
        },
      });

      setSimulation(result.id, result.name);

      // Schedule products
      if (productJobIds.length > 0) {
        await simulationApi.scheduleProducts(result.id, {
          job_ids: productJobIds,
          entry_mode: entryMode,
          interval: entryInterval,
        });
      }

      // Navigate to simulation page
      navigate('/simulation');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create simulation');
    } finally {
      setLoading(false);
    }
  };

  const addJob = () => {
    const newId = Math.max(0, ...jobs.map((j) => j.id)) + 1;
    setJobsState([
      ...jobs,
      {
        id: newId,
        name: `Job Type ${String.fromCharCode(65 + jobs.length)}`,
        tasks: [
          { operation_index: 0, operation_type: 1, compatible_machines: [1], processing_times: { 1: 10 } },
        ],
      },
    ]);
  };

  const removeJob = (id: number) => {
    setJobsState(jobs.filter((j) => j.id !== id));
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">Configuration</h1>
          <p className="text-gray-400">Set up your simulation parameters</p>
        </div>
        <button
          onClick={handleCreateSimulation}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 rounded-lg text-white font-medium transition-colors"
        >
          <Play className="w-4 h-4" />
          {loading ? 'Creating...' : 'Create Simulation'}
        </button>
      </div>

      {error && (
        <div className="p-4 bg-red-500/20 border border-red-500/50 rounded-lg text-red-400">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Basic Settings */}
        <Section icon={Settings} title="Basic Settings">
          <div className="space-y-4">
            <Input
              label="Simulation Name"
              value={name}
              onChange={setName}
            />
            <Select
              label="Mode"
              value={mode}
              onChange={(v) => setMode(v as SimulationMode)}
              options={[
                { value: 'fast', label: 'Fast (As fast as possible)' },
                { value: 'real_time', label: 'Real-time (1x speed)' },
                { value: 'step', label: 'Step (Manual stepping)' },
              ]}
            />
            <Input
              label="Number of Machines"
              type="number"
              value={numMachines}
              onChange={(v) => setNumMachines(Number(v))}
              min={1}
              max={100}
            />
          </div>
        </Section>

        {/* Learning Settings */}
        <Section icon={Brain} title="Learning Settings">
          <div className="space-y-4">
            <Toggle
              label="Enable Learning"
              checked={learningEnabled}
              onChange={setLearningEnabled}
            />
            <Slider
              label="Forgetting Factor (λ)"
              value={forgettingFactor}
              onChange={setForgettingFactor}
              min={0.5}
              max={1}
              step={0.01}
              disabled={!learningEnabled}
            />
            <Slider
              label="Performance Threshold (θ)"
              value={performanceThreshold}
              onChange={setPerformanceThreshold}
              min={0.1}
              max={1}
              step={0.01}
              disabled={!learningEnabled}
            />
            <Slider
              label="Reinforcement Signal (σ)"
              value={reinforcementSignal}
              onChange={setReinforcementSignal}
              min={0.01}
              max={0.5}
              step={0.01}
              disabled={!learningEnabled}
            />
            <Slider
              label="Mutation Rate (μ)"
              value={mutationRate}
              onChange={setMutationRate}
              min={0.01}
              max={0.2}
              step={0.01}
              disabled={!learningEnabled}
            />
          </div>
        </Section>

        {/* Jobs Configuration */}
        <Section icon={Package} title="Job Types" className="lg:col-span-2">
          <div className="space-y-4">
            {jobs.map((job) => (
              <div key={job.id} className="p-4 bg-gray-800 rounded-lg">
                <div className="flex justify-between items-center mb-2">
                  <input
                    type="text"
                    value={job.name}
                    onChange={(e) => {
                      setJobsState(jobs.map((j) =>
                        j.id === job.id ? { ...j, name: e.target.value } : j
                      ));
                    }}
                    className="bg-transparent text-white font-medium border-b border-gray-600 focus:border-blue-500 outline-none"
                  />
                  <button
                    onClick={() => removeJob(job.id)}
                    className="p-1 text-red-400 hover:text-red-300"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <p className="text-gray-400 text-sm">
                  {job.tasks.length} tasks | Machines: {[...new Set(job.tasks.flatMap((t) => t.compatible_machines))].join(', ')}
                </p>
              </div>
            ))}
            <button
              onClick={addJob}
              className="w-full p-3 border-2 border-dashed border-gray-700 rounded-lg text-gray-400 hover:border-blue-500 hover:text-blue-400 transition-colors flex items-center justify-center gap-2"
            >
              <Plus className="w-4 h-4" />
              Add Job Type
            </button>
          </div>
        </Section>

        {/* Product Scheduling */}
        <Section icon={Server} title="Product Scheduling" className="lg:col-span-2">
          <div className="space-y-4">
            <Select
              label="Entry Mode"
              value={entryMode}
              onChange={(v) => setEntryMode(v as ProductEntryMode)}
              options={[
                { value: 'one_by_one', label: 'One by One (All at start)' },
                { value: 'constant', label: 'Constant Interval' },
                { value: 'batch', label: 'Batch Mode' },
                { value: 'random', label: 'Random (Poisson)' },
              ]}
            />
            {entryMode === 'constant' && (
              <Input
                label="Interval"
                type="number"
                value={entryInterval}
                onChange={(v) => setEntryInterval(Number(v))}
                min={1}
              />
            )}
            <div>
              <label className="block text-gray-400 text-sm mb-2">
                Products to Schedule (Job IDs)
              </label>
              <input
                type="text"
                value={productJobIds.join(', ')}
                onChange={(e) => {
                  const ids = e.target.value
                    .split(',')
                    .map((s) => parseInt(s.trim(), 10))
                    .filter((n) => !isNaN(n));
                  setProductJobIds(ids);
                }}
                className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:border-blue-500 outline-none"
                placeholder="1, 1, 2, 1, 2"
              />
              <p className="text-gray-500 text-xs mt-1">
                Enter job IDs separated by commas ({productJobIds.length} products)
              </p>
            </div>
          </div>
        </Section>
      </div>

      {/* Available Strategies Info */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Product Strategies</h3>
          <div className="space-y-2">
            {productStrategies.map((s) => (
              <div key={s.code} className="p-3 bg-gray-800 rounded-lg">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 bg-blue-500/20 text-blue-400 rounded text-xs font-mono">
                    {s.code}
                  </span>
                  <span className="text-white">{s.name}</span>
                </div>
                <p className="text-gray-400 text-sm mt-1">{s.description}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Machine Strategies</h3>
          <div className="space-y-2">
            {machineStrategies.map((s) => (
              <div key={s.code} className="p-3 bg-gray-800 rounded-lg">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 bg-purple-500/20 text-purple-400 rounded text-xs font-mono">
                    {s.code}
                  </span>
                  <span className="text-white">{s.name}</span>
                </div>
                <p className="text-gray-400 text-sm mt-1">{s.description}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// UI Components
function Section({
  icon: Icon,
  title,
  children,
  className = '',
}: {
  icon: typeof Settings;
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`bg-gray-900 rounded-xl border border-gray-800 p-6 ${className}`}>
      <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
        <Icon className="w-5 h-5 text-blue-500" />
        {title}
      </h2>
      {children}
    </div>
  );
}

function Input({
  label,
  value,
  onChange,
  type = 'text',
  min,
  max,
}: {
  label: string;
  value: string | number;
  onChange: (value: string) => void;
  type?: 'text' | 'number';
  min?: number;
  max?: number;
}) {
  return (
    <div>
      <label className="block text-gray-400 text-sm mb-2">{label}</label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        min={min}
        max={max}
        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:border-blue-500 outline-none"
      />
    </div>
  );
}

function Select({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <div>
      <label className="block text-gray-400 text-sm mb-2">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full px-4 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:border-blue-500 outline-none"
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  );
}

function Toggle({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex items-center justify-between cursor-pointer">
      <span className="text-gray-400">{label}</span>
      <div
        onClick={() => onChange(!checked)}
        className={`relative w-12 h-6 rounded-full transition-colors ${
          checked ? 'bg-blue-600' : 'bg-gray-700'
        }`}
      >
        <div
          className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-transform ${
            checked ? 'left-7' : 'left-1'
          }`}
        />
      </div>
    </label>
  );
}

function Slider({
  label,
  value,
  onChange,
  min,
  max,
  step,
  disabled,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  step: number;
  disabled?: boolean;
}) {
  return (
    <div className={disabled ? 'opacity-50' : ''}>
      <div className="flex justify-between mb-2">
        <label className="text-gray-400 text-sm">{label}</label>
        <span className="text-white font-mono text-sm">{value.toFixed(2)}</span>
      </div>
      <input
        type="range"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
        className="w-full"
      />
    </div>
  );
}
