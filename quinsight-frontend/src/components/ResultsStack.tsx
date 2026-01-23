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

const VERTICAL_BAR_GRADIENTS = [
  "url(#purpleBarGradient)",
  "url(#cyanBarGradient)", 
  "url(#blueBarGradient)",
  "url(#pinkBarGradient)",
  "url(#greenBarGradient)"
];

// Enhanced donut chart gradients with transparency and depth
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
export default function ResultsStack({ isVisible, query, onSaveQuery, apiData }: ResultsStackProps) {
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
    return null;
  }

  // Show component if apiData exists (even if tableData is empty) - we want to show the query
  // Only hide if apiData doesn't exist at all (still processing)
  if (!apiData) {
    return null;
  }

  // Check if we have data
  const hasData = apiData.tableData && Array.isArray(apiData.tableData) && apiData.tableData.length > 0 && apiData.tableData[0];

  // Extract axis labels from config (supports both new and old formats)
  // Support both visualization.visualization and visualization.chart paths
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

  // Use API data only
  // Support both visualization.visualization and visualization.chart paths from backend
  const chartData = apiData.visualization?.visualization || apiData.visualization?.chart;
  const data = {
    type: chartData?.type || 'default',
    tableData: apiData.tableData || [], // Ensure it's always an array
    summary: apiData.summary
  };

  const sqlQuery = apiData.sqlQuery || '-- SQL query will be generated by backend';
  const visualization = apiData.visualization;

  // Merge insights from both visualization.insights AND root-level apiData.insights
  // Backend sends insights at root level (apiData.insights), not nested in visualization
  const mergedInsights = {
    key_findings: apiData.insights?.key_findings || visualization?.insights?.key_findings || [],
    strategic_analysis: apiData.insights?.strategic_analysis || visualization?.insights?.strategic_analysis || [],
    recommendations: apiData.insights?.recommendations || visualization?.insights?.recommendations || []
  };

  // Check if this is a message-only response (conversational response with no structured data)
  const hasInsights = mergedInsights.key_findings.length > 0 ||
                      mergedInsights.strategic_analysis.length > 0 ||
                      mergedInsights.recommendations.length > 0;
  const hasVisualization = !!chartData;
  const isMessageOnly = apiData.message &&
                        !hasData &&
                        !hasVisualization &&
                        !hasInsights &&
                        (!apiData.sqlQuery ||
                         apiData.sqlQuery === '-- SQL query will be generated by backend' ||
                         apiData.sqlQuery === 'not_called');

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
          data: apiData.tableData || [],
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
          data: apiData.tableData || [],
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

  // Generate dynamic chart based on data type and content
  const renderVisualization = () => {
    // Check if we have chart data from API visualization
    // chartData (defined earlier) supports both visualization.visualization and visualization.chart paths
    if (chartData?.chart_data) {
      const chartInnerData = chartData.chart_data;
      const chartType = chartData.type;
      const config = chartData.config || {};
      
      // Handle "table" type - show data table instead of chart
      if (chartType === 'table') {
        // For table type, show the actual data table
        // The chart_data contains the data to display
        const tableRows = chartInnerData.data || apiData.tableData || [];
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
      
      // v2 format: Handle pie_chart with data array
      if (chartType === 'pie_chart' && chartInnerData.data && chartInnerData.data.length > 0) {
        const pieData = chartInnerData.data;
        const nameKey = (chartInnerData as any).nameKey || 'name';
        const valueKey = (chartInnerData as any).valueKey || 'value';
        const colors = config.colors || DONUT_GRADIENTS;
        
        // Filter out entries with zero or null values
        const filteredData = pieData.filter((item: any) => item[valueKey] != null && item[valueKey] !== 0);
        
        if (filteredData.length === 0) {
          return <div className="text-slate-400 text-center py-8">No data available for pie chart</div>;
        }
        
        // Prepare data with colors
        const pieDataWithColors = filteredData.map((item: any, index: number) => ({
          name: item[nameKey] || 'Unknown',
          value: item[valueKey] || 0,
          fill: Array.isArray(colors) && typeof colors[index % colors.length] === 'string' && colors[index % colors.length].startsWith('#')
            ? colors[index % colors.length]
            : DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]
        }));
        
        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            const total = pieDataWithColors.reduce((sum: number, item: any) => sum + item.value, 0);
            const percentage = ((data.value / total) * 100).toFixed(1);
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name}</p>
                <p className="text-cyan-400">Value: {formatNumber(data.value)}</p>
                <p className="text-slate-300 text-xs">Percentage: {percentage}%</p>
              </div>
            );
          }
          return null;
        };
        
        const CustomLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent, name }: any) => {
          if (percent < 0.05) return null; // Hide labels for very small segments
          
          const RADIAN = Math.PI / 180;
          const radius = innerRadius + (outerRadius - innerRadius) * 1.2;
          const x = cx + radius * Math.cos(-midAngle * RADIAN);
          const y = cy + radius * Math.sin(-midAngle * RADIAN);
          
          return (
            <text 
              x={x} 
              y={y} 
              fill="#E2E8F0" 
              textAnchor={x > cx ? 'start' : 'end'} 
              dominantBaseline="central"
              fontSize={11}
              className="font-medium"
            >
              {name.length > 20 ? name.substring(0, 17) + '...' : name}
            </text>
          );
        };
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Pie Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                {CHART_GRADIENT_DEFINITIONS}
                <Pie
                  data={pieDataWithColors}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={CustomLabel}
                  outerRadius={120}
                  innerRadius={0} // Full pie (not donut)
                  fill="#8884d8"
                  dataKey={valueKey}
                  stroke="none"
                >
                  {pieDataWithColors.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle donut_chart with data array (similar to pie but with innerRadius)
      if (chartType === 'donut_chart' && chartInnerData.data && chartInnerData.data.length > 0) {
        const donutData = chartInnerData.data;
        const nameKey = (chartInnerData as any).nameKey || 'name';
        const valueKey = (chartInnerData as any).valueKey || 'value';
        const colors = config.colors || DONUT_GRADIENTS;
        
        // Filter out entries with zero or null values
        const filteredData = donutData.filter((item: any) => item[valueKey] != null && item[valueKey] !== 0);
        
        if (filteredData.length === 0) {
          return <div className="text-slate-400 text-center py-8">No data available for donut chart</div>;
        }
        
        // Prepare data with colors
        const donutDataWithColors = filteredData.map((item: any, index: number) => ({
          name: item[nameKey] || 'Unknown',
          value: item[valueKey] || 0,
          fill: Array.isArray(colors) && typeof colors[index % colors.length] === 'string' && colors[index % colors.length].startsWith('#')
            ? colors[index % colors.length]
            : DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]
        }));
        
        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            const total = donutDataWithColors.reduce((sum: number, item: any) => sum + item.value, 0);
            const percentage = ((data.value / total) * 100).toFixed(1);
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name}</p>
                <p className="text-cyan-400">Value: {formatNumber(data.value)}</p>
                <p className="text-slate-300 text-xs">Percentage: {percentage}%</p>
              </div>
            );
          }
          return null;
        };
        
        const CustomLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent, name }: any) => {
          if (percent < 0.05) return null; // Hide labels for very small segments
          
          const RADIAN = Math.PI / 180;
          const radius = innerRadius + (outerRadius - innerRadius) * 1.2;
          const x = cx + radius * Math.cos(-midAngle * RADIAN);
          const y = cy + radius * Math.sin(-midAngle * RADIAN);
          
          return (
            <text 
              x={x} 
              y={y} 
              fill="#E2E8F0" 
              textAnchor={x > cx ? 'start' : 'end'} 
              dominantBaseline="central"
              fontSize={11}
              className="font-medium"
            >
              {name.length > 20 ? name.substring(0, 17) + '...' : name}
            </text>
          );
        };
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Donut Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                {CHART_GRADIENT_DEFINITIONS}
                <Pie
                  data={donutDataWithColors}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={CustomLabel}
                  outerRadius={120}
                  innerRadius={40} // Donut with hole
                  fill="#8884d8"
                  dataKey={valueKey}
                  stroke="none"
                >
                  {donutDataWithColors.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle stacked_bar_chart with multiple dataKeys using stackId
      if (chartType === 'stacked_bar_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        const stackId = (chartInnerData as any).stackId || chartInnerData.dataKeys[0]?.stackId || '1';
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Stacked Bar Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use backend color if provided, otherwise use Figma colors
                  const barColor = dataKey.fill || getColorForDataKey(dataKey, index);
                  const barStackId = dataKey.stackId || stackId;
                  return (
                    <Bar
                      key={dataKey.key}
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      fill={barColor}
                      stackId={barStackId}
                      stroke={barColor}
                      strokeWidth={dataKey.strokeWidth || 1}
                    />
                  );
                })}
                {renderReferenceLines()}
              </BarChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle grouped_bar_chart with multiple dataKeys (multiple metrics per category)
      if (chartType === 'grouped_bar_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Grouped Bar Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Bar
                      key={dataKey.key}
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      fill={figmaColor}
                      stroke={figmaColor}
                      strokeWidth={dataKey.strokeWidth || 1}
                    />
                  );
                })}
                {renderReferenceLines()}
              </BarChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle bar_chart with data array and dataKeys (for single-metric display)
      if (chartType === 'bar_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Bar Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Bar
                      key={dataKey.key}
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      fill={figmaColor}
                      stroke={figmaColor}
                      strokeWidth={dataKey.strokeWidth || 2}
                    />
                  );
                })}
                {renderReferenceLines()}
              </BarChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle horizontal_bar_chart with data array and dataKeys
      if (chartType === 'horizontal_bar_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        // For horizontal bars: yAxisKey is the category (usually 'name'), xAxis is numeric
        const yAxisKey = 'name'; // Category labels typically use 'name' field
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel(); // Numeric axis label (horizontal)
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel(); // Category axis label (vertical)
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Horizontal Bar Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart 
                data={rechartsData} 
                layout="vertical"
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={false}
                  horizontal={config.cartesianGrid?.horizontal !== false}
                />
                <XAxis 
                  type="number"
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  domain={config.xAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <YAxis 
                  type="category"
                  dataKey={yAxisKey}
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Bar
                      key={dataKey.key}
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      fill={figmaColor}
                      stroke={figmaColor}
                      strokeWidth={dataKey.strokeWidth || 2}
                    />
                  );
                })}
                {renderReferenceLines()}
              </BarChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle area_chart with data array and dataKeys
      if (chartType === 'area_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Area Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients(chartInnerData.dataKeys)}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  // Create gradient ID based on color
                  const gradientId = `areaGradient-${index}`;
                  return (
                    <Area
                      key={dataKey.key}
                      type="monotone"
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      stroke={figmaColor}
                      strokeWidth={dataKey.strokeWidth || 3}
                      fill={`url(#${gradientId})`}
                      fillOpacity={0.8}
                    />
                  );
                })}
                {renderReferenceLines()}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle line_chart with data array and dataKeys
      if (chartType === 'line_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Line Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return '$' + (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Line
                      key={dataKey.key}
                      type="monotone"
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      stroke={figmaColor}
                      strokeWidth={dataKey.strokeWidth || 3}
                      dot={{ r: 4, fill: figmaColor, strokeWidth: 2, stroke: '#fff' }}
                      activeDot={{ r: 6, stroke: figmaColor, strokeWidth: 2 }}
                    />
                  );
                })}
                {renderReferenceLines()}
              </LineChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle multi_line_chart with dual Y-axes
      if (chartType === 'multi_line_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        const secondaryYAxis = config.secondaryYAxis;

        // Determine which dataKeys should use the secondary Y-axis
        // If secondaryYAxis is configured, use the last dataKey for secondary axis
        // Otherwise, all dataKeys use the primary axis
        let primaryDataKeys = chartInnerData.dataKeys;
        let secondaryDataKeys: any[] = [];

        if (secondaryYAxis && chartInnerData.dataKeys.length > 1) {
          // Split: all but last use primary, last uses secondary
          primaryDataKeys = chartInnerData.dataKeys.slice(0, -1);
          secondaryDataKeys = chartInnerData.dataKeys.slice(-1);
        }
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Multi-Line Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                {/* Primary Y-Axis (left) */}
                <YAxis 
                  yAxisId="left"
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return (value / 1000).toFixed(0) + 'K';
                    }
                    return value.toFixed(0);
                  }}
                />
                {/* Secondary Y-Axis (right) - if configured */}
                {secondaryYAxis && (
                  <YAxis 
                    yAxisId="right"
                    orientation="right"
                    stroke={secondaryYAxis.axisLine?.stroke || '#9CA3AF'}
                    tick={{ fill: secondaryYAxis.tick?.fill || '#9CA3AF', fontSize: secondaryYAxis.tick?.fontSize || 12 }}
                    domain={secondaryYAxis.domain || [0, 'auto']}
                    label={{ 
                      value: secondaryYAxis.label?.value || '', 
                      angle: 90, 
                      position: 'insideRight',
                      style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                    }}
                    tickFormatter={(value) => {
                      if (value == null) return '';
                      return value.toFixed(1);
                    }}
                  />
                )}
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any, name: string) => {
                    // Format based on field name
                    if (name.toLowerCase().includes('revenue') || name.toLowerCase().includes('cost') || name.toLowerCase().includes('margin')) {
                      return formatCurrency(value);
                    }
                    return formatNumber(value);
                  }}
                />
                {/* Render primary axis lines */}
                {primaryDataKeys.map((dataKey, index) => {
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Line
                      key={dataKey.key}
                      yAxisId="left"
                      type="monotone"
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      stroke={dataKey.stroke || figmaColor}
                      strokeWidth={dataKey.strokeWidth || 3}
                      dot={{ r: 4, fill: dataKey.stroke || figmaColor, strokeWidth: 2, stroke: '#fff' }}
                      activeDot={{ r: 6, stroke: dataKey.stroke || figmaColor, strokeWidth: 2 }}
                    />
                  );
                })}
                {/* Render secondary axis lines */}
                {secondaryDataKeys.map((dataKey, index) => {
                  const figmaColor = getColorForDataKey(dataKey, primaryDataKeys.length + index);
                  return (
                    <Line
                      key={dataKey.key}
                      yAxisId="right"
                      type="monotone"
                      dataKey={dataKey.key}
                      name={dataKey.name}
                      stroke={dataKey.stroke || figmaColor}
                      strokeWidth={dataKey.strokeWidth || 3}
                      dot={{ r: 4, fill: dataKey.stroke || figmaColor, strokeWidth: 2, stroke: '#fff' }}
                      activeDot={{ r: 6, stroke: dataKey.stroke || figmaColor, strokeWidth: 2 }}
                    />
                  );
                })}
                {renderReferenceLines()}
              </LineChart>
            </ResponsiveContainer>
          </div>
        );
      }
      
      // v2 format: Handle composed_chart with mixed chart types (bar, line, area)
      if (chartType === 'composed_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();
        
        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Composed Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart 
                data={rechartsData} 
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients(chartInnerData.dataKeys)}
                <CartesianGrid 
                  strokeDasharray={config.cartesianGrid?.strokeDasharray || '3 3'} 
                  stroke={config.cartesianGrid?.stroke || 'rgba(75, 85, 99, 0.3)'} 
                  vertical={config.cartesianGrid?.vertical !== false}
                />
                <XAxis 
                  dataKey={xAxisKey}
                  stroke={config.xAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.xAxis?.tick?.fill || '#9CA3AF', fontSize: config.xAxis?.tick?.fontSize || 12 }}
                  label={{ 
                    value: xAxisLabel, 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke={config.yAxis?.axisLine?.stroke || '#9CA3AF'}
                  tick={{ fill: config.yAxis?.tick?.fill || '#9CA3AF', fontSize: config.yAxis?.tick?.fontSize || 12 }}
                  domain={config.yAxis?.domain || [0, 'auto']}
                  label={{ 
                    value: yAxisLabel, 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000000) {
                      return (value / 1000000).toFixed(1) + 'M';
                    }
                    if (value >= 1000) {
                      return (value / 1000).toFixed(0) + 'K';
                    }
                    return value.toFixed(0);
                  }}
                />
                <Tooltip 
                  contentStyle={config.tooltip?.contentStyle || {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    border: '1px solid rgba(59, 130, 246, 0.3)',
                    borderRadius: '8px',
                    padding: '12px',
                    color: '#fff'
                  }}
                  formatter={(value: any, name: string) => {
                    // Format based on field name
                    if (name.toLowerCase().includes('revenue') || name.toLowerCase().includes('cost') || name.toLowerCase().includes('margin')) {
                      return formatCurrency(value);
                    }
                    return formatNumber(value);
                  }}
                />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  // Use Quinsight PL Figma colors instead of backend colors
                  const figmaColor = getColorForDataKey(dataKey, index);
                  const dataKeyType = dataKey.type || 'bar'; // Default to bar if type not specified
                  
                  // Render based on dataKey type
                  if (dataKeyType === 'bar') {
                    return (
                      <Bar
                        key={dataKey.key}
                        dataKey={dataKey.key}
                        name={dataKey.name}
                        fill={dataKey.fill || figmaColor}
                        stroke={dataKey.stroke || figmaColor}
                        strokeWidth={dataKey.strokeWidth || 1}
                      />
                    );
                  } else if (dataKeyType === 'line') {
                    return (
                      <Line
                        key={dataKey.key}
                        type="monotone"
                        dataKey={dataKey.key}
                        name={dataKey.name}
                        stroke={dataKey.stroke || figmaColor}
                        strokeWidth={dataKey.strokeWidth || 2}
                        dot={{ r: 4, fill: dataKey.stroke || figmaColor, strokeWidth: 2, stroke: '#fff' }}
                        activeDot={{ r: 6, stroke: dataKey.stroke || figmaColor, strokeWidth: 2 }}
                      />
                    );
                  } else if (dataKeyType === 'area') {
                    // Generate gradient ID for area chart
                    const gradientId = `areaGradient-${index}`;
                    return (
                      <Area
                        key={dataKey.key}
                        type="monotone"
                        dataKey={dataKey.key}
                        name={dataKey.name}
                        fill={dataKey.fill || `url(#${gradientId})`}
                        stroke={dataKey.stroke || figmaColor}
                        strokeWidth={dataKey.strokeWidth || 2}
                        fillOpacity={0.6}
                      />
                    );
                  }
                  return null;
                })}
                {renderReferenceLines()}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle stacked_area_chart with multiple stacked areas
      if (chartType === 'stacked_area_chart' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();

        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name || xAxisKey || 'Data Point'}</p>
                {payload.map((entry: any, index: number) => (
                  <p key={index} className="text-cyan-400">
                    {entry.name || entry.dataKey}: {formatNumber(entry.value)}
                  </p>
                ))}
              </div>
            );
          }
          return null;
        };

        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Stacked Area Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={rechartsData}
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients(chartInnerData.dataKeys)}
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#374151"
                  opacity={0.3}
                />
                <XAxis
                  dataKey={xAxisKey}
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  angle={config.xAxis?.angle || 0}
                  textAnchor={config.xAxis?.angle ? "end" : "middle"}
                  height={config.xAxis?.angle ? 80 : 40}
                  interval={0}
                >
                  {xAxisLabel && <Label value={xAxisLabel} position="insideBottom" offset={-10} style={{ fill: '#9CA3AF', fontSize: 12 }} />}
                </XAxis>
                <YAxis
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                  width={60}
                >
                  {yAxisLabel && <Label value={yAxisLabel} angle={-90} position="insideLeft" style={{ fill: '#9CA3AF', fontSize: 12, textAnchor: 'middle' }} />}
                </YAxis>
                <Tooltip content={<CustomTooltip />} />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Area
                      key={dataKey.key}
                      type="monotone"
                      dataKey={dataKey.key}
                      name={dataKey.name || dataKey.key}
                      stackId="stack"
                      stroke={dataKey.stroke || figmaColor}
                      fill={dataKey.fill || figmaColor}
                      fillOpacity={0.6}
                      strokeWidth={dataKey.strokeWidth || 2}
                    />
                  );
                })}
                {renderReferenceLines()}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle step_line chart for discrete step changes
      if (chartType === 'step_line' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();

        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name || xAxisKey || 'Data Point'}</p>
                {payload.map((entry: any, index: number) => (
                  <p key={index} className="text-cyan-400">
                    {entry.name || entry.dataKey}: {formatNumber(entry.value)}
                  </p>
                ))}
              </div>
            );
          }
          return null;
        };

        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Step Line Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={rechartsData}
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#374151"
                  opacity={0.3}
                />
                <XAxis
                  dataKey={xAxisKey}
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  angle={config.xAxis?.angle || 0}
                  textAnchor={config.xAxis?.angle ? "end" : "middle"}
                  height={config.xAxis?.angle ? 80 : 40}
                  interval={0}
                >
                  {xAxisLabel && <Label value={xAxisLabel} position="insideBottom" offset={-10} style={{ fill: '#9CA3AF', fontSize: 12 }} />}
                </XAxis>
                <YAxis
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                  width={60}
                >
                  {yAxisLabel && <Label value={yAxisLabel} angle={-90} position="insideLeft" style={{ fill: '#9CA3AF', fontSize: 12, textAnchor: 'middle' }} />}
                </YAxis>
                <Tooltip content={<CustomTooltip />} />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Line
                      key={dataKey.key}
                      type="stepAfter"
                      dataKey={dataKey.key}
                      name={dataKey.name || dataKey.key}
                      stroke={dataKey.stroke || figmaColor}
                      strokeWidth={dataKey.strokeWidth || 2}
                      dot={{ r: 4, fill: dataKey.stroke || figmaColor, strokeWidth: 2, stroke: '#fff' }}
                      activeDot={{ r: 6, stroke: dataKey.stroke || figmaColor, strokeWidth: 2 }}
                    />
                  );
                })}
                {renderReferenceLines()}
              </LineChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle step_area chart for discrete step changes with fill
      if (chartType === 'step_area' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length > 0) {
        const rechartsData = chartInnerData.data;
        const xAxisKey = chartInnerData.xAxisKey || 'name';
        const xAxisLabel = chartInnerData.xAxisLabel || getXAxisLabel();
        const yAxisLabel = chartInnerData.yAxisLabel || getYAxisLabel();

        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name || xAxisKey || 'Data Point'}</p>
                {payload.map((entry: any, index: number) => (
                  <p key={index} className="text-cyan-400">
                    {entry.name || entry.dataKey}: {formatNumber(entry.value)}
                  </p>
                ))}
              </div>
            );
          }
          return null;
        };

        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Step Area Chart'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={rechartsData}
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients(chartInnerData.dataKeys)}
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#374151"
                  opacity={0.3}
                />
                <XAxis
                  dataKey={xAxisKey}
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  angle={config.xAxis?.angle || 0}
                  textAnchor={config.xAxis?.angle ? "end" : "middle"}
                  height={config.xAxis?.angle ? 80 : 40}
                  interval={0}
                >
                  {xAxisLabel && <Label value={xAxisLabel} position="insideBottom" offset={-10} style={{ fill: '#9CA3AF', fontSize: 12 }} />}
                </XAxis>
                <YAxis
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                  width={60}
                >
                  {yAxisLabel && <Label value={yAxisLabel} angle={-90} position="insideLeft" style={{ fill: '#9CA3AF', fontSize: 12, textAnchor: 'middle' }} />}
                </YAxis>
                <Tooltip content={<CustomTooltip />} />
                {chartInnerData.dataKeys.map((dataKey, index) => {
                  const figmaColor = getColorForDataKey(dataKey, index);
                  return (
                    <Area
                      key={dataKey.key}
                      type="stepAfter"
                      dataKey={dataKey.key}
                      name={dataKey.name || dataKey.key}
                      stroke={dataKey.stroke || figmaColor}
                      fill={dataKey.fill || `url(#gradient-${index})`}
                      strokeWidth={dataKey.strokeWidth || 2}
                      fillOpacity={0.8}
                    />
                  );
                })}
                {renderReferenceLines()}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v2 format: Handle scatter chart for correlation analysis
      if (chartType === 'scatter' && chartInnerData.data && chartInnerData.dataKeys && chartInnerData.dataKeys.length >= 2) {
        const rechartsData = chartInnerData.data;
        const xKey = chartInnerData.dataKeys[0]?.key || 'x';
        const yKey = chartInnerData.dataKeys[1]?.key || 'y';
        const xAxisLabel = chartInnerData.xAxisLabel || chartInnerData.dataKeys[0]?.name || xKey;
        const yAxisLabel = chartInnerData.yAxisLabel || chartInnerData.dataKeys[1]?.name || yKey;

        const CustomTooltip = ({ active, payload }: any) => {
          if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
              <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
                <p className="text-slate-200 font-medium">{data.name || 'Data Point'}</p>
                {payload.map((entry: any, index: number) => (
                  <p key={index} className="text-cyan-400">
                    {entry.name || entry.dataKey}: {formatNumber(entry.value)}
                  </p>
                ))}
              </div>
            );
          }
          return null;
        };

        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Scatter Plot'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart
                margin={config.margin || { top: 20, right: 30, left: 20, bottom: 40 }}
              >
                {renderGradients()}
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#374151"
                  opacity={0.3}
                />
                <XAxis
                  type="number"
                  dataKey={xKey}
                  name={xAxisLabel}
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                >
                  <Label value={xAxisLabel} position="insideBottom" offset={-10} style={{ fill: '#9CA3AF', fontSize: 12 }} />
                </XAxis>
                <YAxis
                  type="number"
                  dataKey={yKey}
                  name={yAxisLabel}
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                  width={60}
                >
                  <Label value={yAxisLabel} angle={-90} position="insideLeft" style={{ fill: '#9CA3AF', fontSize: 12, textAnchor: 'middle' }} />
                </YAxis>
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  content={<CustomTooltip />}
                />
                <Scatter
                  name="Data"
                  data={rechartsData}
                  fill={getColorForDataKey({ key: 'scatter', name: 'Data' }, 0)}
                />
                {renderReferenceLines()}
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        );
      }

      // v1 format: Handle line_chart type (legacy)
      if (chartType === 'line_chart' && chartInnerData.datasets && chartInnerData.datasets.length > 0) {
        const dataset = chartInnerData.datasets[0];

        // Transform API chart data to Recharts format
        // Format date labels (e.g., "2025-06-02 00:00:00" -> "Jun 02")
        const formatDateLabel = (dateString: string) => {
          try {
            const date = new Date(dateString);
            const month = date.toLocaleDateString('en-US', { month: 'short' });
            const day = date.getDate();
            return `${month} ${day}`;
          } catch {
            return dateString;
          }
        };

        const rechartsData = (chartInnerData.labels || []).map((label, index) => ({
          label: formatDateLabel(label),
          [dataset.label]: dataset.data[index],
        }));

        return (
          <div className="w-full h-96 pb-6" id="chart-container">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {chartData?.title || 'Trend Over Time'}
            </h3>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={rechartsData} margin={{ top: 20, right: 30, left: 40, bottom: 60 }}>
                {CHART_GRADIENT_DEFINITIONS}
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis 
                  dataKey="label"
                  stroke="#9CA3AF" 
                  fontSize={11}
                  angle={-45}
                  textAnchor="end"
                  height={80}
                  interval={0}
                  label={{ 
                    value: getXAxisLabel(), 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  stroke="#9CA3AF" 
                  fontSize={11}
                  tickFormatter={(value) => {
                    if (value == null) return '';
                    if (value >= 1000) {
                      return '$' + (value / 1000).toFixed(0) + 'K';
                    }
                    return '$' + value.toFixed(0);
                  }}
                  label={{ 
                    value: getYAxisLabel(), 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <Tooltip 
                  contentStyle={{
                    backgroundColor: '#1F2937',
                    border: '1px solid #4B5563',
                    borderRadius: '8px',
                    color: '#F3F4F6'
                  }}
                  formatter={(value: any) => formatCurrency(value)}
                />
                <Area
                  type="monotone"
                  dataKey={dataset.label}
                  stroke={dataset.borderColor || '#3B82F6'}
                  fill={dataset.backgroundColor || dataset.fill ? 'url(#areaBlue)' : 'transparent'}
                  fillOpacity={dataset.fill !== false ? 0.3 : 0}
                  strokeWidth={dataset.pointBorderWidth || 2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        );
      }
    }

    // Fallback to default chart rendering
    const tableData = data.tableData;
    
    if (!tableData || tableData.length === 0) {
      return <div className="text-slate-400 text-center py-8">No visualization data available</div>;
    }

    // Demographics visualization - Donut chart showing media margin by segment
    if (data.type === 'demographics') {
      const donutData = tableData.map((item: any, index: number) => ({
        name: item.demographic,
        value: item.mediaMargin,
        volume: item.volume,
        avgCredit: item.avgCredit,
        avgIncome: item.avgIncome,
        avgDebt: item.avgDebt,
        fill: DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]
      }));

      const CustomTooltip = ({ active, payload }: any) => {
        if (active && payload && payload.length) {
          const data = payload[0].payload;
          return (
            <div className="bg-slate-800 border border-slate-600 rounded-lg p-3 shadow-lg">
              <p className="text-slate-200">{data.name}</p>
              <p className="text-cyan-400">Media Margin: {formatPercentage(data.value)}</p>
              <p className="text-slate-300">Volume: {formatNumber(data.volume)}</p>
              <p className="text-slate-300">Avg Credit: {data.avgCredit}</p>
              <p className="text-slate-300">Avg Income: {formatCurrency(data.avgIncome)}</p>
              <p className="text-slate-300">Avg Debt: {formatCurrency(data.avgDebt)}</p>
            </div>
          );
        }
        return null;
      };

      const CustomLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent, name }: any) => {
        if (percent < 0.05) return null; // Hide labels for very small segments
        
        const RADIAN = Math.PI / 180;
        const radius = innerRadius + (outerRadius - innerRadius) * 1.2;
        const x = cx + radius * Math.cos(-midAngle * RADIAN);
        const y = cy + radius * Math.sin(-midAngle * RADIAN);
        
        return (
          <text 
            x={x} 
            y={y} 
            fill="#E2E8F0" 
            textAnchor={x > cx ? 'start' : 'end'} 
            dominantBaseline="central"
            fontSize={11}
            className="font-medium"
          >
            {name.length > 20 ? name.substring(0, 17) + '...' : name}
          </text>
        );
      };

      return (
        <div className="w-full h-96 pb-6" id="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              {CHART_GRADIENT_DEFINITIONS}
              <Pie
                data={donutData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={CustomLabel}
                outerRadius={120}
                innerRadius={40}
                fill="#8884d8"
                dataKey="value"
                stroke="none"
              >
                {donutData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Default bar chart for other data types
    // Safety check: ensure tableData exists and has at least one element
    if (!tableData || !Array.isArray(tableData) || tableData.length === 0 || !tableData[0]) {
      return <div className="text-slate-400 text-center py-8">No data available to visualize</div>;
    }

    const firstDataKey = Object.keys(tableData[0]).find(key => 
      typeof tableData[0][key] === 'number' && key !== 'volume'
    );
    
    if (!firstDataKey) {
      return <div className="text-slate-400 text-center py-8">No numeric data to visualize</div>;
    }

    // const maxValue = Math.max(...tableData.map((item: any) => item[firstDataKey] || 0));
    const tickFormatter = isCurrencyField(firstDataKey) ? createCurrencyAxisFormatter() : createNumberAxisFormatter();

    return (
      <div className="w-full h-96 pb-6" id="chart-container">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={tableData} margin={{ top: 20, right: 30, left: 40, bottom: 60 }}>
            {CHART_GRADIENT_DEFINITIONS}
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
            <XAxis 
              dataKey={Object.keys(tableData[0])[0]}
              stroke="#9CA3AF" 
              fontSize={11}
              angle={-45}
              textAnchor="end"
              height={80}
              interval={0}
              axisLine={{ stroke: '#9CA3AF' }}
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              tickLine={{ stroke: '#9CA3AF' }}
              label={{ 
                value: getXAxisLabel() || Object.keys(tableData[0])[0], 
                position: 'insideBottom', 
                offset: -5,
                style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
              }}
            />
            <YAxis 
              stroke="#9CA3AF" 
              fontSize={11}
              tickFormatter={tickFormatter}
              axisLine={{ stroke: '#9CA3AF' }}
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              tickLine={{ stroke: '#9CA3AF' }}
              label={{ 
                value: getYAxisLabel() || firstDataKey, 
                angle: -90, 
                position: 'insideLeft',
                style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
              }}
            />
            <Tooltip 
              contentStyle={{
                backgroundColor: '#1F2937',
                border: '1px solid #4B5563',
                borderRadius: '8px',
                color: '#F3F4F6'
              }}
              formatter={(value: any, name: string) => [
                isCurrencyField(name) ? formatCurrency(value) : formatNumber(value),
                name
              ]}
            />
            <Bar 
              dataKey={firstDataKey} 
              fill={VERTICAL_BAR_GRADIENTS[0]}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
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
            <p className="text-slate-200 leading-relaxed whitespace-pre-wrap">{apiData.message ? parseMarkdownBold(apiData.message) : ''}</p>
          </div>
        </div>
      ) : (
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <div className="border-b border-slate-700">
          <TabsList className="grid w-full grid-cols-4 bg-transparent h-12">
            <TabsTrigger value="data" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400">
              Data
            </TabsTrigger>
            <TabsTrigger value="visualization" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400">
              Visualization
            </TabsTrigger>
            <TabsTrigger value="insights" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400">
              Insights
            </TabsTrigger>
            <TabsTrigger value="query" className="data-[state=active]:bg-slate-800 data-[state=active]:text-cyan-400 text-slate-400">
              Query
            </TabsTrigger>
          </TabsList>
        </div>

        <TabsContent value="data" className="p-6">
          {hasData && data.tableData[0] ? (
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
              <p className="text-slate-400 text-lg">No data returned</p>
              <p className="text-slate-500 text-sm mt-2">The query executed successfully but returned no results.</p>
            </div>
          )}
        </TabsContent>

        <TabsContent value="visualization" className="p-6">
          {renderVisualization()}
        </TabsContent>

        <TabsContent value="insights" className="p-6">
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
                <p className="text-slate-200 leading-relaxed">{parseMarkdownBold(insight)}</p>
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
                      <p className="text-slate-200 leading-relaxed">{parseMarkdownBold(analysis)}</p>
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
                          <p className="text-slate-200 leading-relaxed">{parseMarkdownBold(rec.text)}</p>
                          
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
                                {rec.actions.map((action, actionIdx) => (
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
        </TabsContent>

        <TabsContent value="query" className="p-6">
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
        </TabsContent>
      </Tabs>
      )}
    </div>
  );
}