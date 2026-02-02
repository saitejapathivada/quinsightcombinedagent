/**
 * Quinsight PL Chart Colors - From Figma Source Code
 * These colors are the official palette for all visualizations
 */

// Primary chart color palette from Figma
export const QUINSIGHT_PL_COLORS = {
  // Primary colors
  purple: '#8B5CF6',      // Primary - Purple
  cyan: '#22D3EE',         // Secondary - Cyan
  blue: '#3B82F6',         // Blue
  pink: '#EC4899',         // Pink
  green: '#10B981',        // Green
  orange: '#F59E0B',       // Orange
  
  // Semantic colors for specific metrics
  revenue: '#3B82F6',      // Blue for Revenue
  cost: '#EF4444',         // Red for Costs
  margin: '#10B981',       // Green for Margins
  profit: '#22C55E',       // Green for Profit
  loss: '#EF4444',          // Red for Loss
  inquiries: '#8B5CF6',     // Purple for Inquiries
  rpi: '#F59E0B',          // Orange for RPI
} as const;

// Color sequence for multiple series (used when order matters)
export const CHART_COLOR_SEQUENCE = [
  QUINSIGHT_PL_COLORS.purple,
  QUINSIGHT_PL_COLORS.cyan,
  QUINSIGHT_PL_COLORS.blue,
  QUINSIGHT_PL_COLORS.pink,
  QUINSIGHT_PL_COLORS.green,
  QUINSIGHT_PL_COLORS.orange,
] as const;

/**
 * Map metric names to Quinsight PL colors
 * This ensures consistent color usage across all charts
 */
export const METRIC_COLOR_MAP: Record<string, string> = {
  // Revenue-related
  'revenue': QUINSIGHT_PL_COLORS.revenue,
  'Revenue': QUINSIGHT_PL_COLORS.revenue,
  'total_revenue': QUINSIGHT_PL_COLORS.revenue,
  'Total Revenue': QUINSIGHT_PL_COLORS.revenue,
  
  // Cost-related
  'cost': QUINSIGHT_PL_COLORS.cost,
  'Cost': QUINSIGHT_PL_COLORS.cost,
  'media_cost': QUINSIGHT_PL_COLORS.cost,
  'Media Cost': QUINSIGHT_PL_COLORS.cost,
  'total_cost': QUINSIGHT_PL_COLORS.cost,
  'Total Cost': QUINSIGHT_PL_COLORS.cost,
  
  // Margin-related
  'margin': QUINSIGHT_PL_COLORS.margin,
  'Margin': QUINSIGHT_PL_COLORS.margin,
  'media_margin': QUINSIGHT_PL_COLORS.margin,
  'Media Margin': QUINSIGHT_PL_COLORS.margin,
  'profit': QUINSIGHT_PL_COLORS.profit,
  'Profit': QUINSIGHT_PL_COLORS.profit,
  
  // Other metrics
  'inquiries': QUINSIGHT_PL_COLORS.inquiries,
  'Inquiries': QUINSIGHT_PL_COLORS.inquiries,
  'rpi': QUINSIGHT_PL_COLORS.rpi,
  'RPI': QUINSIGHT_PL_COLORS.rpi,
};

/**
 * Get color for a metric name
 * Falls back to color sequence if metric not found
 */
export function getColorForMetric(metricName: string, index: number = 0): string {
  // Normalize metric name (remove spaces, convert to lowercase)
  const normalized = metricName.trim().toLowerCase();
  
  // Check exact match first
  if (METRIC_COLOR_MAP[metricName]) {
    return METRIC_COLOR_MAP[metricName];
  }
  
  // Check normalized match
  if (METRIC_COLOR_MAP[normalized]) {
    return METRIC_COLOR_MAP[normalized];
  }
  
  // Check if metric name contains keywords
  for (const [key, color] of Object.entries(METRIC_COLOR_MAP)) {
    if (normalized.includes(key.toLowerCase()) || metricName.toLowerCase().includes(key.toLowerCase())) {
      return color;
    }
  }
  
  // Fallback to color sequence
  return CHART_COLOR_SEQUENCE[index % CHART_COLOR_SEQUENCE.length];
}

/**
 * Get color for grouped bar chart dataKey
 * Uses metric name mapping or falls back to sequence
 */
export function getColorForDataKey(dataKey: { key: string; name: string }, index: number): string {
  // Try name first (more descriptive)
  const colorFromName = getColorForMetric(dataKey.name, index);
  if (colorFromName !== CHART_COLOR_SEQUENCE[index % CHART_COLOR_SEQUENCE.length]) {
    return colorFromName;
  }
  
  // Try key
  const colorFromKey = getColorForMetric(dataKey.key, index);
  if (colorFromKey !== CHART_COLOR_SEQUENCE[index % CHART_COLOR_SEQUENCE.length]) {
    return colorFromKey;
  }
  
  // Fallback to sequence
  return CHART_COLOR_SEQUENCE[index % CHART_COLOR_SEQUENCE.length];
}

