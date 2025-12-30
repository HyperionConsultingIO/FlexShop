import { Routes, Route, Link, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import {
  LayoutDashboard,
  Settings,
  PlayCircle,
  BarChart3,
  FileText,
  Activity,
} from 'lucide-react';
import { configurationApi } from './services/api';
import { useSimulationStore } from './store/simulationStore';

// Lazy load pages (import them directly for simplicity)
import Dashboard from './pages/Dashboard';
import Configuration from './pages/Configuration';
import Simulation from './pages/Simulation';
import Statistics from './pages/Statistics';
import Journal from './pages/Journal';

const navItems = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/configuration', icon: Settings, label: 'Configuration' },
  { path: '/simulation', icon: PlayCircle, label: 'Simulation' },
  { path: '/statistics', icon: BarChart3, label: 'Statistics' },
  { path: '/journal', icon: FileText, label: 'Journal' },
];

function Sidebar() {
  const location = useLocation();
  const { state, currentTime, isConnected } = useSimulationStore();

  return (
    <aside className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col">
      {/* Logo */}
      <div className="p-4 border-b border-gray-800">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <Activity className="w-6 h-6 text-blue-500" />
          Job Shop Scheduler
        </h1>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4">
        <ul className="space-y-2">
          {navItems.map((item) => {
            const isActive = location.pathname === item.path;
            return (
              <li key={item.path}>
                <Link
                  to={item.path}
                  className={`flex items-center gap-3 px-4 py-2 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-blue-600 text-white'
                      : 'text-gray-400 hover:bg-gray-800 hover:text-white'
                  }`}
                >
                  <item.icon className="w-5 h-5" />
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Status */}
      <div className="p-4 border-t border-gray-800">
        <div className="bg-gray-800 rounded-lg p-3 space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-400">Status</span>
            <span
              className={`px-2 py-0.5 rounded text-xs font-medium ${
                state === 'RUNNING'
                  ? 'bg-green-500/20 text-green-400'
                  : state === 'PAUSED'
                  ? 'bg-yellow-500/20 text-yellow-400'
                  : state === 'COMPLETED'
                  ? 'bg-blue-500/20 text-blue-400'
                  : 'bg-gray-500/20 text-gray-400'
              }`}
            >
              {state}
            </span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-400">Time</span>
            <span className="text-white font-mono">
              {currentTime.toFixed(2)}
            </span>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-400">Connected</span>
            <span
              className={`w-2 h-2 rounded-full ${
                isConnected ? 'bg-green-500' : 'bg-red-500'
              }`}
            />
          </div>
        </div>
      </div>
    </aside>
  );
}

function App() {
  const setStrategies = useSimulationStore((s) => s.setStrategies);

  // Load available strategies on mount
  useEffect(() => {
    configurationApi.getStrategies().then(({ product_strategies, machine_strategies }) => {
      setStrategies(product_strategies, machine_strategies);
    }).catch(console.error);
  }, [setStrategies]);

  return (
    <div className="flex min-h-screen bg-gray-950">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/configuration" element={<Configuration />} />
          <Route path="/simulation" element={<Simulation />} />
          <Route path="/statistics" element={<Statistics />} />
          <Route path="/journal" element={<Journal />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
