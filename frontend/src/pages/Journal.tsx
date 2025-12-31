import { useEffect, useState } from 'react';
import {
  FileText,
  Clock,
  Server,
  Package,
  AlertTriangle,
  CheckCircle,
  PlayCircle,
  RefreshCw,
} from 'lucide-react';
import { statisticsApi } from '../services/api';
import { useSimulationStore } from '../store/simulationStore';

interface EventLog {
  time: number;
  type: string;
  data: Record<string, unknown>;
}

export default function Journal() {
  const { simulationId, recentEvents } = useSimulationStore();
  const [events, setEvents] = useState<EventLog[]>([]);
  const [loading, setLoading] = useState(false);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const limit = 50;

  useEffect(() => {
    if (!simulationId) return;

    setLoading(true);
    statisticsApi
      .getEvents(simulationId, limit, offset)
      .then((data) => {
        setEvents(data.events as unknown as EventLog[]);
        setTotal(data.total_events);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [simulationId, offset]);

  if (!simulationId) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <FileText className="w-16 h-16 mx-auto text-gray-600 mb-4" />
          <h2 className="text-xl font-semibold text-white mb-2">No Event Log</h2>
          <p className="text-gray-400">
            Run a simulation to see events here.
          </p>
        </div>
      </div>
    );
  }

  const getEventIcon = (type: string) => {
    switch (type) {
      case 'product_entered':
        return <Package className="w-4 h-4 text-green-500" />;
      case 'product_completed':
        return <CheckCircle className="w-4 h-4 text-blue-500" />;
      case 'task_started':
        return <PlayCircle className="w-4 h-4 text-yellow-500" />;
      case 'task_completed':
        return <CheckCircle className="w-4 h-4 text-green-500" />;
      case 'task_assigned':
        return <Server className="w-4 h-4 text-purple-500" />;
      case 'machine_breakdown':
        return <AlertTriangle className="w-4 h-4 text-red-500" />;
      case 'machine_repaired':
        return <RefreshCw className="w-4 h-4 text-green-500" />;
      default:
        return <Clock className="w-4 h-4 text-gray-500" />;
    }
  };

  const getEventColor = (type: string) => {
    switch (type) {
      case 'product_entered':
        return 'border-green-500/30 bg-green-500/5';
      case 'product_completed':
        return 'border-blue-500/30 bg-blue-500/5';
      case 'task_started':
        return 'border-yellow-500/30 bg-yellow-500/5';
      case 'task_completed':
        return 'border-green-500/30 bg-green-500/5';
      case 'task_assigned':
        return 'border-purple-500/30 bg-purple-500/5';
      case 'machine_breakdown':
        return 'border-red-500/30 bg-red-500/5';
      case 'machine_repaired':
        return 'border-green-500/30 bg-green-500/5';
      default:
        return 'border-gray-500/30 bg-gray-500/5';
    }
  };

  const formatEventType = (type: string) => {
    return type
      .split('_')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-white">Event Journal</h1>
          <p className="text-gray-400">
            {total} total events | Showing {offset + 1} - {Math.min(offset + limit, total)}
          </p>
        </div>
        <button
          onClick={() => setOffset(0)}
          className="flex items-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-white transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Real-time Events */}
      {recentEvents.length > 0 && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <PlayCircle className="w-5 h-5 text-green-500 animate-pulse" />
            Live Events
          </h2>
          <div className="space-y-2 max-h-40 overflow-auto">
            {recentEvents.slice(-10).reverse().map((event, i) => (
              <div
                key={i}
                className={`p-2 rounded border ${getEventColor(event.type)}`}
              >
                <div className="flex items-center gap-2">
                  {getEventIcon(event.type)}
                  <span className="text-gray-400 text-xs font-mono">
                    {event.time.toFixed(2)}
                  </span>
                  <span className="text-white text-sm">
                    {formatEventType(event.type)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Event Log */}
      <div className="bg-gray-900 rounded-xl border border-gray-800">
        <div className="p-4 border-b border-gray-800">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-500" />
            Event History
          </h2>
        </div>

        {loading ? (
          <div className="p-8 text-center text-gray-400">
            <RefreshCw className="w-8 h-8 mx-auto animate-spin mb-2" />
            Loading events...
          </div>
        ) : events.length === 0 ? (
          <div className="p-8 text-center text-gray-400">
            No events recorded yet
          </div>
        ) : (
          <div className="divide-y divide-gray-800">
            {events.map((event, i) => (
              <EventRow key={i} event={event} getIcon={getEventIcon} getColor={getEventColor} />
            ))}
          </div>
        )}

        {/* Pagination */}
        {total > limit && (
          <div className="p-4 border-t border-gray-800 flex justify-between items-center">
            <button
              onClick={() => setOffset(Math.max(0, offset - limit))}
              disabled={offset === 0}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 disabled:bg-gray-900 disabled:text-gray-600 rounded-lg text-white transition-colors"
            >
              Previous
            </button>
            <span className="text-gray-400">
              Page {Math.floor(offset / limit) + 1} of {Math.ceil(total / limit)}
            </span>
            <button
              onClick={() => setOffset(offset + limit)}
              disabled={offset + limit >= total}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 disabled:bg-gray-900 disabled:text-gray-600 rounded-lg text-white transition-colors"
            >
              Next
            </button>
          </div>
        )}
      </div>

      {/* Event Type Legend */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
        <h3 className="text-white font-medium mb-3">Event Types</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <LegendItem icon={<Package className="w-4 h-4 text-green-500" />} label="Product Entered" />
          <LegendItem icon={<CheckCircle className="w-4 h-4 text-blue-500" />} label="Product Completed" />
          <LegendItem icon={<PlayCircle className="w-4 h-4 text-yellow-500" />} label="Task Started" />
          <LegendItem icon={<CheckCircle className="w-4 h-4 text-green-500" />} label="Task Completed" />
          <LegendItem icon={<Server className="w-4 h-4 text-purple-500" />} label="Task Assigned" />
          <LegendItem icon={<AlertTriangle className="w-4 h-4 text-red-500" />} label="Machine Breakdown" />
          <LegendItem icon={<RefreshCw className="w-4 h-4 text-green-500" />} label="Machine Repaired" />
        </div>
      </div>
    </div>
  );
}

function EventRow({
  event,
  getIcon,
  getColor,
}: {
  event: EventLog;
  getIcon: (type: string) => React.ReactNode;
  getColor: (type: string) => string;
}) {
  const [expanded, setExpanded] = useState(false);

  const formatEventType = (type: string) => {
    return type
      .split('_')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  };

  return (
    <div
      className={`p-4 hover:bg-gray-800/50 cursor-pointer transition-colors ${getColor(event.type)}`}
      onClick={() => setExpanded(!expanded)}
    >
      <div className="flex items-center gap-4">
        {/* Time */}
        <span className="text-gray-400 font-mono text-sm w-20">
          {event.time.toFixed(2)}
        </span>

        {/* Icon */}
        {getIcon(event.type)}

        {/* Type */}
        <span className="text-white font-medium flex-1">
          {formatEventType(event.type)}
        </span>

        {/* Summary */}
        <span className="text-gray-400 text-sm">
          {'product_id' in event.data && `Product ${event.data.product_id}`}
          {'machine_id' in event.data && ` | Machine ${event.data.machine_id}`}
          {'task_id' in event.data && ` | Task ${event.data.task_id}`}
        </span>
      </div>

      {/* Expanded details */}
      {expanded && Object.keys(event.data).length > 0 && (
        <div className="mt-3 pl-24 text-sm">
          <pre className="bg-gray-800 p-3 rounded text-gray-300 overflow-x-auto">
            {JSON.stringify(event.data, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

function LegendItem({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-gray-400">
      {icon}
      <span>{label}</span>
    </div>
  );
}
