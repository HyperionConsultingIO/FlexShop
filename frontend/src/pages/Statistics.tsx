import { useEffect, useState } from 'react';
import {
  BarChart3,
  TrendingUp,
  Clock,
  Percent,
  AlertTriangle,
  Lightbulb,
  CheckCircle,
  Info,
  AlertCircle,
  ArrowRight,
} from 'lucide-react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { statisticsApi } from '../services/api';
import { useSimulationStore } from '../store/simulationStore';

type Insight = {
  category: string;
  title: string;
  description: string;
  level: 'info' | 'warning' | 'critical' | 'success';
  metric_value?: number;
};

type Recommendation = {
  title: string;
  description: string;
  action: string;
  priority: 'high' | 'medium' | 'low';
  category: string;
  expected_impact: string;
};

export default function Statistics() {
  const { simulationId, statistics } = useSimulationStore();
  const [learningData, setLearningData] = useState<{
    time_points: number[];
    metrics: Record<string, number[]>;
    strategy_weights: Array<Record<string, number>>;
  } | null>(null);
  const [strategyComparison, setStrategyComparison] = useState<{
    product_strategies: Record<string, { usage_count: number; avg_performance: number }>;
    machine_strategies: Record<string, { usage_count: number; avg_performance: number }>;
  } | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);

  useEffect(() => {
    if (!simulationId) return;

    statisticsApi.getLearningCurve(simulationId).then(setLearningData).catch(console.error);
    statisticsApi.getStrategyComparison(simulationId).then((data) => {
      setStrategyComparison(data as typeof strategyComparison);
    }).catch(console.error);
    statisticsApi.getInsights(simulationId).then(data => setInsights(data.insights)).catch(console.error);
    statisticsApi.getRecommendations(simulationId).then(data => setRecommendations(data.recommendations)).catch(console.error);
  }, [simulationId, statistics]);

  if (!simulationId) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <BarChart3 className="w-16 h-16 mx-auto text-gray-600 mb-4" />
          <h2 className="text-xl font-semibold text-white mb-2">No Statistics Available</h2>
          <p className="text-gray-400">
            Run a simulation to see statistics here.
          </p>
        </div>
      </div>
    );
  }

  const summary = statistics?.summary;

  // Prepare learning curve data
  const learningCurveData = learningData?.time_points.map((time, i) => ({
    time,
    flowTime: learningData.metrics.avg_flow_time?.[i] || 0,
    throughput: learningData.metrics.throughput?.[i] || 0,
    utilization: (learningData.metrics.utilization?.[i] || 0) * 100,
  })) || [];

  // Prepare strategy comparison data
  const productStrategyData = strategyComparison
    ? Object.entries(strategyComparison.product_strategies).map(([code, data]) => ({
        name: code,
        usage: data.usage_count,
        performance: (data.avg_performance * 100).toFixed(1),
      }))
    : [];

  const machineStrategyData = strategyComparison
    ? Object.entries(strategyComparison.machine_strategies).map(([code, data]) => ({
        name: code,
        usage: data.usage_count,
        performance: (data.avg_performance * 100).toFixed(1),
      }))
    : [];

  const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#06B6D4', '#84CC16'];

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Statistics</h1>
        <p className="text-gray-400">Performance analysis and learning metrics</p>
      </div>

      {/* Summary Cards */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          <StatCard
            icon={Clock}
            label="Makespan"
            value={summary.makespan.toFixed(2)}
            color="blue"
          />
          <StatCard
            icon={TrendingUp}
            label="Throughput"
            value={summary.throughput.toFixed(3)}
            color="green"
          />
          <StatCard
            icon={Clock}
            label="Avg Flow Time"
            value={summary.avg_flow_time.toFixed(2)}
            color="purple"
          />
          <StatCard
            icon={Percent}
            label="Utilization"
            value={`${(summary.avg_utilization * 100).toFixed(1)}%`}
            color="orange"
          />
          <StatCard
            icon={AlertTriangle}
            label="Tardiness Rate"
            value={`${(summary.tardiness_rate * 100).toFixed(1)}%`}
            color="red"
          />
          <StatCard
            icon={BarChart3}
            label="Completed"
            value={summary.total_products_completed}
            color="teal"
          />
        </div>
      )}

      {/* Insights and Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Insights */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-yellow-500" />
            Simulation Insights
          </h2>
          {insights.length === 0 ? (
            <p className="text-gray-400 text-sm">Run simulation longer to get insights.</p>
          ) : (
            <div className="space-y-3 max-h-80 overflow-y-auto">
              {insights.map((insight, idx) => (
                <InsightCard key={idx} insight={insight} />
              ))}
            </div>
          )}
        </div>

        {/* Recommendations */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <ArrowRight className="w-5 h-5 text-green-500" />
            Recommendations
          </h2>
          {recommendations.length === 0 ? (
            <p className="text-gray-400 text-sm">No recommendations yet.</p>
          ) : (
            <div className="space-y-3 max-h-80 overflow-y-auto">
              {recommendations.map((rec, idx) => (
                <RecommendationCard key={idx} recommendation={rec} />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Learning Curves */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-blue-500" />
          Learning Curves
        </h2>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={learningCurveData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="time" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="flowTime"
                stroke="#3B82F6"
                name="Avg Flow Time"
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="utilization"
                stroke="#10B981"
                name="Utilization %"
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Strategy Analysis */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Product Strategies */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Product Strategy Usage</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={productStrategyData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" stroke="#9CA3AF" />
                <YAxis type="category" dataKey="name" stroke="#9CA3AF" width={60} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                />
                <Bar dataKey="usage" fill="#3B82F6" name="Usage Count" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Machine Strategies */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Machine Strategy Usage</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={machineStrategyData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" stroke="#9CA3AF" />
                <YAxis type="category" dataKey="name" stroke="#9CA3AF" width={60} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                />
                <Bar dataKey="usage" fill="#8B5CF6" name="Usage Count" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Strategy Performance Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Product Strategy Performance */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Product Strategy Performance</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={productStrategyData}
                  dataKey="usage"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                >
                  {productStrategyData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Machine Strategy Performance */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Machine Strategy Performance</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={machineStrategyData}
                  dataKey="usage"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                >
                  {machineStrategyData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Detailed Statistics Table */}
      {summary && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h2 className="text-lg font-semibold text-white mb-4">Detailed Metrics</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="py-3 px-4 text-gray-400 font-medium">Metric</th>
                  <th className="py-3 px-4 text-gray-400 font-medium">Value</th>
                  <th className="py-3 px-4 text-gray-400 font-medium">Description</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                <TableRow
                  metric="Total Products Entered"
                  value={summary.total_products_entered}
                  description="Products that entered the system"
                />
                <TableRow
                  metric="Total Products Completed"
                  value={summary.total_products_completed}
                  description="Products that finished all tasks"
                />
                <TableRow
                  metric="Tardy Products"
                  value={summary.total_tardy_products}
                  description="Products that missed their due date"
                />
                <TableRow
                  metric="Makespan"
                  value={summary.makespan.toFixed(2)}
                  description="Total time to complete all products"
                />
                <TableRow
                  metric="Average Flow Time"
                  value={summary.avg_flow_time.toFixed(2)}
                  description="Average time products spend in system"
                />
                <TableRow
                  metric="Std Dev Flow Time"
                  value={summary.std_flow_time.toFixed(2)}
                  description="Variation in flow times"
                />
                <TableRow
                  metric="Average Tardiness"
                  value={summary.avg_tardiness.toFixed(2)}
                  description="Average delay beyond due date"
                />
                <TableRow
                  metric="Average Wait Time"
                  value={summary.avg_wait_time.toFixed(2)}
                  description="Average time in machine queues"
                />
                <TableRow
                  metric="Throughput"
                  value={summary.throughput.toFixed(4)}
                  description="Products completed per time unit"
                />
                <TableRow
                  metric="Average Utilization"
                  value={`${(summary.avg_utilization * 100).toFixed(2)}%`}
                  description="Average machine busy percentage"
                />
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: typeof Clock;
  label: string;
  value: string | number;
  color: 'blue' | 'green' | 'purple' | 'orange' | 'red' | 'teal';
}) {
  const colors = {
    blue: 'bg-blue-500/20 text-blue-400',
    green: 'bg-green-500/20 text-green-400',
    purple: 'bg-purple-500/20 text-purple-400',
    orange: 'bg-orange-500/20 text-orange-400',
    red: 'bg-red-500/20 text-red-400',
    teal: 'bg-teal-500/20 text-teal-400',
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

function TableRow({
  metric,
  value,
  description,
}: {
  metric: string;
  value: string | number;
  description: string;
}) {
  return (
    <tr className="hover:bg-gray-800/50">
      <td className="py-3 px-4 text-white font-medium">{metric}</td>
      <td className="py-3 px-4 text-blue-400 font-mono">{value}</td>
      <td className="py-3 px-4 text-gray-400 text-sm">{description}</td>
    </tr>
  );
}

function InsightCard({ insight }: { insight: Insight }) {
  const levelConfig = {
    critical: { icon: AlertCircle, bg: 'bg-red-500/20', text: 'text-red-400', border: 'border-red-500/30' },
    warning: { icon: AlertTriangle, bg: 'bg-yellow-500/20', text: 'text-yellow-400', border: 'border-yellow-500/30' },
    success: { icon: CheckCircle, bg: 'bg-green-500/20', text: 'text-green-400', border: 'border-green-500/30' },
    info: { icon: Info, bg: 'bg-blue-500/20', text: 'text-blue-400', border: 'border-blue-500/30' },
  };

  const config = levelConfig[insight.level];
  const Icon = config.icon;

  return (
    <div className={`p-3 rounded-lg border ${config.bg} ${config.border}`}>
      <div className="flex items-start gap-2">
        <Icon className={`w-5 h-5 ${config.text} flex-shrink-0 mt-0.5`} />
        <div>
          <h4 className={`font-medium ${config.text}`}>{insight.title}</h4>
          <p className="text-gray-300 text-sm mt-1">{insight.description}</p>
          {insight.metric_value !== undefined && (
            <span className="text-xs text-gray-500 mt-1 inline-block">
              Value: {(insight.metric_value * 100).toFixed(1)}%
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

function RecommendationCard({ recommendation }: { recommendation: Recommendation }) {
  const priorityConfig = {
    high: { bg: 'bg-red-500/10', border: 'border-red-500/30', badge: 'bg-red-500 text-white' },
    medium: { bg: 'bg-yellow-500/10', border: 'border-yellow-500/30', badge: 'bg-yellow-500 text-black' },
    low: { bg: 'bg-gray-500/10', border: 'border-gray-500/30', badge: 'bg-gray-500 text-white' },
  };

  const config = priorityConfig[recommendation.priority];

  return (
    <div className={`p-3 rounded-lg border ${config.bg} ${config.border}`}>
      <div className="flex items-start justify-between gap-2">
        <h4 className="font-medium text-white">{recommendation.title}</h4>
        <span className={`text-xs px-2 py-0.5 rounded ${config.badge} uppercase`}>
          {recommendation.priority}
        </span>
      </div>
      <p className="text-gray-400 text-sm mt-1">{recommendation.description}</p>
      <div className="mt-2 pt-2 border-t border-gray-700">
        <p className="text-sm">
          <span className="text-cyan-400">Action:</span>{' '}
          <span className="text-gray-300">{recommendation.action}</span>
        </p>
        <p className="text-sm mt-1">
          <span className="text-green-400">Impact:</span>{' '}
          <span className="text-gray-300">{recommendation.expected_impact}</span>
        </p>
      </div>
    </div>
  );
}
