import { useState, useEffect } from "react";
import { Card } from "./ui/card";
import { Badge } from "./ui/badge";
import { 
  Activity,
  Database, 
  Zap,
  Server, 
  Clock,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Loader2,
  HardDrive,
  Link,
  BarChart3,
  RefreshCw,
  Brain,
  Shield,
  Cpu,
  Users,
  Timer,
  Layers,
  PlayCircle,
  AlertCircle
} from "lucide-react";

interface SystemMetric {
  id: string;
  label: string;
  value: string;
  status: 'healthy' | 'warning' | 'error' | 'degraded' | 'down';
  icon?: any;
  description: string;
}

interface DatabaseMetric {
  id: string;
  label: string;
  value: string;
  status: 'healthy' | 'warning' | 'error' | 'degraded' | 'down';
  icon?: any;
  description: string;
  details?: string;
}

interface SystemHealthDashboardProps {
  systemMetrics?: SystemMetric[];
  databaseMetrics?: DatabaseMetric[];
}

// Icon mapping: Maps icon names (strings) from API to actual icon components
const ICON_MAP: Record<string, any> = {
  'Activity': Activity,
  'Database': Database,
  'Zap': Zap,
  'Server': Server,
  'Clock': Clock,
  'TrendingUp': TrendingUp,
  'AlertTriangle': AlertTriangle,
  'CheckCircle': CheckCircle,
  'Loader2': Loader2,
  'HardDrive': HardDrive,
  'Link': Link,
  'BarChart3': BarChart3,
  'RefreshCw': RefreshCw,
  'Brain': Brain,
  'Shield': Shield,
  'Cpu': Cpu,
  'Users': Users,
  'Timer': Timer,
  'Layers': Layers,
  'PlayCircle': PlayCircle,
  'AlertCircle': AlertCircle,
};

// Helper function to get icon component from API data
// API can send: icon name (string), icon component (already imported), or nothing (use default)
const getIconComponent = (icon: any, defaultIcon: any = Server): any => {
  if (!icon) return defaultIcon;
  
  // If it's already a component (shouldn't happen from API, but handle it)
  if (typeof icon === 'function') return icon;
  
  // If it's a string, look it up in the icon map
  if (typeof icon === 'string') {
    return ICON_MAP[icon] || defaultIcon;
  }
  
  return defaultIcon;
};

export function SystemHealthDashboard({ systemMetrics = [], databaseMetrics = [] }: SystemHealthDashboardProps) {
  // Use API data only - no hardcoded fallback
  const [metrics, setMetrics] = useState<SystemMetric[]>(systemMetrics);
  const [dbMetrics, setDbMetrics] = useState<DatabaseMetric[]>(databaseMetrics);

  // Update metrics when props change
  useEffect(() => {
    if (systemMetrics.length > 0) {
      setMetrics(systemMetrics);
    }
  }, [systemMetrics]);

  useEffect(() => {
    if (databaseMetrics.length > 0) {
      setDbMetrics(databaseMetrics);
    }
  }, [databaseMetrics]);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle className="w-3 h-3 text-green-400" />;
      case 'warning':
        return <AlertTriangle className="w-3 h-3 text-yellow-400" />;
      case 'error':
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
        return 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20';
      case 'error':
        return 'bg-red-400/10 text-red-400 border-red-400/20';
      default:
        return 'bg-green-400/10 text-green-400 border-green-400/20';
    }
  };

  const overallHealth = [...metrics, ...dbMetrics].every(m => m.status === 'healthy') ? 'healthy' : 
                       [...metrics, ...dbMetrics].some(m => m.status === 'error') ? 'error' : 'warning';

  const bedrockHealth = metrics.every(m => m.status === 'healthy') ? 'healthy' : 
                       metrics.some(m => m.status === 'error') ? 'error' : 'warning';

  const redshiftHealth = dbMetrics.every(m => m.status === 'healthy') ? 'healthy' : 
                        dbMetrics.some(m => m.status === 'error') ? 'error' : 'warning';

  // Show empty state if no data
  if (metrics.length === 0 && dbMetrics.length === 0) {
    return (
      <Card className="p-4 bg-card/50 border-border/50">
        <div className="flex items-center gap-2 mb-3">
          <Loader2 className="w-4 h-4 animate-spin text-primary" />
          <h3 className="text-sm font-medium text-foreground">AWS Health</h3>
        </div>
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground/60 italic">
            No system metrics available. Waiting for API response...
          </p>
        </div>
      </Card>
    );
  }

  return (
      <Card className="p-4 bg-card/50 border-border/50">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
          <Server className="w-4 h-4 text-primary" />
          <h3 className="text-sm font-medium text-foreground">AWS Health</h3>
        </div>
        <Badge className={getStatusColor(overallHealth)}>
          {getStatusIcon(overallHealth)}
          <span className="ml-1 capitalize">{overallHealth}</span>
        </Badge>
      </div>
      
      <div className="space-y-4">
        {/* Bedrock Metrics */}
        {metrics.length > 0 && (
          <div>
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Brain className="w-3 h-3 text-muted-foreground" />
                <span className="text-xs font-medium text-foreground">Bedrock</span>
          </div>
              <Badge className={getStatusColor(bedrockHealth)} variant="outline">
            {getStatusIcon(bedrockHealth)}
            <span className="ml-1 capitalize">{bedrockHealth}</span>
          </Badge>
        </div>
        
        <div className="space-y-3">
          {metrics.map((metric) => {
            const IconComponent = getIconComponent(metric.icon, Server);
            return (
              <div key={metric.id} className="flex items-center justify-between group">
                <div className="flex items-center gap-2 min-w-0">
                  <IconComponent className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                      <div className="min-w-0">
                        <p className="text-xs text-foreground truncate">{metric.label}</p>
                        <p className="text-xs text-muted-foreground/60 truncate">{metric.description}</p>
                      </div>
                </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span className="text-xs font-medium text-foreground">{metric.value}</span>
                  {getStatusIcon(metric.status)}
                </div>
              </div>
            );
          })}
        </div>
          </div>
        )}

        {/* Redshift Metrics */}
        {dbMetrics.length > 0 && (
          <div>
            <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
                <Database className="w-3 h-3 text-muted-foreground" />
                <span className="text-xs font-medium text-foreground">Redshift</span>
          </div>
              <Badge className={getStatusColor(redshiftHealth)} variant="outline">
            {getStatusIcon(redshiftHealth)}
            <span className="ml-1 capitalize">{redshiftHealth}</span>
          </Badge>
        </div>
        
        <div className="space-y-3">
              {dbMetrics.map((metric) => {
            const IconComponent = getIconComponent(metric.icon, Database);
            return (
              <div key={metric.id} className="flex items-center justify-between group">
                <div className="flex items-center gap-2 min-w-0">
                  <IconComponent className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                      <div className="min-w-0">
                        <p className="text-xs text-foreground truncate">{metric.label}</p>
                        <p className="text-xs text-muted-foreground/60 truncate">{metric.description}</p>
                        {metric.details && (
                          <p className="text-xs text-muted-foreground/50 truncate">{metric.details}</p>
                        )}
                      </div>
                </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <span className="text-xs font-medium text-foreground">{metric.value}</span>
                  {getStatusIcon(metric.status)}
                </div>
              </div>
            );
          })}
        </div>
          </div>
        )}
        </div>
      </Card>
  );
}
