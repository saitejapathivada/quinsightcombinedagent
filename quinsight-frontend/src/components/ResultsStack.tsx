import { useState, useEffect } from "react";
// UI components for future use (status badges, cards for insights, etc.)
// @ts-expect-error - These components are kept for future UI enhancements
import { Card } from "./ui/card";
// @ts-expect-error - Badge component kept for future status indicators
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "./ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
// Chart types for future use when API sends different visualization types
// @ts-expect-error - These imports are kept for future use when API provides different chart types
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, ComposedChart, Line, LineChart, ScatterChart, Scatter, AreaChart, Area, Label, LabelList, ReferenceLine } from "recharts";
// Icons currently in use
import { Save, FileSpreadsheet, FileImage, FileText, Link, Mail, MessageCircle, ThumbsUp, ThumbsDown, Share2, Info, Code, DollarSign, TrendingDown, Hash, BarChart3, TrendingUp } from "lucide-react";
// Icons kept for future features (trends, status indicators, metrics, etc.)
// @ts-expect-error - These icons are kept for future UI enhancements
import { AlertCircle, CheckCircle, Target, Users, Calendar, Clock, Calculator, MapPin, Download } from "lucide-react";
// formatAxisValue kept for future dynamic axis formatting
// @ts-expect-error - formatAxisValue is kept for future use when field type is unknown
import { formatCurrency, formatNumber, formatPercentage, isCurrencyField, formatAxisValue, createCurrencyAxisFormatter, createNumberAxisFormatter, exportToExcel, exportChartToPDF, exportToPDF, generateShareableLink, copyToClipboard, generateReportSummary, shareViaEmail, shareViaTeams, shareViaSlack, parseMarkdownBold } from "./utils/formatters";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "./ui/dropdown-menu";
import { getColorForDataKey } from "../config/chartColors";
import { createFeedback, updateFeedback, deleteFeedback, getActiveRoleName } from "../services/feedback";
import { ConversationVisualization } from "./ConversationVisualization";

interface ResultsStackProps {
  isVisible: boolean;
  query: string;
  onSaveQuery: (query: string) => void;
  // API data - if provided, will be used instead of mock data
  apiData?: {
    sqlQuery: string;
    tableData: any[];
    summary: any;
    visualization?: {
      status: string;
      kpis?: Array<{
        label: string;
        value: string;
        icon: string;
        trend: string | null;
        status?: string; // v2: status indicator (e.g., "critical")
        subtitle?: string; // v2: additional subtitle text
      }>;
      data?: {
        columns: string[];
        rows: any[];
      };
    visualization?: {
        type: string;
        title: string;
        chart_data: {
          // v2 format: data array with dataKeys
          data?: Array<Record<string, any>>;
          dataKeys?: Array<{
            key: string;
            name: string;
            type?: string; // 'bar', 'line', 'area' for composed_chart
            stroke?: string;
            strokeWidth?: number;
            fill?: string;
            stackId?: string; // For stacked bar charts
          }>;
          xAxisKey?: string;
          xAxisLabel?: string;
          yAxisLabel?: string;
          stackId?: string; // For stacked bar charts
          nameKey?: string; // For pie/donut charts - key for segment names
          valueKey?: string; // For pie/donut charts - key for segment values
          // Legacy format (for backward compatibility)
          labels?: string[];
          datasets?: Array<{
            label: string;
            data: number[];
            borderColor?: string;
            backgroundColor?: string;
            fill?: boolean;
            tension?: number;
            pointRadius?: number;
            pointHoverRadius?: number;
            pointBackgroundColor?: string;
            pointBorderColor?: string;
            pointBorderWidth?: number;
          }>;
        };
        // v2: gradients array for chart gradients
        gradients?: Array<{
          id: string;
          type: 'linear' | 'radial';
          x1?: string;
          y1?: string;
          x2?: string;
          y2?: string;
          stops: Array<{
            offset: string;
            stopColor: string;
            stopOpacity: number;
          }>;
        }>;
        // v2: reference lines for charts
        referenceLines?: Array<{
          type: 'horizontal' | 'vertical';
          value: number;
          label?: string;
          stroke?: string;
          strokeDasharray?: string;
          strokeWidth?: number;
        }>;
        config?: any;
        alternative_views?: Array<{
          type: string;
          description: string;
        }>;
      };
      // Alternative path: backend may send chart data as 'chart' instead of 'visualization'
      chart?: {
        type: string;
        title: string;
        chart_data: {
          data?: Array<Record<string, any>>;
          dataKeys?: Array<{
            key: string;
            name: string;
            type?: string;
            stroke?: string;
            strokeWidth?: number;
            fill?: string;
            stackId?: string;
          }>;
          xAxisKey?: string;
          xAxisLabel?: string;
          yAxisLabel?: string;
          stackId?: string;
          nameKey?: string;
          valueKey?: string;
          labels?: string[];
          datasets?: Array<{
            label: string;
            data: number[];
            borderColor?: string;
            backgroundColor?: string;
            fill?: boolean;
            tension?: number;
            pointRadius?: number;
            pointHoverRadius?: number;
            pointBackgroundColor?: string;
            pointBorderColor?: string;
            pointBorderWidth?: number;
          }>;
        };
        gradients?: Array<{
          id: string;
          type: 'linear' | 'radial';
          x1?: string;
          y1?: string;
          x2?: string;
          y2?: string;
          stops: Array<{
            offset: string;
            stopColor: string;
            stopOpacity: number;
          }>;
        }>;
        referenceLines?: Array<{
          type: 'horizontal' | 'vertical';
          value: number;
          label?: string;
          stroke?: string;
          strokeDasharray?: string;
          strokeWidth?: number;
        }>;
        config?: any;
        alternative_views?: Array<{
          type: string;
          description: string;
        }>;
      };
      insights?: {
        key_findings?: string[];
        strategic_analysis?: string[];
        recommendations?: Array<{
          category: string;
          text: string;
          color: string;
          // v2: enhanced recommendations
          priority?: 'high' | 'medium' | 'low';
          metrics?: {
            impact?: string;
            deviation?: string;
          };
          actions?: string[];
        }>;
      };
      metadata?: {
        row_count?: number;
        column_count?: number;
        columns?: string[];
        chart_reasoning?: string;
        question_id?: string;
        source?: string;
      };
    };
    // Root-level insights object (backend sends insights at root level, not nested in visualization)
    insights?: {
      key_findings?: string[];
      strategic_analysis?: string[];
      recommendations?: Array<{
        category: string;
        text: string;
        color: string;
        why?: string;
        priority?: 'high' | 'medium' | 'low';
        metrics?: {
          impact?: string;
          deviation?: string;
        };
        actions?: string[];
      }>;
    };
    // Message for conversational responses (when no structured data is returned)
    message?: string;
  };
  // Tab states for progressive rendering (blinking indicators)
  tabStates?: {
    query: { status: 'pending' | 'processing' | 'complete'; data: any };
    data: { status: 'pending' | 'processing' | 'complete'; data: any };
    visualization: { status: 'pending' | 'processing' | 'complete'; data: any };
    insights: { status: 'pending' | 'processing' | 'complete'; data: any };
  };
}

