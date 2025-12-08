import { 
  Brain,
  Database, 
  CheckCircle,
  AlertTriangle,
  Users,
  Activity,
  Shield,
  Layers,
  BarChart3,
  HardDrive,
  Cpu,
  Link2,
  Loader2,
  PlayCircle,
  AlertCircle,
  Zap,
  Timer,
  Server
} from "lucide-react";
import { Badge } from "./ui/badge";

interface SystemMetric {
  id: string;
  label: string;
  value: string;
  status: 'healthy' | 'warning' | 'error' | 'degraded' | 'down';
  icon?: string;
  description?: string;
}

interface DatabaseMetric {
  id: string;
  label: string;
  value: string;
  status: 'healthy' | 'warning' | 'error' | 'degraded' | 'down';
  icon?: string;
  description?: string;
  details?: string;
}

interface SystemHealthDashboardProps {
  systemMetrics?: SystemMetric[];
  databaseMetrics?: DatabaseMetric[];
}

// Icon mapping based on metric labels/IDs - matches Figma implementation
const getMetricIcon = (label: string, _id?: string) => {
  const labelLower = label.toLowerCase();
  
  if (labelLower.includes('user') || labelLower.includes('active user')) return Users;
  if (labelLower.includes('invocation') || labelLower.includes('model')) return Activity;
  if (labelLower.includes('latency') || labelLower.includes('time') || labelLower.includes('inference')) return Timer;
  if (labelLower.includes('token') || labelLower.includes('usage')) return Layers;
  if (labelLower.includes('guardrail') || labelLower.includes('security')) return Shield;
  if (labelLower.includes('api') || labelLower.includes('availability')) return Link2;
  if (labelLower.includes('query') && labelLower.includes('active')) return PlayCircle;
  if (labelLower.includes('long') && labelLower.includes('query')) return AlertCircle;
  if (labelLower.includes('queue')) return BarChart3;
  if (labelLower.includes('storage') || labelLower.includes('used')) return HardDrive;
  if (labelLower.includes('compute') || labelLower.includes('cpu') || labelLower.includes('usage')) return Cpu;
  if (labelLower.includes('connection')) return Link2;
  if (labelLower.includes('cluster') || labelLower.includes('health')) return Database;
  if (labelLower.includes('model') && labelLower.includes('available')) return Server;
  if (labelLower.includes('performance') || labelLower.includes('avg query')) return Zap;
  
  return CheckCircle;
};

const getStatusIcon = (status: string) => {
  switch (status) {
    case 'healthy':
      return <CheckCircle className="w-3 h-3 text-green-400" />;
    case 'warning':
    case 'degraded':
      return <AlertTriangle className="w-3 h-3 text-yellow-400" />;
    case 'error':
    case 'down':
      return <AlertTriangle className="w-3 h-3 text-red-400" />;
    default:
      return <CheckCircle className="w-3 h-3 text-green-400" />;
  }
};

const getStatusColor = (status: string) => {
  switch (status) {
    case 'healthy':
      return 'bg-green-400/10 text-green-400 border-green-400/20';
    case 'warning':
    case 'degraded':
      return 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20';
    case 'error':
    case 'down':
      return 'bg-red-400/10 text-red-400 border-red-400/20';
    default:
      return 'bg-green-400/10 text-green-400 border-green-400/20';
  }
};

const getStatusBadge = (status: string) => {
  switch (status) {
    case 'healthy':
      return (
        <Badge variant="secondary" className={`text-xs ${getStatusColor('healthy')}`}>
          {getStatusIcon('healthy')}
          <span className="ml-1 capitalize">Healthy</span>
        </Badge>
      );
    case 'warning':
    case 'degraded':
      return (
        <Badge variant="secondary" className={`text-xs ${getStatusColor('warning')}`}>
          {getStatusIcon('warning')}
          <span className="ml-1 capitalize">Warning</span>
        </Badge>
      );
    case 'error':
    case 'down':
      return (
        <Badge variant="secondary" className={`text-xs ${getStatusColor('error')}`}>
          {getStatusIcon('error')}
          <span className="ml-1 capitalize">Error</span>
        </Badge>
      );
    default:
      return (
        <Badge variant="secondary" className={`text-xs ${getStatusColor('healthy')}`}>
          {getStatusIcon('healthy')}
          <span className="ml-1 capitalize">Healthy</span>
        </Badge>
      );
  }
};

