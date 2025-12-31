import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Server,
  Package,
  Clock,
  TrendingUp,
  AlertCircle,
  Play,
  Loader2,
} from 'lucide-react';
import { generalApi, simulationApi, configurationApi } from '../services/api';
import { useSimulationStore } from '../store/simulationStore';

interface ApiInfo {
  version: string;
  strategies: {
    product: string[];
    machine: string[];
  };
}

interface SimulationSummary {
  id: string;
  name: string;
  state: string;
  current_time: number;
  products_completed?: number;
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [apiInfo, setApiInfo] = useState<ApiInfo | null>(null);
  const [simulations, setSimulations] = useState<SimulationSummary[]>([]);
  const [health, setHealth] = useState<{ status: string; active_simulations: number } | null>(null);
  const [isStartingDemo, setIsStartingDemo] = useState(false);
  const { statistics, setSimulation } = useSimulationStore();

  useEffect(() => {
    // Fetch API info
    generalApi.getInfo().then(setApiInfo).catch(console.error);
    generalApi.healthCheck().then(setHealth).catch(console.error);
    simulationApi.list().then((data) => setSimulations(data.simulations)).catch(console.error);
  }, []);

  const startQuickDemo = async () => {
    setIsStartingDemo(true);
    try {
      // 1. Create simulation
      const sim = await simulationApi.create({
        name: 'Quick Demo',
        mode: 'fast',
        learning_enabled: true,
      });

      // 2. Configure machines
      await configurationApi.configureMachines(sim.id, [
        { name: 'CNC Mill Alpha', capabilities: [1, 2] },
        { name: 'CNC Mill Beta', capabilities: [1, 2] },
        { name: 'Lathe Primary', capabilities: [2, 3] },
        { name: 'Drill Press', capabilities: [3, 4] },
        { name: 'Assembly Station', capabilities: [4, 5] },
      ]);

      // 3. Configure jobs
      await configurationApi.configureJobs(sim.id, [
        {
          id: 1,
          name: 'Simple Part',
          tasks: [
            { operation_type: 1, processing_times: { 'CNC Mill Alpha': 5, 'CNC Mill Beta': 6 } },
            { operation_type: 3, processing_times: { 'Drill Press': 3 } },
          ],
        },
        {
          id: 2,
          name: 'Complex Part',
          tasks: [
            { operation_type: 1, processing_times: { 'CNC Mill Alpha': 8, 'CNC Mill Beta': 9 } },
            { operation_type: 2, processing_times: { 'Lathe Primary': 6 } },
            { operation_type: 4, processing_times: { 'Assembly Station': 4 } },
          ],
        },
        {
          id: 3,
          name: 'Assembly',
          tasks: [
            { operation_type: 2, processing_times: { 'CNC Mill Alpha': 4, 'Lathe Primary': 5 } },
            { operation_type: 5, processing_times: { 'Assembly Station': 8 } },
          ],
        },
      ]);

      // 4. Schedule products
      await simulationApi.scheduleProducts(sim.id, {
        job_ids: [1, 2, 3, 1, 2, 3, 1, 2],
        entry_mode: 'constant',
        interval: 15,
      });

      // 5. Start simulation
      await simulationApi.start(sim.id, 500);

      // 6. Set as active simulation and navigate
      setSimulation(sim.id, sim.name);
      navigate('/simulation');
    } catch (error) {
      console.error('Failed to start demo:', error);
      alert('Failed to start demo. Check if the backend is running.');
    } finally {
      setIsStartingDemo(false);
    }
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-gray-400">Overview of your scheduling system</p>
        </div>
        <div className="flex items-center gap-4">
          <button
            onClick={startQuickDemo}
            disabled={isStartingDemo}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 disabled:cursor-not-allowed text-white rounded-lg font-medium transition-colors"
          >
            {isStartingDemo ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Starting Demo...
              </>
            ) : (
              <>
                <Play className="w-5 h-5" />
                Quick Demo
              </>
            )}
          </button>
          {health && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-green-500/20 rounded-lg">
              <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
              <span className="text-green-400 text-sm">System Healthy</span>
            </div>
          )}
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={Activity}
          label="Active Simulations"
          value={health?.active_simulations || 0}
          color="blue"
        />
        <StatCard
          icon={Server}
          label="Machine Strategies"
          value={apiInfo?.strategies.machine.length || 0}
          color="purple"
        />
        <StatCard
          icon={Package}
          label="Product Strategies"
          value={apiInfo?.strategies.product.length || 0}
          color="green"
        />
        <StatCard
          icon={Clock}
          label="API Version"
          value={apiInfo?.version || '-'}
          color="orange"
        />
      </div>

      {/* Recent Simulations */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-blue-500" />
          Recent Simulations
        </h2>
        {simulations.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <AlertCircle className="w-12 h-12 mx-auto mb-2 opacity-50" />
            <p>No simulations yet</p>
            <p className="text-sm">Create one from the Configuration page</p>
          </div>
        ) : (
          <div className="space-y-2">
            {simulations.map((sim) => (
              <div
                key={sim.id}
                className="flex items-center justify-between p-4 bg-gray-800 rounded-lg"
              >
                <div>
                  <h3 className="text-white font-medium">{sim.name}</h3>
                  <p className="text-gray-400 text-sm">ID: {sim.id.slice(0, 8)}...</p>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <p className="text-white font-mono">{sim.current_time.toFixed(2)}</p>
                    <p className="text-gray-400 text-sm">{sim.products_completed} completed</p>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-medium ${
                      sim.state === 'RUNNING'
                        ? 'bg-green-500/20 text-green-400'
                        : sim.state === 'PAUSED'
                        ? 'bg-yellow-500/20 text-yellow-400'
                        : sim.state === 'COMPLETED'
                        ? 'bg-blue-500/20 text-blue-400'
                        : 'bg-gray-500/20 text-gray-400'
                    }`}
                  >
                    {sim.state}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Statistics Preview */}
      {statistics && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Current Statistics</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MiniStat label="Avg Flow Time" value={statistics.summary.avg_flow_time.toFixed(2)} />
            <MiniStat label="Throughput" value={statistics.summary.throughput.toFixed(3)} />
            <MiniStat label="Avg Utilization" value={`${(statistics.summary.avg_utilization * 100).toFixed(1)}%`} />
            <MiniStat label="Tardiness Rate" value={`${(statistics.summary.tardiness_rate * 100).toFixed(1)}%`} />
          </div>
        </div>
      )}

      {/* Available Strategies */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <StrategyList
          title="Product Strategies"
          strategies={apiInfo?.strategies.product || []}
        />
        <StrategyList
          title="Machine Strategies"
          strategies={apiInfo?.strategies.machine || []}
        />
      </div>
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: typeof Activity;
  label: string;
  value: string | number;
  color: 'blue' | 'purple' | 'green' | 'orange';
}) {
  const colors = {
    blue: 'bg-blue-500/20 text-blue-400',
    purple: 'bg-purple-500/20 text-purple-400',
    green: 'bg-green-500/20 text-green-400',
    orange: 'bg-orange-500/20 text-orange-400',
  };

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${colors[color]}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className="text-gray-400 text-sm">{label}</p>
          <p className="text-xl font-semibold text-white">{value}</p>
        </div>
      </div>
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-center">
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-gray-400 text-sm">{label}</p>
    </div>
  );
}

function StrategyList({ title, strategies }: { title: string; strategies: string[] }) {
  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
      <h2 className="text-lg font-semibold text-white mb-4">{title}</h2>
      <div className="flex flex-wrap gap-2">
        {strategies.map((strategy) => (
          <span
            key={strategy}
            className="px-3 py-1 bg-gray-800 rounded-full text-sm text-gray-300"
          >
            {strategy}
          </span>
        ))}
      </div>
    </div>
  );
}