type SentimentType = 'positive' | 'negative' | null;

// Color scheme matching the reference image - using CSS variables
// Available for future use when API doesn't provide colors
// @ts-expect-error - This constant is kept for future use
const CHART_COLORS = [
  '#8B5CF6',  // Purple - Primary color from reference
  '#22D3EE',  // Cyan - Secondary color from reference
  '#3B82F6',  // Blue 
  '#EC4899',  // Pink
  '#10B981',  // Green
];

// Area chart specific colors for timeseries
const AREA_COLORS = {
  primary: '#3B82F6',    // Beautiful blue for timeseries
  secondary: '#F59E0B',  // Warm orange for timeseries  
  tertiary: '#10B981',   // Green for timeseries
  purple: '#8B5CF6',     // Purple for timeseries
  cyan: '#22D3EE',       // Cyan for timeseries
};

// Gradient definitions for charts
const CHART_GRADIENT_DEFINITIONS = (
  <defs>
    {/* Area chart gradients for timeseries */}
    <linearGradient id="areaBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.primary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.primary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaOrange" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.secondary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.secondary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaGreen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.tertiary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.tertiary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaPurple" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.purple} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.purple} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaCyan" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.cyan} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.cyan} stopOpacity={0.05} />
    </linearGradient>

    {/* Vertical bar chart gradients - enhanced with transparency like area charts */}
    <linearGradient id="purpleBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#8B5CF6" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#A78BFA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#C4B5FD" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="cyanBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#22D3EE" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#67E8F9" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#A5F3FC" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="blueBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#3B82F6" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#60A5FA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#93C5FD" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="pinkBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#EC4899" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#F472B6" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#F9A8D4" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="greenBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#10B981" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#34D399" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#6EE7B7" stopOpacity={0.9} />
    </linearGradient>

    {/* Target bars (background) - muted colors with low opacity */}
    <linearGradient id="targetBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#6B7280" stopOpacity={0.2} />
      <stop offset="50%" stopColor="#9CA3AF" stopOpacity={0.3} />
      <stop offset="100%" stopColor="#D1D5DB" stopOpacity={0.4} />
    </linearGradient>

    {/* Donut chart gradients - radial gradients for segments */}
    <radialGradient id="donutPurple" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#C4B5FD" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#A78BFA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#8B5CF6" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#A5F3FC" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#67E8F9" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#22D3EE" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutBlue" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#93C5FD" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#60A5FA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#3B82F6" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutPink" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#F9A8D4" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#F472B6" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#EC4899" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutGreen" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#6EE7B7" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#34D399" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#10B981" stopOpacity={0.7} />
    </radialGradient>
  </defs>
);

// @ts-expect-error - Kept for potential future use
const VERTICAL_BAR_GRADIENTS = [
  "url(#purpleBarGradient)",
  "url(#cyanBarGradient)",
  "url(#blueBarGradient)",
  "url(#pinkBarGradient)",
  "url(#greenBarGradient)"
];

// Enhanced donut chart gradients with transparency and depth
// @ts-expect-error - Kept for potential future use
const DONUT_GRADIENTS = [
  "url(#donutPurple)",
  "url(#donutCyan)",
  "url(#donutBlue)",
  "url(#donutPink)",
  "url(#donutGreen)"
];

// REMOVED: All mock data generation functions
// All data now comes from backend API
// If API data is not available, an empty state is shown

export { ResultsStack };

// Tab Status Indicator Component - shows blinking/complete dots
// forceProcessing: when true, always show processing state (used when data hasn't arrived yet)
const TabStatusIndicator = ({ status, forceProcessing = false }: { status: 'pending' | 'processing' | 'complete'; forceProcessing?: boolean }) => {
  const effectiveStatus = forceProcessing ? 'processing' : status;

  if (effectiveStatus === 'complete') {
    return (
      <span
        style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#4ade80', display: 'inline-block', flexShrink: 0 }}
      />
    );
  }
  if (effectiveStatus === 'processing') {
    // Yellow blinking dot for processing state - using same pattern as green pulse
    return (
      <div
        className="w-2 h-2 rounded-full animate-pulse"
        style={{ backgroundColor: '#eab308', flexShrink: 0 }}
      />
    );
  }
  // pending - gray dot
  return (
    <span
      style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#64748b', display: 'inline-block', flexShrink: 0 }}
    />
  );
};