const calculateOverallStatus = (metrics: (SystemMetric | DatabaseMetric)[]): string => {
  if (metrics.length === 0) return 'healthy';
  // Check for critical errors first
  if (metrics.some(m => m.status === 'error' || m.status === 'down')) return 'down';
  // Check for warnings/degraded
  if (metrics.some(m => m.status === 'warning' || m.status === 'degraded')) return 'degraded';
  // All healthy
  return 'healthy';
};

// Extract cluster name and node details from database metrics
const getClusterInfo = (databaseMetrics: DatabaseMetric[]) => {
  if (databaseMetrics.length === 0) {
    // Default cluster info when no metrics available
    return {
      clusterName: 'quinsight-prod-cluster',
      nodeDetails: 'ra3.xlplus • 3 nodes'
    };
  }
  
  // Try to find cluster info from metrics
  // Look for cluster health metric which might have details like "ra3.xlplus - 3 nodes"
  const clusterHealth = databaseMetrics.find(m => 
    m.id?.toLowerCase().includes('cluster') || 
    m.label?.toLowerCase().includes('cluster health') ||
    m.label?.toLowerCase().includes('cluster')
  );
  
  // Extract cluster name and node details
  // Format might be: "ra3.xlplus - 3 nodes" or "Available - ra3.xlplus, 3 nodes"
  let clusterName = 'quinsight-prod-cluster';
  let nodeDetails = 'ra3.xlplus • 3 nodes';
  
  if (clusterHealth?.details) {
    // Try to parse details like "ra3.xlplus - 3 nodes" or "Available - ra3.xlplus, 3 nodes"
    const parts = clusterHealth.details.split(/[-,•]/).map(p => p.trim());
    if (parts.length >= 2) {
      // If we have node type info, format it
      const nodeType = parts.find(p => p.includes('ra3') || p.includes('xlplus')) || 'ra3.xlplus';
      const nodeCount = parts.find(p => p.includes('node') || /^\d+$/.test(p)) || '3 nodes';
      nodeDetails = `${nodeType} • ${nodeCount}`;
    }
  } else if (clusterHealth?.value) {
    // If value contains cluster info, try to extract
    const value = clusterHealth.value.toLowerCase();
    if (value.includes('available') || value.includes('ra3')) {
      // Use default node details
      nodeDetails = 'ra3.xlplus • 3 nodes';
    }
  }
  
  return { clusterName, nodeDetails };
};

