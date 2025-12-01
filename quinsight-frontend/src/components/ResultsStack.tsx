import { useState } from "react";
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
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, ComposedChart, Line, LineChart, ScatterChart, Scatter, AreaChart, Area, Label, LabelList } from "recharts";
// Icons currently in use
import { Save, FileSpreadsheet, FileImage, Link, Mail, MessageCircle, MessageSquare, ThumbsUp, ThumbsDown, Share2, Info, Code, DollarSign, TrendingDown, Hash, BarChart3, TrendingUp } from "lucide-react";
// Icons kept for future features (trends, status indicators, metrics, etc.)
// @ts-expect-error - These icons are kept for future UI enhancements
import { AlertCircle, CheckCircle, Target, Users, Calendar, Clock, Calculator, MapPin, Download } from "lucide-react";
// formatAxisValue kept for future dynamic axis formatting
// @ts-expect-error - formatAxisValue is kept for future use when field type is unknown
import { formatCurrency, formatNumber, formatPercentage, isCurrencyField, formatAxisValue, createCurrencyAxisFormatter, createNumberAxisFormatter, exportToExcel, exportChartToPDF, generateShareableLink, copyToClipboard, generateReportSummary, shareViaEmail, shareViaTeams, shareViaSlack } from "./utils/formatters";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "./ui/dropdown-menu";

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
      }>;
      data?: {
        columns: string[];
        rows: any[];
      };
      visualization?: {
        type: string;
        title: string;
        chart_data: {
          labels: string[];
          datasets: Array<{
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
        config?: any;
        alternative_views?: Array<{
          type: string;
          description: string;
        }>;
      };
      insights?: {
        key_findings?: string[];
        recommendations?: Array<{
          category: string;
          text: string;
          color: string;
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
    insights?: string[];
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
  
  if (!isVisible || !query) {
    return null;
  }

  // Require API data - no mock data fallback
  if (!apiData || !apiData.tableData || apiData.tableData.length === 0) {
    return (
      <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-6">
        <div className="text-center space-y-3">
          <div className="text-slate-400 text-lg">Waiting for API response...</div>
          <div className="text-slate-500 text-sm">
            No data available. Please ensure the backend API is running and configured.
          </div>
        </div>
      </div>
    );
  }

  // Extract axis labels from config (supports both new and old formats)
  const getXAxisLabel = () => {
    const config = apiData?.visualization?.visualization?.config;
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
    const config = apiData?.visualization?.visualization?.config;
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
  const data = {
    type: apiData.visualization?.visualization?.type || 'default',
    tableData: apiData.tableData,
    summary: apiData.summary
  };
  
  const sqlQuery = apiData.sqlQuery || '-- SQL query will be generated by backend';
  const visualization = apiData.visualization;

  // Icon mapping for KPIs
  const getKpiIcon = (iconName: string) => {
    const iconMap: Record<string, React.ReactNode> = {
      'dollar-sign': <DollarSign className="w-5 h-5" />,
      'trending-down': <TrendingDown className="w-5 h-5" />,
      'trending-up': <TrendingUp className="w-5 h-5" />,
      'hash': <Hash className="w-5 h-5" />,
      'bar-chart-2': <BarChart3 className="w-5 h-5" />,
    };
    return iconMap[iconName] || <BarChart3 className="w-5 h-5" />;
  };

  // Generate dynamic chart based on data type and content
  const renderVisualization = () => {
    // Check if we have chart data from API visualization
    if (visualization?.visualization?.chart_data) {
      const chartData = visualization.visualization.chart_data;
      const chartType = visualization.visualization.type;
      
      // Handle line_chart type
      if (chartType === 'line_chart' && chartData.datasets && chartData.datasets.length > 0) {
        const dataset = chartData.datasets[0];
        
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

        const rechartsData = chartData.labels.map((label, index) => ({
          label: formatDateLabel(label),
          [dataset.label]: dataset.data[index],
        }));

        return (
          <div className="w-full h-96">
            <h3 className="text-lg font-semibold text-slate-200 mb-4">
              {visualization.visualization.title || 'Trend Over Time'}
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
        <div className="w-full h-96">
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
    const firstDataKey = Object.keys(tableData[0]).find(key => 
      typeof tableData[0][key] === 'number' && key !== 'volume'
    );
    
    if (!firstDataKey) {
      return <div className="text-slate-400 text-center py-8">No numeric data to visualize</div>;
    }

    // const maxValue = Math.max(...tableData.map((item: any) => item[firstDataKey] || 0));
    const tickFormatter = isCurrencyField(firstDataKey) ? createCurrencyAxisFormatter() : createNumberAxisFormatter();

    return (
      <div className="w-full h-96">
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
              tickFormatter={tickFormatter}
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
    // Use API insights if available
    if (visualization?.insights?.key_findings && visualization.insights.key_findings.length > 0) {
      return visualization.insights.key_findings;
    }
    
    // Fallback to generated insights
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
    
    if (insights.length === 0) {
      insights.push("Data analysis completed successfully.", "Review the data table and visualization for detailed insights.", "Consider exporting this data for further analysis.");
    }
    
    return insights;
  };

  // Generate recommendations if available
  const generateRecommendations = () => {
    if (visualization?.insights?.recommendations && visualization.insights.recommendations.length > 0) {
      return visualization.insights.recommendations;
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
                onClick={() => setSentiment(sentiment === 'positive' ? null : 'positive')}
                className="text-slate-400 hover:text-green-400"
              >
                <ThumbsUp className="w-4 h-4" />
              </Button>
              <Button
                variant={sentiment === 'negative' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setSentiment(sentiment === 'negative' ? null : 'negative')}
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
                <DropdownMenuItem onClick={() => exportChartToPDF(query)} className="text-slate-200 hover:bg-slate-700">
                  <FileImage className="w-4 h-4 mr-2" />
                  Export Chart as PDF
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-slate-600" />
                <DropdownMenuItem onClick={() => copyToClipboard(generateShareableLink(query, {}))} className="text-slate-200 hover:bg-slate-700">
                  <Link className="w-4 h-4 mr-2" />
                  Copy Link
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => shareViaEmail(query, generateReportSummary({ tableData: data.tableData, summary: data.summary }, query))} className="text-slate-200 hover:bg-slate-700">
                  <Mail className="w-4 h-4 mr-2" />
                  Share via Email
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => shareViaTeams(query, generateReportSummary({ tableData: data.tableData, summary: data.summary }, query))} className="text-slate-200 hover:bg-slate-700">
                  <MessageCircle className="w-4 h-4 mr-2" />
                  Share to Teams
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => shareViaSlack(query, generateReportSummary({ tableData: data.tableData, summary: data.summary }, query))} className="text-slate-200 hover:bg-slate-700">
                  <MessageSquare className="w-4 h-4 mr-2" />
                  Share to Slack
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>

      {/* Tabs */}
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
                    {visualization.kpis.map((kpi, index) => (
                      <div key={index} className="flex items-center gap-3 flex-1 min-w-[150px]">
                        <div className={`flex-shrink-0 ${kpi.trend === 'down' ? 'text-red-400' : kpi.trend === 'up' ? 'text-green-400' : 'text-slate-400'}`}>
                          {getKpiIcon(kpi.icon)}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="text-[10px] text-slate-500 uppercase tracking-wide mb-0.5 truncate">
                            {kpi.label}
                          </div>
                          <div className={`text-lg font-semibold leading-tight ${kpi.trend === 'down' ? 'text-red-400' : kpi.trend === 'up' ? 'text-green-400' : 'text-slate-200'}`}>
                            {kpi.value}
                          </div>
                        </div>
                      </div>
                    ))}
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
                      <p className="text-slate-200 leading-relaxed">{insight}</p>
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
                  {generateRecommendations().map((rec, index) => (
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
                      <div className="flex-1">
                        <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1">
                          {rec.category}
                        </div>
                        <p className="text-slate-200 leading-relaxed">{rec.text}</p>
                      </div>
                    </div>
                  ))}
                </div>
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
    </div>
  );
}