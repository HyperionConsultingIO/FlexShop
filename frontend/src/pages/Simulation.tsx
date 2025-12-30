import { useEffect, useCallback } from 'react';
import {
  Play,
  Pause,
  Square,
  SkipForward,
  RotateCcw,
  Wifi,
  WifiOff,
  Server,
  Package,
} from 'lucide-react';
import { simulationApi } from '../services/api';
import { useSimulationStore } from '../store/simulationStore';
import { useWebSocket } from '../hooks/useWebSocket';
import type { SimulationSnapshot, Machine, Product } from '../types';

export default function Simulation() {
  const {
    simulationId,
    simulationName,
    state,
    currentTime,
    machines,
    products,
    statistics,
    isConnected,
    setState,
    setCurrentTime,
    setMachines,
    setProducts,
    setStatistics,
    setIsConnected,
    updateFromSnapshot,
  } = useSimulationStore();

  // WebSocket connection
  const { sendCommand } = useWebSocket({
    simulationId: simulationId || '',
    onStateUpdate: useCallback((snapshot: SimulationSnapshot) => {
      updateFromSnapshot(snapshot);
    }, [updateFromSnapshot]),
    onStateChange: useCallback((newState: string) => {
      setState(newState as typeof state);
    }, [setState]),
    onError: useCallback((message: string) => {
      console.error('WebSocket error:', message);
    }, []),
  });

  // Also track connection status
  useEffect(() => {
    setIsConnected(!!simulationId);
  }, [simulationId, setIsConnected]);

  const handleStart = async () => {
    if (!simulationId) return;
    await simulationApi.start(simulationId);
  };

  const handlePause = async () => {
    if (!simulationId) return;
    await simulationApi.pause(simulationId);
  };

  const handleResume = async () => {
    if (!simulationId) return;
    await simulationApi.resume(simulationId);
  };

  const handleStop = async () => {
    if (!simulationId) return;
    await simulationApi.stop(simulationId);
  };

  const handleStep = async () => {
    if (!simulationId) return;
    await simulationApi.step(simulationId);
  };

  const handleReset = async () => {
    if (!simulationId) return;
    await simulationApi.reset(simulationId);
  };

  if (!simulationId) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <Server className="w-16 h-16 mx-auto text-gray-600 mb-4" />
          <h2 className="text-xl font-semibold text-white mb-2">No Simulation Active</h2>
          <p className="text-gray-400">
            Create a simulation from the Configuration page to get started.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 h-full flex flex-col">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">{simulationName}</h1>
          <p className="text-gray-400 flex items-center gap-2">
            {isConnected ? (
              <>
                <Wifi className="w-4 h-4 text-green-500" />
                <span>Connected</span>
              </>
            ) : (
              <>
                <WifiOff className="w-4 h-4 text-red-500" />
                <span>Disconnected</span>
              </>
            )}
            <span className="mx-2">|</span>
            <span className="font-mono">Time: {currentTime.toFixed(2)}</span>
          </p>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-2">
          {state === 'IDLE' && (
            <ControlButton icon={Play} label="Start" onClick={handleStart} color="green" />
          )}
          {state === 'RUNNING' && (
            <ControlButton icon={Pause} label="Pause" onClick={handlePause} color="yellow" />
          )}
          {state === 'PAUSED' && (
            <>
              <ControlButton icon={Play} label="Resume" onClick={handleResume} color="green" />
              <ControlButton icon={SkipForward} label="Step" onClick={handleStep} color="blue" />
            </>
          )}
          {(state === 'RUNNING' || state === 'PAUSED') && (
            <ControlButton icon={Square} label="Stop" onClick={handleStop} color="red" />
          )}
          {(state === 'COMPLETED' || state === 'IDLE') && (
            <ControlButton icon={RotateCcw} label="Reset" onClick={handleReset} color="gray" />
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6 min-h-0">
        {/* Machines Panel */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-4 overflow-auto">
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Server className="w-5 h-5 text-blue-500" />
            Machines ({machines.length})
          </h2>
          <div className="space-y-3">
            {machines.map((machine) => (
              <MachineCard key={machine.id} machine={machine} />
            ))}
          </div>
        </div>

        {/* Gantt Chart Area */}
        <div className="lg:col-span-2 bg-gray-900 rounded-xl border border-gray-800 p-4 overflow-auto">
          <h2 className="text-lg font-semibold text-white mb-4">Gantt Chart</h2>
          <GanttChart machines={machines} currentTime={currentTime} />
        </div>
      </div>

      {/* Products Panel */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <Package className="w-5 h-5 text-green-500" />
          Active Products ({products.length})
        </h2>
        <div className="flex gap-3 overflow-x-auto pb-2">
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
          {products.length === 0 && (
            <p className="text-gray-500">No active products</p>
          )}
        </div>
      </div>

      {/* Quick Stats */}
      {statistics && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          <QuickStat label="Completed" value={statistics.summary.total_products_completed} />
          <QuickStat label="Avg Flow Time" value={statistics.summary.avg_flow_time.toFixed(2)} />
          <QuickStat label="Throughput" value={statistics.summary.throughput.toFixed(3)} />
          <QuickStat label="Utilization" value={`${(statistics.summary.avg_utilization * 100).toFixed(1)}%`} />
          <QuickStat label="Tardy" value={statistics.summary.total_tardy_products} />
          <QuickStat label="Makespan" value={statistics.summary.makespan.toFixed(2)} />
        </div>
      )}
    </div>
  );
}

function ControlButton({
  icon: Icon,
  label,
  onClick,
  color,
}: {
  icon: typeof Play;
  label: string;
  onClick: () => void;
  color: 'green' | 'yellow' | 'red' | 'blue' | 'gray';
}) {
  const colors = {
    green: 'bg-green-600 hover:bg-green-700',
    yellow: 'bg-yellow-600 hover:bg-yellow-700',
    red: 'bg-red-600 hover:bg-red-700',
    blue: 'bg-blue-600 hover:bg-blue-700',
    gray: 'bg-gray-600 hover:bg-gray-700',
  };

  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-2 px-4 py-2 rounded-lg text-white font-medium transition-colors ${colors[color]}`}
    >
      <Icon className="w-4 h-4" />
      {label}
    </button>
  );
}

function MachineCard({ machine }: { machine: Machine }) {
  const statusColors = {
    idle: 'bg-gray-500',
    busy: 'bg-blue-500',
    down: 'bg-red-500',
  };

  return (
    <div className="p-3 bg-gray-800 rounded-lg">
      <div className="flex justify-between items-center mb-2">
        <span className="text-white font-medium">{machine.name}</span>
        <span
          className={`px-2 py-0.5 rounded text-xs text-white ${statusColors[machine.status]}`}
        >
          {machine.status.toUpperCase()}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2 text-sm">
        <div>
          <span className="text-gray-400">Queue:</span>
          <span className="text-white ml-1">{machine.queue_length}</span>
        </div>
        <div>
          <span className="text-gray-400">Util:</span>
          <span className="text-white ml-1">
            {(machine.statistics.utilization * 100).toFixed(0)}%
          </span>
        </div>
      </div>
      {/* Utilization bar */}
      <div className="mt-2 h-1 bg-gray-700 rounded-full overflow-hidden">
        <div
          className="h-full bg-blue-500 transition-all"
          style={{ width: `${machine.statistics.utilization * 100}%` }}
        />
      </div>
    </div>
  );
}

function ProductCard({ product }: { product: Product }) {
  const statusColors = {
    pending: 'bg-yellow-500',
    active: 'bg-green-500',
    waiting: 'bg-orange-500',
    completed: 'bg-blue-500',
  };

  return (
    <div className="min-w-[150px] p-3 bg-gray-800 rounded-lg flex-shrink-0">
      <div className="flex justify-between items-center mb-2">
        <span className="text-white font-medium">Product {product.id}</span>
        <span
          className={`w-2 h-2 rounded-full ${statusColors[product.status]}`}
        />
      </div>
      <div className="text-sm text-gray-400">
        <p>Job: {product.job_id}</p>
        <p>Task: {product.current_task_index + 1}</p>
      </div>
    </div>
  );
}

function GanttChart({ machines, currentTime }: { machines: Machine[]; currentTime: number }) {
  const timeScale = 20; // pixels per time unit
  const barHeight = 30;
  const rowHeight = 40;

  return (
    <div className="relative overflow-auto">
      <div className="min-w-[800px]">
        {/* Time axis */}
        <div className="flex border-b border-gray-700 pb-2 mb-2">
          <div className="w-24 flex-shrink-0" />
          <div className="flex-1 relative h-6">
            {Array.from({ length: Math.ceil(currentTime / 10) + 1 }, (_, i) => (
              <div
                key={i}
                className="absolute text-gray-500 text-xs"
                style={{ left: i * 10 * timeScale }}
              >
                {i * 10}
              </div>
            ))}
          </div>
        </div>

        {/* Machine rows */}
        {machines.map((machine) => (
          <div key={machine.id} className="flex items-center" style={{ height: rowHeight }}>
            <div className="w-24 flex-shrink-0 text-gray-400 text-sm">
              {machine.name}
            </div>
            <div className="flex-1 relative bg-gray-800 rounded" style={{ height: barHeight }}>
              {/* Current time indicator */}
              <div
                className="absolute top-0 bottom-0 w-0.5 bg-red-500 z-10"
                style={{ left: currentTime * timeScale }}
              />
              {/* Tasks would be rendered here based on gantt data */}
              {machine.status === 'busy' && (
                <div
                  className="absolute top-1 bottom-1 bg-blue-500 rounded animate-pulse"
                  style={{
                    left: Math.max(0, (currentTime - 5) * timeScale),
                    width: 5 * timeScale,
                  }}
                />
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function QuickStat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-gray-900 rounded-lg border border-gray-800 p-3 text-center">
      <p className="text-xl font-bold text-white">{value}</p>
      <p className="text-gray-400 text-sm">{label}</p>
    </div>
  );
}