export function SystemHealthDashboard({ systemMetrics = [], databaseMetrics = [] }: SystemHealthDashboardProps) {
  const bedrockStatus = calculateOverallStatus(systemMetrics);
  const redshiftStatus = calculateOverallStatus(databaseMetrics);
  const { clusterName, nodeDetails } = getClusterInfo(databaseMetrics);
  
  // Determine if we should show empty state or actual data
  const hasData = systemMetrics.length > 0 || databaseMetrics.length > 0;
  
  // If no data, show both cards with empty state
  if (!hasData) {
    return (
      <div className="space-y-4">
        {/* AWS Bedrock Card - Empty State */}
        <div className="bg-slate-800/50 rounded-lg border border-slate-700 p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Brain className="w-4 h-4 text-muted-foreground" />
              <h3 className="text-sm font-medium text-foreground">AWS Bedrock</h3>
            </div>
            <Badge variant="secondary" className="bg-slate-700/50 text-slate-400 border-slate-600 text-xs">
              <Loader2 className="w-3 h-3 mr-1 animate-spin" />
              Loading
            </Badge>
          </div>
          <div className="space-y-2">
            <p className="text-xs text-muted-foreground/60 italic">
              No system metrics available. Waiting for API response...
            </p>
          </div>
          <div className="mt-3 pt-3 border-t border-slate-700/30">
            <div className="flex items-center justify-between text-xs">
              <span className="text-muted-foreground/60">Region: us-east-1</span>
              <span className="text-muted-foreground/60">
                {new Date().toLocaleTimeString('en-GB', { 
                  hour: '2-digit', 
                  minute: '2-digit', 
                  hour12: false 
                })}
              </span>
            </div>
          </div>
        </div>

        {/* Amazon Redshift Card - Empty State */}
        <div className="bg-slate-800/50 rounded-lg border border-slate-700 p-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4 text-muted-foreground" />
              <h3 className="text-sm font-medium text-foreground">Amazon Redshift</h3>
            </div>
            <Badge variant="secondary" className="bg-slate-700/50 text-slate-400 border-slate-600 text-xs">
              <Loader2 className="w-3 h-3 mr-1 animate-spin" />
              Loading
            </Badge>
          </div>
          <div className="space-y-2">
            <p className="text-xs text-muted-foreground/60 italic">
              No database metrics available. Waiting for API response...
            </p>
          </div>
          <div className="mt-3 pt-3 border-t border-slate-700/30">
            <div className="flex items-center justify-between text-xs">
              <span className="text-muted-foreground/60">{clusterName}</span>
              <span className="text-muted-foreground/60">{nodeDetails}</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* AWS Bedrock Card */}
      <div className="bg-slate-800/50 rounded-lg border border-slate-700 p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Brain className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-medium text-foreground">AWS Bedrock</h3>
          </div>
          {getStatusBadge(bedrockStatus)}
        </div>
        
        <div className="space-y-3">
          {systemMetrics.length > 0 ? (
            systemMetrics.map((metric) => {
              const IconComponent = getMetricIcon(metric.label, metric.id);
              return (
                <div key={metric.id} className="flex items-center justify-between group">
                  <div className="flex items-center gap-2 min-w-0">
                    <IconComponent className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                    <span className="text-xs text-muted-foreground truncate" title={metric.description}>
                      {metric.label}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    {getStatusIcon(metric.status)}
                    <span className={`text-xs font-medium ${
                      metric.status === 'healthy' ? 'text-green-400' :
                      metric.status === 'warning' || metric.status === 'degraded' ? 'text-yellow-400' : 'text-red-400'
                    }`}>
                      {metric.value}
                    </span>
                  </div>
                </div>
              );
            })
          ) : (
            <p className="text-xs text-muted-foreground/60 italic py-2">
              No Bedrock metrics available. API may not be configured.
            </p>
          )}
        </div>
        
        <div className="mt-3 pt-3 border-t border-slate-700/30">
          <div className="flex items-center justify-between text-xs">
            <span className="text-muted-foreground/60">Region: us-east-1</span>
            <span className="text-muted-foreground/60">
              {new Date().toLocaleTimeString('en-GB', { 
                hour: '2-digit', 
                minute: '2-digit', 
                hour12: false 
              })}
            </span>
          </div>
        </div>
      </div>

      {/* Amazon Redshift Card */}
      <div className="bg-slate-800/50 rounded-lg border border-slate-700 p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Database className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-medium text-foreground">Amazon Redshift</h3>
          </div>
          {getStatusBadge(redshiftStatus)}
        </div>
        
        <div className="space-y-3">
          {databaseMetrics.length > 0 ? (
            databaseMetrics.map((metric) => {
              const IconComponent = getMetricIcon(metric.label, metric.id);
              return (
                <div key={metric.id} className="flex items-center justify-between group">
                  <div className="flex items-center gap-2 min-w-0">
                    <IconComponent className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                    <span className="text-xs text-muted-foreground truncate" title={`${metric.description || ''}${metric.details ? ` - ${metric.details}` : ''}`}>
                      {metric.label}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 flex-shrink-0">
                    {getStatusIcon(metric.status)}
                    <span className={`text-xs font-medium ${
                      metric.status === 'healthy' ? 'text-green-400' :
                      metric.status === 'warning' || metric.status === 'degraded' ? 'text-yellow-400' : 'text-red-400'
                    }`}>
                      {metric.value}
                    </span>
                  </div>
                </div>
              );
            })
          ) : (
            <p className="text-xs text-muted-foreground/60 italic py-2">
              No Redshift metrics available. API may not be configured.
            </p>
          )}
        </div>
        
        <div className="mt-3 pt-3 border-t border-slate-700/30">
          <div className="flex items-center justify-between text-xs">
            <span className="text-muted-foreground/60">{clusterName}</span>
            <span className="text-muted-foreground/60">{nodeDetails}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