export default function ResultsStack({ isVisible, query, onSaveQuery, apiData, tabStates }: ResultsStackProps) {
  console.log('[ResultsStack] Component rendering, isVisible:', isVisible, 'query:', query?.substring(0, 50), 'tabStates:', tabStates);

  const [activeTab, setActiveTab] = useState("data");
  const [sentiment, setSentiment] = useState<SentimentType>(null);
  const [feedbackId, setFeedbackId] = useState<string | null>(null);
  const [isFeedbackLoading, setIsFeedbackLoading] = useState(false);

  // Reset feedback state when query changes (new question is asked)
  useEffect(() => {
    setSentiment(null);
    setFeedbackId(null);
  }, [query]);

  if (!isVisible || !query) {
    console.log('[ResultsStack] Early return - not visible or no query');
    return null;
  }

  // Progressive rendering: show loading state if tabStates is provided (even without apiData)
  // This allows the output card to appear immediately with loading skeletons
  if (!apiData && !tabStates) {
    console.log('[ResultsStack] Early return - no apiData and no tabStates');
    return null;
  }

  // If we have tabStates but no apiData, we're in progressive loading mode
  const isLoadingMode = !apiData && !!tabStates;

  // Only log apiData details if apiData exists
  if (apiData) {
    console.log('[ResultsStack] apiData received:', {
      hasVisualization: !!apiData.visualization,
      hasNestedVisualization: !!apiData.visualization?.visualization,
      hasChart: !!apiData.visualization?.chart,
      chartType: apiData.visualization?.chart?.type || apiData.visualization?.visualization?.type,
      hasChartData: !!(apiData.visualization?.chart?.chart_data || apiData.visualization?.visualization?.chart_data),
      chartDataKeys: Object.keys(apiData.visualization?.chart?.chart_data || apiData.visualization?.visualization?.chart_data || {}),
      chartDataLength: (apiData.visualization?.chart?.chart_data?.data || apiData.visualization?.visualization?.chart_data?.data)?.length,
      tableDataLength: apiData.tableData?.length,
      apiDataKeys: Object.keys(apiData || {})
    });
  } else {
    console.log('[ResultsStack] Progressive loading mode - no apiData yet, tabStates:', tabStates);
  }

  // Check if we have data (safe access with optional chaining)
  const hasData = apiData?.tableData && Array.isArray(apiData.tableData) && apiData.tableData.length > 0 && apiData.tableData[0];

  // Extract axis labels from config (supports both new and old formats)
  // Support both visualization.visualization and visualization.chart paths
  // @ts-expect-error - Kept for potential future use
  const getXAxisLabel = () => {
    const config = apiData?.visualization?.visualization?.config || apiData?.visualization?.chart?.config;
    // Try new format first: config.xAxis.label.value
    if (config?.xAxis?.label?.value) {
      return config.xAxis.label.value;
    }
    // Fallback to old format: config.scales.x.title.text
    if (config?.scales?.x?.title?.text) {
      return config.scales.x.title.text;
    }
    return '';
  };

  // @ts-expect-error - Kept for potential future use
  const getYAxisLabel = () => {
    const config = apiData?.visualization?.visualization?.config || apiData?.visualization?.chart?.config;
    // Try new format first: config.yAxis.label.value
    if (config?.yAxis?.label?.value) {
      return config.yAxis.label.value;
    }
    // Fallback to old format: config.scales.y.title.text
    if (config?.scales?.y?.title?.text) {
      return config.scales.y.title.text;
    }
    return '';
  };

  // Use API data only (with safe access for loading mode)
  // Support both visualization.visualization and visualization.chart paths from backend
  const chartData = apiData?.visualization?.visualization || apiData?.visualization?.chart;

  if (chartData) {
    console.log('[ResultsStack] Extracted chartData:', {
      chartDataExists: !!chartData,
      chartDataType: chartData?.type,
      chartDataTitle: chartData?.title,
      hasChartData: !!chartData?.chart_data,
      chartDataInnerKeys: Object.keys(chartData?.chart_data || {}),
      chartDataInnerDataLength: chartData?.chart_data?.data?.length,
      firstDataPoint: chartData?.chart_data?.data?.[0]
    });
  }

  const data = {
    type: chartData?.type || 'default',
    tableData: apiData?.tableData || [], // Ensure it's always an array
    summary: apiData?.summary
  };

  const sqlQuery = apiData?.sqlQuery || '';
  const visualization = apiData?.visualization;

  // Merge insights from both visualization.insights AND root-level apiData.insights
  // Backend sends insights at root level (apiData.insights), not nested in visualization
  // Use same defensive parsing as conversation mode (App.tsx lines 1086-1097)
  const rawInsights = apiData?.insights;
  const rawVizInsights = visualization?.insights;

  // Type guard: check if object and not array (matches conversation mode)
  const insightsData = (typeof rawInsights === 'object' && !Array.isArray(rawInsights))
    ? rawInsights as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] }
    : {} as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] };

  const vizInsights = (typeof rawVizInsights === 'object' && !Array.isArray(rawVizInsights))
    ? rawVizInsights as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] }
    : {} as { key_findings?: any[]; strategic_analysis?: any[]; recommendations?: any[] };

  const mergedInsights = {
    key_findings: insightsData.key_findings || vizInsights.key_findings || [],
    strategic_analysis: insightsData.strategic_analysis || vizInsights.strategic_analysis || [],
    recommendations: insightsData.recommendations || vizInsights.recommendations || []
  };

  // Check if this is a message-only response (conversational response with no structured data)
  const hasInsights = mergedInsights.key_findings.length > 0 ||
                      mergedInsights.strategic_analysis.length > 0 ||
                      mergedInsights.recommendations.length > 0;
  const hasVisualization = !!chartData;
  const isMessageOnly = apiData?.message &&
                        !hasData &&
                        !hasVisualization &&
                        !hasInsights &&
                        (!apiData?.sqlQuery ||
                         apiData?.sqlQuery === '-- SQL query will be generated by backend' ||
                         apiData?.sqlQuery === 'not_called');

  // Icon mapping for KPIs
  const getKpiIcon = (iconName: string) => {
    const iconMap: Record<string, React.ReactNode> = {
      'dollar-sign': <DollarSign className="w-5 h-5" />,
      'trending-down': <TrendingDown className="w-5 h-5" />,
      'trending-up': <TrendingUp className="w-5 h-5" />,
      'hash': <Hash className="w-5 h-5" />,
      'bar-chart-2': <BarChart3 className="w-5 h-5" />,
      'calculator': <Calculator className="w-5 h-5" />,
    };
    return iconMap[iconName] || <BarChart3 className="w-5 h-5" />;
  };

  // Render gradients from v2 gradients array and generate Figma color gradients
  // @ts-expect-error - Kept for potential future use
  const renderGradients = (dataKeys?: Array<{ key: string; name: string }>) => {
    // Support both visualization.visualization and visualization.chart paths
    const gradients = chartData?.gradients;
    const figmaGradients: JSX.Element[] = [];
    
    // Generate gradients for Figma colors if dataKeys are provided (for area charts)
    if (dataKeys && dataKeys.length > 0) {
      dataKeys.forEach((dataKey, index) => {
        const figmaColor = getColorForDataKey(dataKey, index);
        const gradientId = `areaGradient-${index}`;
        figmaGradients.push(
          <linearGradient key={gradientId} id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={figmaColor} stopOpacity={0.8} />
            <stop offset="95%" stopColor={figmaColor} stopOpacity={0.05} />
          </linearGradient>
        );
      });
    }
    
    // Use backend gradients if provided, otherwise use default + Figma gradients
    if (gradients && gradients.length > 0) {
      return (
        <defs>
          {gradients.map((gradient) => {
            if (gradient.type === 'linear') {
              return (
                <linearGradient
                  key={gradient.id}
                  id={gradient.id}
                  x1={gradient.x1 || '0'}
                  y1={gradient.y1 || '0'}
                  x2={gradient.x2 || '0'}
                  y2={gradient.y2 || '1'}
                >
                  {gradient.stops.map((stop, idx) => (
                    <stop
                      key={idx}
                      offset={stop.offset}
                      stopColor={stop.stopColor}
                      stopOpacity={stop.stopOpacity}
                    />
                  ))}
                </linearGradient>
              );
            } else if (gradient.type === 'radial') {
              return (
                <radialGradient
                  key={gradient.id}
                  id={gradient.id}
                  cx={gradient.x1 || '50%'}
                  cy={gradient.y1 || '50%'}
                  r={gradient.x2 || '50%'}
                >
                  {gradient.stops.map((stop, idx) => (
                    <stop
                      key={idx}
                      offset={stop.offset}
                      stopColor={stop.stopColor}
                      stopOpacity={stop.stopOpacity}
                    />
                  ))}
                </radialGradient>
              );
            }
            return null;
          })}
          {figmaGradients}
        </defs>
      );
    }
    
    // Fallback: default gradients + Figma gradients
    return (
      <>
        {CHART_GRADIENT_DEFINITIONS}
        {figmaGradients.length > 0 && <defs>{figmaGradients}</defs>}
      </>
    );
  };

  // Render reference lines from v2 referenceLines array
  // Support both visualization.visualization and visualization.chart paths
  // @ts-expect-error - Kept for potential future use
  const renderReferenceLines = () => {
    const referenceLines = chartData?.referenceLines;
    if (!referenceLines || referenceLines.length === 0) {
      return null;
    }
    
    return referenceLines.map((refLine, idx) => {
      if (refLine.type === 'horizontal') {
        return (
          <ReferenceLine
            key={`ref-${idx}`}
            y={refLine.value}
            stroke={refLine.stroke || '#f59e0b'}
            strokeDasharray={refLine.strokeDasharray || '5 5'}
            strokeWidth={refLine.strokeWidth || 2}
            label={{ 
              value: refLine.label || '', 
              position: 'right',
              fill: refLine.stroke || '#f59e0b',
              fontSize: 11
            }}
          />
        );
      } else if (refLine.type === 'vertical') {
        return (
          <ReferenceLine
            key={`ref-${idx}`}
            x={refLine.value}
            stroke={refLine.stroke || '#f59e0b'}
            strokeDasharray={refLine.strokeDasharray || '5 5'}
            strokeWidth={refLine.strokeWidth || 2}
            label={{ 
              value: refLine.label || '', 
              position: 'top',
              fill: refLine.stroke || '#f59e0b',
              fontSize: 11
            }}
          />
        );
      }
      return null;
    });
  };

  // Feedback handlers
  const handleLikeClick = async () => {
    if (isFeedbackLoading) return;
    
    try {
      setIsFeedbackLoading(true);
      
      if (sentiment === 'positive' && feedbackId) {
        // Already liked - delete feedback
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        await deleteFeedback(feedbackId, activeRole);
        setSentiment(null);
        setFeedbackId(null);
      } else if (sentiment === 'negative' && feedbackId) {
        // Currently disliked - update to like
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        const response = await updateFeedback(feedbackId, {
          feedback: 'like',
          activeRole,
        });
        
        setSentiment('positive');
        setFeedbackId(response.feedback_id || feedbackId);
      } else {
        // No feedback yet - create new like
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        const insights = mergedInsights.key_findings?.join(' ') ||
                        mergedInsights.recommendations?.map((r: any) => r.text).join(' ') ||
                        undefined;

        const response = await createFeedback({
          feedback: 'like',
          question: query,
          query: sqlQuery,
          data: apiData?.tableData || [],
          activeRole,
          visualization: chartData || undefined,
          insights,
        });
        
        setSentiment('positive');
        setFeedbackId(response.feedback_id || null);
      }
    } catch (error) {
      console.error('Error handling like feedback:', error);
      // Don't show errors to user as per requirements
    } finally {
      setIsFeedbackLoading(false);
    }
  };

  const handleDislikeClick = async () => {
    if (isFeedbackLoading) return;
    
    try {
      setIsFeedbackLoading(true);
      
      if (sentiment === 'negative' && feedbackId) {
        // Already disliked - delete feedback
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        await deleteFeedback(feedbackId, activeRole);
        setSentiment(null);
        setFeedbackId(null);
      } else if (sentiment === 'positive' && feedbackId) {
        // Currently liked - update to dislike
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        const response = await updateFeedback(feedbackId, {
          feedback: 'dislike',
          activeRole,
        });
        
        setSentiment('negative');
        setFeedbackId(response.feedback_id || feedbackId);
      } else {
        // No feedback yet - create new dislike
        const activeRole = await getActiveRoleName();
        if (!activeRole) {
          console.error('No active role found for feedback');
          return;
        }
        
        const insights = mergedInsights.key_findings?.join(' ') ||
                        mergedInsights.recommendations?.map((r: any) => r.text).join(' ') ||
                        undefined;

        const response = await createFeedback({
          feedback: 'dislike',
          question: query,
          query: sqlQuery,
          data: apiData?.tableData || [],
          activeRole,
          visualization: chartData || undefined,
          insights,
        });
        
        setSentiment('negative');
        setFeedbackId(response.feedback_id || null);
      }
    } catch (error) {
      console.error('Error handling dislike feedback:', error);
      // Don't show errors to user as per requirements
    } finally {
      setIsFeedbackLoading(false);
    }
  };

  // Transform API data format to ConversationVisualization expected format
  // API sends: [{ publisher: 'ABC', shipped_leads: 123 }] with xAxisKey: 'publisher'
  // ConversationVisualization expects: [{ name: 'ABC', shipped_leads: 123 }] (needs 'name' key for x-axis)
  const transformDataForVisualization = (
    data: any[],
    xAxisKey?: string,
    _dataKeys?: Array<{ key: string; name: string }> // Reserved for future value key mapping
  ): any[] => {
    if (!data || data.length === 0) return [];

    // If data already has 'name' key, return as-is
    if (data[0] && 'name' in data[0]) {
      return data;
    }

    // Determine the key to use for 'name' (x-axis label)
    const labelKey = xAxisKey ||
      Object.keys(data[0]).find(k => typeof data[0][k] === 'string') ||
      Object.keys(data[0])[0];

    console.log('[transformDataForVisualization] Using labelKey:', labelKey, 'from xAxisKey:', xAxisKey);

    return data.map(item => {
      const transformed: Record<string, any> = {
        name: item[labelKey] || 'Unknown'
      };

      // Copy all other values (preserving their original keys)
      Object.keys(item).forEach(key => {
        if (key !== labelKey) {
          transformed[key] = item[key];
        }
      });

      return transformed;
    });
  };

  // Generate dynamic chart based on data type and content
  const renderVisualization = () => {
    console.log('[renderVisualization] Called, chartData:', {
      exists: !!chartData,
      type: chartData?.type,
      hasChartData: !!chartData?.chart_data,
      chartDataLength: chartData?.chart_data?.data?.length
    });

    // Check if we have chart data from API visualization
    // chartData (defined earlier) supports both visualization.visualization and visualization.chart paths
    console.log('[renderVisualization] Checking chartData?.chart_data:', {
      chartDataExists: !!chartData,
      chartDataChartDataExists: !!chartData?.chart_data,
      chartDataType: chartData?.type
    });

    if (chartData?.chart_data) {
      const chartInnerData = chartData.chart_data;
      const chartType = chartData.type;
      const config = chartData.config || {};

      console.log('[renderVisualization] Processing chart:', {
        chartType,
        chartInnerDataKeys: Object.keys(chartInnerData),
        hasData: !!chartInnerData.data,
        dataLength: chartInnerData.data?.length,
        firstItem: chartInnerData.data?.[0]
      });
      
      // Handle "table" type - show data table instead of chart
      if (chartType === 'table') {
        // For table type, show the actual data table
        // The chart_data contains the data to display
        const tableRows = chartInnerData.data || apiData?.tableData || [];
        const columns = visualization?.data?.columns || Object.keys(tableRows[0] || {});
        
        if (tableRows.length === 0) {
          return <div className="text-slate-400 text-center py-8">No data available</div>;
        }
        
        return (
          <div className="w-full">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Data Table'}
            </h3>
            <div className="bg-slate-800/50 rounded-lg border border-slate-700 overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    {columns.map((col: string) => (
                      <TableHead key={col} className="text-slate-300 font-semibold">
                        {col.charAt(0).toUpperCase() + col.slice(1).replace(/_/g, ' ')}
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tableRows.map((row: any, idx: number) => (
                    <TableRow key={idx}>
                      {columns.map((col: string) => (
                        <TableCell key={col} className="text-slate-200">
                          {typeof row[col] === 'number' 
                            ? isCurrencyField(col) 
                              ? formatCurrency(row[col])
                              : formatNumber(row[col])
                            : String(row[col] || '')}
                        </TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>
        );
      }

      // Use ConversationVisualization for all chart types (unified with conversation mode)
      // Transform dashboard data format to ConversationVisualization expected format
      if (chartInnerData.data && chartInnerData.data.length > 0) {
        // Transform data to have 'name' key for x-axis labels
        const transformedChartData = transformDataForVisualization(
          chartInnerData.data,
          chartInnerData.xAxisKey,
          chartInnerData.dataKeys
        );

        const conversationData = {
          type: chartType,
          chartData: transformedChartData,
          config: config
        };

        console.log('[renderVisualization] Rendering ConversationVisualization with:', {
          type: conversationData.type,
          chartDataLength: conversationData.chartData?.length,
          firstItem: conversationData.chartData?.[0],
          originalFirstItem: chartInnerData.data?.[0],
          configKeys: Object.keys(conversationData.config || {})
        });

        console.log('[renderVisualization] ABOUT TO RENDER ConversationVisualization - chartType:', chartType);

        return (
          <div className="w-full" id="chart-container">
            {chartData?.title && (
              <h3 className="text-lg font-semibold text-slate-200 mb-4">
                {chartData.title}
              </h3>
            )}
            <ConversationVisualization
              query={query}
              data={conversationData}
            />
          </div>
        );
      }

      // No data available in chart_data
      return <div className="text-slate-400 text-center py-8">No data available</div>;
    }

    // Default bar chart for other data types (fallback when no chart_data from API)
    // Use ConversationVisualization for fallback too
    const tableData = data.tableData;

    // Safety check: ensure tableData exists and has at least one element
    if (!tableData || !Array.isArray(tableData) || tableData.length === 0 || !tableData[0]) {
      return <div className="text-slate-400 text-center py-8">No data available</div>;
    }

    // Transform tableData to ConversationVisualization format
    const firstDataKey = Object.keys(tableData[0]).find(key =>
      typeof tableData[0][key] === 'number' && key !== 'volume'
    );

    if (!firstDataKey) {
      return <div className="text-slate-400 text-center py-8">No data available</div>;
    }

    // Prepare data for ConversationVisualization
    const labelKey = Object.keys(tableData[0]).find(k => typeof tableData[0][k] === 'string') || Object.keys(tableData[0])[0];
    const fallbackChartData = tableData.slice(0, 20).map((item: any) => ({
      name: item[labelKey] || 'Unknown',
      value: item[firstDataKey] || 0
    }));

    const fallbackData = {
      type: 'bar',
      chartData: fallbackChartData,
      config: {}
    };

    return (
      <div className="w-full" id="chart-container">
        <ConversationVisualization
          query={query}
          data={fallbackData}
        />
      </div>
    );
  };

  // Generate insights based on data type
  const generateInsights = () => {
    // Use merged insights (from visualization.insights or root-level apiData.insights)
    if (mergedInsights.key_findings && mergedInsights.key_findings.length > 0) {
      return mergedInsights.key_findings;
    }
    
    // If no data, don't generate fallback insights
    if (!hasData) {
      return [];
    }
    
    // Fallback to generated insights (only when data exists)
    const insights = [];
    
    if (data.type === 'demographics' && data.summary) {
      insights.push(
        `${data.summary.bestPerformer} shows the highest media margin at ${formatPercentage(data.tableData.find((item: any) => item.demographic === data.summary.bestPerformer)?.mediaMargin || 0)}.`,
        `${data.summary.worstPerformer} has the lowest performance with ${formatPercentage(data.tableData.find((item: any) => item.demographic === data.summary.worstPerformer)?.mediaMargin || 0)} media margin.`,
        `Credit score and income levels are key drivers, with excellent credit customers showing ${((data.tableData[0]?.mediaMargin || 0) - (data.tableData[data.tableData.length - 1]?.mediaMargin || 0)).toFixed(1)}% higher margins than poor credit segments.`,
        `Average debt amount correlates inversely with performance - higher debt customers typically show lower media margins.`
      );
    } else if (data.summary) {
      const summaryKeys = Object.keys(data.summary);
      if (summaryKeys.length > 0) {
        summaryKeys.slice(0, 3).forEach(key => {
          const value = data.summary[key];
          if (typeof value === 'number') {
            insights.push(`${key.replace(/([A-Z])/g, ' $1').replace(/^./, str => str.toUpperCase())}: ${isCurrencyField(key) ? formatCurrency(value) : formatNumber(value)}`);
          }
        });
      }
    }
    
    // Only add generic fallback insights if we have data but no generated insights
    if (insights.length === 0 && hasData) {
      insights.push("Data analysis completed successfully.", "Review the data table and visualization for detailed insights.", "Consider exporting this data for further analysis.");
    }
    
    return insights;
  };

  // Generate recommendations if available
  const generateRecommendations = () => {
    if (mergedInsights.recommendations && mergedInsights.recommendations.length > 0) {
      return mergedInsights.recommendations;
    }
    return [];
  };

  return (
    <div className="bg-slate-900/50 border border-slate-700 rounded-lg">
      {/* Header with query and actions */}
      <div className="border-b border-slate-700 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <h3 className="text-slate-200 truncate max-w-md">{query}</h3>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onSaveQuery(query)}
              className="text-slate-400 hover:text-slate-200"
            >
              <Save className="w-4 h-4" />
            </Button>
            <div className="flex items-center gap-1">
              <Button
                variant={sentiment === 'positive' ? 'default' : 'ghost'}
                size="sm"
                onClick={handleLikeClick}
                disabled={isFeedbackLoading}
                className="text-slate-400 hover:text-green-400"
              >
                <ThumbsUp className="w-4 h-4" />
              </Button>
              <Button
                variant={sentiment === 'negative' ? 'default' : 'ghost'}
                size="sm"
                onClick={handleDislikeClick}
                disabled={isFeedbackLoading}
                className="text-slate-400 hover:text-red-400"
              >
                <ThumbsDown className="w-4 h-4" />
              </Button>
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="text-slate-400 hover:text-slate-200">
                  <Share2 className="w-4 h-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="bg-slate-800 border-slate-600">
                <DropdownMenuItem onClick={() => exportToExcel(data.tableData, query)} className="text-slate-200 hover:bg-slate-700">
                  <FileSpreadsheet className="w-4 h-4 mr-2" />
                  Export to Excel
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => {
                  const chartTitle = chartData?.title || query;
                  exportChartToPDF(query, chartTitle);
                }} className="text-slate-200 hover:bg-slate-700">
                  <FileImage className="w-4 h-4 mr-2" />
                  Export Chart as PNG
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => {
                  const chartTitle = chartData?.title || query;
                  exportToPDF(query, chartTitle, sqlQuery, data.tableData, visualization);
                }} className="text-slate-200 hover:bg-slate-700">
                  <FileText className="w-4 h-4 mr-2" />
                  Export to PDF
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-slate-600" />
                <DropdownMenuItem disabled className="text-slate-500 cursor-not-allowed opacity-50">
                  <Link className="w-4 h-4 mr-2" />
                  Copy Link
                </DropdownMenuItem>
                <DropdownMenuItem disabled className="text-slate-500 cursor-not-allowed opacity-50">
                  <Mail className="w-4 h-4 mr-2" />
                  Share via Email
                </DropdownMenuItem>
                <DropdownMenuItem disabled className="text-slate-500 cursor-not-allowed opacity-50">
                  <MessageCircle className="w-4 h-4 mr-2" />
                  Share to Teams
                </DropdownMenuItem>
                {/* <DropdownMenuItem onClick={() => shareViaSlack(query, generateReportSummary({ tableData: data.tableData, summary: data.summary }, query))} className="text-slate-200 hover:bg-slate-700">
                  <MessageSquare className="w-4 h-4 mr-2" />
                  Share to Slack
                </DropdownMenuItem> */}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>

      {/* Hidden chart container for export - always rendered but invisible */}
      <div data-chart-export-container style={{ position: 'absolute', left: '-9999px', visibility: 'hidden', pointerEvents: 'none', width: '100%', height: '400px' }}>
        {renderVisualization()}
      </div>

      {/* Message-only response (conversational) or Tabs (structured data) */}
      {isMessageOnly ? (
        <div className="p-6">
          <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
            <p className="text-slate-200 leading-relaxed whitespace-pre-wrap">{apiData?.message ? parseMarkdownBold(apiData.message) : ''}</p>
          </div>
        </div>
      ) : (
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <div className="border-b border-slate-700">
          <TabsList className="grid w-full grid-cols-4 bg-transparent h-12">
            <TabsTrigger value="data" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400 flex items-center justify-center gap-2">
              <span>Data</span>
              {tabStates && <TabStatusIndicator status={tabStates.data.status} forceProcessing={isLoadingMode} />}
            </TabsTrigger>
            <TabsTrigger value="visualization" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400 flex items-center justify-center gap-2">
              <span>Visualization</span>
              {tabStates && <TabStatusIndicator status={tabStates.visualization.status} forceProcessing={isLoadingMode} />}
            </TabsTrigger>
            <TabsTrigger value="insights" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400 flex items-center justify-center gap-2">
              <span>Insights</span>
              {tabStates && <TabStatusIndicator status={tabStates.insights.status} forceProcessing={isLoadingMode} />}
            </TabsTrigger>
            <TabsTrigger value="query" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400 flex items-center justify-center gap-2">
              <span>Query</span>
              {tabStates && <TabStatusIndicator status={tabStates.query.status} forceProcessing={isLoadingMode} />}
            </TabsTrigger>
          </TabsList>
        </div>

        <TabsContent value="data" className="p-6">
          {/* Show loading skeleton if tab is processing */}
          {tabStates?.data.status === 'processing' ? (
            <div className="space-y-3">
              <div className="h-4 bg-slate-700/50 rounded animate-pulse w-full" />
              <div className="h-4 bg-slate-700/50 rounded animate-pulse w-5/6" />
              <div className="h-4 bg-slate-700/50 rounded animate-pulse w-4/6" />
              <div className="text-center py-4">
                <p className="text-slate-400 text-sm">Loading data...</p>
              </div>
            </div>
          ) : hasData && data.tableData[0] ? (
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow className="border-slate-700">
                  {Object.keys(data.tableData[0]).map((key) => (
                    <TableHead key={key} className="text-slate-300">
                      {key.charAt(0).toUpperCase() + key.slice(1).replace(/([A-Z])/g, ' $1')}
                    </TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.tableData.map((row: any, index: number) => (
                  <TableRow key={index} className="border-slate-700">
                    {Object.entries(row).map(([key, value]: [string, any]) => (
                      <TableCell key={key} className="text-slate-200">
                        {isCurrencyField(key)
                          ? formatCurrency(value)
                          : typeof value === 'number'
                            ? formatNumber(value)
                            : value
                        }
                      </TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          ) : (
            <div className="text-center py-12">
              <p className="text-slate-400 text-lg">No data available</p>
            </div>
          )}
        </TabsContent>

        <TabsContent value="visualization" className="p-6">
          {/* Show loading skeleton if tab is processing */}
          {tabStates?.visualization.status === 'processing' || tabStates?.visualization.status === 'pending' ? (
            <div className="space-y-4">
              <div className="h-64 bg-slate-700/30 rounded-lg animate-pulse flex items-center justify-center">
                <p className="text-slate-400 text-sm">Loading visualization...</p>
              </div>
            </div>
          ) : (
            renderVisualization()
          )}
        </TabsContent>

        <TabsContent value="insights" className="p-6">
          {/* Show loading skeleton if tab is processing */}
          {tabStates?.insights.status === 'processing' || tabStates?.insights.status === 'pending' ? (
            <div className="space-y-4">
              <div className="h-20 bg-slate-700/30 rounded-lg animate-pulse" />
              <div className="h-16 bg-slate-700/30 rounded-lg animate-pulse" />
              <div className="h-16 bg-slate-700/30 rounded-lg animate-pulse" />
              <div className="text-center py-4">
                <p className="text-slate-400 text-sm">Loading insights...</p>
              </div>
            </div>
          ) : (
          <div className="space-y-6">
            {/* KPIs Section */}
            {visualization?.kpis && visualization.kpis.length > 0 && (
              <div>
                <h4 className="text-sm font-semibold text-slate-300 mb-3">Key Metrics</h4>
                <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
                  <div className="flex flex-wrap items-center gap-6 md:gap-8">
                    {visualization.kpis.map((kpi, index) => {
                      // Determine status color for v2
                      const statusColor = kpi.status === 'critical' ? 'text-red-400' 
                        : kpi.status === 'warning' ? 'text-yellow-400'
                        : kpi.status === 'success' ? 'text-green-400'
                        : kpi.trend === 'down' ? 'text-red-400' 
                        : kpi.trend === 'up' ? 'text-green-400' 
                        : 'text-slate-400';
                      
                      return (
                        <div key={index} className="flex items-center gap-3 flex-1 min-w-[150px]">
                          <div className={`flex-shrink-0 ${statusColor}`}>
                            {getKpiIcon(kpi.icon)}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-0.5">
                              <div className="text-[10px] text-slate-500 uppercase tracking-wide truncate">
                                {kpi.label}
                              </div>
                              {kpi.status && (
                                <span className={`text-[9px] px-1.5 py-0.5 rounded ${
                                  kpi.status === 'critical' ? 'bg-red-500/20 text-red-400'
                                  : kpi.status === 'warning' ? 'bg-yellow-500/20 text-yellow-400'
                                  : kpi.status === 'success' ? 'bg-green-500/20 text-green-400'
                                  : 'bg-slate-700/50 text-slate-400'
                                }`}>
                                  {kpi.status}
                                </span>
                              )}
                            </div>
                            <div className={`text-lg font-semibold leading-tight ${statusColor}`}>
                              {kpi.value}
                            </div>
                            {kpi.subtitle && (
                              <div className="text-xs text-slate-400 mt-0.5">
                                {kpi.subtitle}
                              </div>
                            )}
                            {kpi.trend && (
                              <div className={`text-xs mt-0.5 ${kpi.trend.includes('-') ? 'text-red-400' : kpi.trend.includes('+') ? 'text-green-400' : 'text-slate-400'}`}>
                                {kpi.trend}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            {/* Key Findings */}
            {generateInsights().length > 0 && (
              <div>
                <h4 className="text-sm font-semibold text-slate-300 mb-3">Key Findings</h4>
                <div className="space-y-3">
            {generateInsights().map((insight, index) => (
              <div key={index} className="flex items-start gap-3 p-4 bg-slate-800/50 rounded-lg border border-slate-700">
                <div className="w-6 h-6 rounded-full bg-cyan-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Info className="w-3 h-3 text-cyan-400" />
                </div>
                <p className="text-slate-200 leading-relaxed">{insight ? parseMarkdownBold(insight) : ''}</p>
              </div>
            ))}
                </div>
              </div>
            )}

            {/* Strategic Analysis */}
            {mergedInsights.strategic_analysis && mergedInsights.strategic_analysis.length > 0 && (
              <div className="mt-6">
                <h4 className="text-sm font-semibold text-slate-300 mb-3">Strategic Analysis</h4>
                <div className="space-y-3">
                  {mergedInsights.strategic_analysis.map((analysis, index) => (
                    <div key={index} className="flex items-start gap-3 p-4 bg-slate-800/50 rounded-lg border border-slate-700">
                      <div className="w-6 h-6 rounded-full bg-purple-500/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                        <Info className="w-3 h-3 text-purple-400" />
                      </div>
                      <p className="text-slate-200 leading-relaxed">{analysis ? parseMarkdownBold(analysis) : ''}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Recommendations */}
            {generateRecommendations().length > 0 && (
              <div className="mt-6">
                <h4 className="text-sm font-semibold text-slate-300 mb-3">Recommendations</h4>
                <div className="space-y-3">
                  {generateRecommendations().map((rec, index) => {
                    // Determine priority badge styling
                    const priorityBadgeClass = rec.priority === 'high' 
                      ? 'bg-red-500/20 text-red-400 border-red-500/30'
                      : rec.priority === 'medium'
                      ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
                      : rec.priority === 'low'
                      ? 'bg-blue-500/20 text-blue-400 border-blue-500/30'
                      : '';
                    
                    return (
                      <div key={index} className="flex items-start gap-3 p-4 bg-slate-800/50 rounded-lg border border-slate-700">
                        <div className={`w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 ${
                          rec.color === 'blue' ? 'bg-blue-500/20' : 
                          rec.color === 'orange' ? 'bg-orange-500/20' : 
                          rec.color === 'green' ? 'bg-green-500/20' : 
                          'bg-cyan-500/20'
                        }`}>
                          <Info className={`w-3 h-3 ${
                            rec.color === 'blue' ? 'text-blue-400' : 
                            rec.color === 'orange' ? 'text-orange-400' : 
                            rec.color === 'green' ? 'text-green-400' : 
                            'text-cyan-400'
                          }`} />
                        </div>
                        <div className="flex-1 space-y-2">
                          <div className="flex items-center gap-2 flex-wrap">
                            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide">
                              {rec.category}
                            </div>
                            {rec.priority && (
                              <span className={`text-[10px] px-2 py-0.5 rounded border ${priorityBadgeClass}`}>
                                {rec.priority.toUpperCase()}
                              </span>
                            )}
                          </div>
                          <p className="text-slate-200 leading-relaxed">{rec.text ? parseMarkdownBold(rec.text) : ''}</p>
                          
                          {/* v2: Metrics display */}
                          {rec.metrics && (rec.metrics.impact || rec.metrics.deviation) && (
                            <div className="flex items-center gap-4 text-xs text-slate-400 pt-1 border-t border-slate-700/50">
                              {rec.metrics.impact && (
                                <span>
                                  <span className="text-slate-500">Impact: </span>
                                  <span className="text-slate-300 font-medium">{rec.metrics.impact}</span>
                                </span>
                              )}
                              {rec.metrics.deviation && (
                                <span>
                                  <span className="text-slate-500">Deviation: </span>
                                  <span className="text-slate-300 font-medium">{rec.metrics.deviation}</span>
                                </span>
                              )}
                            </div>
                          )}
                          
                          {/* v2: Actions list */}
                          {rec.actions && rec.actions.length > 0 && (
                            <div className="pt-2 space-y-1">
                              <div className="text-xs text-slate-500 uppercase tracking-wide mb-1">Actions:</div>
                              <ul className="list-disc list-inside space-y-1 text-sm text-slate-300">
                                {rec.actions.map((action: string, actionIdx: number) => (
                                  <li key={actionIdx} className="leading-relaxed">{action}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Show empty state if no insights data */}
            {(!visualization?.kpis || visualization.kpis.length === 0) &&
             generateInsights().length === 0 &&
             generateRecommendations().length === 0 && (
              <div className="text-center py-12">
                <p className="text-slate-400">No insights available</p>
              </div>
            )}
          </div>
          )}
        </TabsContent>

        <TabsContent value="query" className="p-6">
          {/* Show loading skeleton if tab is processing */}
          {tabStates?.query.status === 'processing' ? (
            <div className="bg-slate-800 rounded-lg p-4 border border-slate-700">
              <div className="h-4 bg-slate-700/50 rounded animate-pulse w-1/4 mb-4" />
              <div className="space-y-2">
                <div className="h-3 bg-slate-700/50 rounded animate-pulse w-full" />
                <div className="h-3 bg-slate-700/50 rounded animate-pulse w-5/6" />
                <div className="h-3 bg-slate-700/50 rounded animate-pulse w-4/6" />
              </div>
              <div className="text-center py-4">
                <p className="text-slate-400 text-sm">Loading query...</p>
              </div>
            </div>
          ) : (
          <div className="bg-slate-800 rounded-lg p-4 border border-slate-700">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Code className="w-4 h-4 text-cyan-400" />
                <span className="text-sm text-slate-300">SQL Query</span>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => copyToClipboard(sqlQuery)}
                className="text-slate-400 hover:text-slate-200"
              >
                Copy
              </Button>
            </div>
            <pre className="text-sm text-slate-300 whitespace-pre-wrap overflow-x-auto">
              {sqlQuery}
            </pre>
          </div>
          )}
        </TabsContent>
      </Tabs>
      )}
    </div>
  );
}