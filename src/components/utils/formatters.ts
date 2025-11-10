// Currency and number formatting utilities

export const formatCurrency = (value: number): string => {
  if (Math.abs(value) >= 10000) {
    // Format as K for values >= 10,000
    const kValue = value / 1000;
    const roundedKValue = Math.round(kValue * 10) / 10; // Round to 1 decimal place
    
    // Format the K value with commas if it's >= 1,000
    let formattedKValue: string;
    if (Math.abs(roundedKValue) >= 1000) {
      // Add commas to the K value itself
      const kInteger = Math.floor(Math.abs(roundedKValue));
      const kDecimal = roundedKValue % 1;
      formattedKValue = kInteger.toLocaleString();
      
      // Add decimal if present
      if (kDecimal !== 0) {
        formattedKValue += (kDecimal * 10).toString().replace('0', '');
      }
      
      // Add sign if negative
      if (value < 0) {
        formattedKValue = '-' + formattedKValue;
      }
    } else {
      // For K values < 1,000, use regular formatting
      formattedKValue = (roundedKValue % 1 === 0 ? roundedKValue.toString() : roundedKValue.toFixed(1));
    }
    
    return `$${formattedKValue}K`;
  } else if (Math.abs(value) >= 1000) {
    // Add comma separators for values >= 1,000 but < 10,000
    return `$${value.toLocaleString()}`;
  } else {
    // Show values < 1,000 without commas
    return `$${value}`;
  }
};

export const formatNumber = (value: number): string => {
  if (Math.abs(value) >= 10000) {
    const kValue = value / 1000;
    const roundedKValue = Math.round(kValue * 10) / 10; // Round to 1 decimal place
    
    // Format the K value with commas if it's >= 1,000
    let formattedKValue: string;
    if (Math.abs(roundedKValue) >= 1000) {
      // Add commas to the K value itself
      const kInteger = Math.floor(Math.abs(roundedKValue));
      const kDecimal = roundedKValue % 1;
      formattedKValue = kInteger.toLocaleString();
      
      // Add decimal if present
      if (kDecimal !== 0) {
        formattedKValue += (kDecimal * 10).toString().replace('0', '');
      }
      
      // Add sign if negative
      if (value < 0) {
        formattedKValue = '-' + formattedKValue;
      }
    } else {
      // For K values < 1,000, use regular formatting
      formattedKValue = (roundedKValue % 1 === 0 ? roundedKValue.toString() : roundedKValue.toFixed(1));
    }
    
    return `${formattedKValue}K`;
  } else if (Math.abs(value) >= 1000) {
    // Add comma separators for values >= 1,000 but < 10,000
    return value.toLocaleString();
  } else {
    // Show values < 1,000 without commas
    return value.toString();
  }
};

export const formatPercentage = (value: number): string => {
  return `${value.toFixed(1)}%`;
};

// Determine if a field should be treated as currency
export const isCurrencyField = (fieldName: string): boolean => {
  // Handle cases where fieldName might not be a string
  if (typeof fieldName !== 'string') {
    return false;
  }
  
  const currencyFields = [
    'revenue', 'cost', 'mediamargin', 'media_margin', 'rpi', 'cpi', 'rpl', 'cpl', 
    'margin', 'profit', 'profitmargin', 'avgloan', 'avgloanamount', 'totalrevenue',
    'totalcost', 'avgrevenue', 'totalmargin', 'totalprofit'
  ];
  
  const normalizedField = fieldName.toLowerCase().replace(/[\s$_-]/g, '');
  return currencyFields.some(field => normalizedField.includes(field));
};

// Format axis labels for charts - for use with field names
export const formatAxisLabel = (value: number, fieldName?: string): string => {
  if (fieldName && isCurrencyField(fieldName)) {
    return formatCurrency(value);
  }
  return formatNumber(value);
};

// Simple axis value formatter for chart tick values (when we don't know the field type)
export const formatAxisValue = (value: number): string => {
  // For chart axes, we'll default to smart formatting based on the value
  // Most revenue fields will be large numbers, so this should work well
  if (Math.abs(value) >= 100000) {
    // Likely currency field (large values)
    return formatCurrency(value);
  } else if (Math.abs(value) >= 1000) {
    // Could be count or smaller currency
    return formatNumber(value);
  } else {
    // Small numbers, percentages, rates, etc.
    return value.toString();
  }
};

// Create currency axis formatter for specific fields
export const createCurrencyAxisFormatter = () => {
  return (value: number) => formatCurrency(value);
};

// Create number axis formatter for specific fields
export const createNumberAxisFormatter = () => {
  return (value: number) => formatNumber(value);
};

// US State coordinates for map visualization
export const US_STATE_COORDINATES: Record<string, { lat: number; lng: number; abbr: string }> = {
  'Alabama': { lat: 32.806671, lng: -86.791130, abbr: 'AL' },
  'Alaska': { lat: 61.570716, lng: -152.404419, abbr: 'AK' },
  'Arizona': { lat: 33.729759, lng: -111.431221, abbr: 'AZ' },
  'Arkansas': { lat: 34.969704, lng: -92.373123, abbr: 'AR' },
  'California': { lat: 36.116203, lng: -119.681564, abbr: 'CA' },
  'Colorado': { lat: 39.059811, lng: -105.311104, abbr: 'CO' },
  'Connecticut': { lat: 41.597782, lng: -72.755371, abbr: 'CT' },
  'Delaware': { lat: 39.318523, lng: -75.507141, abbr: 'DE' },
  'Florida': { lat: 27.766279, lng: -81.686783, abbr: 'FL' },
  'Georgia': { lat: 33.040619, lng: -83.643074, abbr: 'GA' },
  'Hawaii': { lat: 21.094318, lng: -157.498337, abbr: 'HI' },
  'Idaho': { lat: 44.240459, lng: -114.478828, abbr: 'ID' },
  'Illinois': { lat: 40.349457, lng: -88.986137, abbr: 'IL' },
  'Indiana': { lat: 39.849426, lng: -86.258278, abbr: 'IN' },
  'Iowa': { lat: 42.011539, lng: -93.210526, abbr: 'IA' },
  'Kansas': { lat: 38.526600, lng: -96.726486, abbr: 'KS' },
  'Kentucky': { lat: 37.668140, lng: -84.670067, abbr: 'KY' },
  'Louisiana': { lat: 31.169546, lng: -91.867805, abbr: 'LA' },
  'Maine': { lat: 44.693947, lng: -69.381927, abbr: 'ME' },
  'Maryland': { lat: 39.063946, lng: -76.802101, abbr: 'MD' },
  'Massachusetts': { lat: 42.230171, lng: -71.530106, abbr: 'MA' },
  'Michigan': { lat: 43.326618, lng: -84.536095, abbr: 'MI' },
  'Minnesota': { lat: 45.694454, lng: -93.900192, abbr: 'MN' },
  'Mississippi': { lat: 32.741646, lng: -89.678696, abbr: 'MS' },
  'Missouri': { lat: 38.456085, lng: -92.288368, abbr: 'MO' },
  'Montana': { lat: 47.052952, lng: -110.454353, abbr: 'MT' },
  'Nebraska': { lat: 41.125370, lng: -98.268082, abbr: 'NE' },
  'Nevada': { lat: 38.313515, lng: -117.055374, abbr: 'NV' },
  'New Hampshire': { lat: 43.452492, lng: -71.563896, abbr: 'NH' },
  'New Jersey': { lat: 40.298904, lng: -74.521011, abbr: 'NJ' },
  'New Mexico': { lat: 34.840515, lng: -106.248482, abbr: 'NM' },
  'New York': { lat: 42.165726, lng: -74.948051, abbr: 'NY' },
  'North Carolina': { lat: 35.630066, lng: -79.806419, abbr: 'NC' },
  'North Dakota': { lat: 47.528912, lng: -99.784012, abbr: 'ND' },
  'Ohio': { lat: 40.388783, lng: -82.764915, abbr: 'OH' },
  'Oklahoma': { lat: 35.565342, lng: -96.928917, abbr: 'OK' },
  'Oregon': { lat: 44.931109, lng: -123.029159, abbr: 'OR' },
  'Pennsylvania': { lat: 40.590752, lng: -77.209755, abbr: 'PA' },
  'Rhode Island': { lat: 41.680893, lng: -71.51178, abbr: 'RI' },
  'South Carolina': { lat: 33.856892, lng: -80.945007, abbr: 'SC' },
  'South Dakota': { lat: 44.299782, lng: -99.438828, abbr: 'SD' },
  'Tennessee': { lat: 35.747845, lng: -86.692345, abbr: 'TN' },
  'Texas': { lat: 31.054487, lng: -97.563461, abbr: 'TX' },
  'Utah': { lat: 40.150032, lng: -111.862434, abbr: 'UT' },
  'Vermont': { lat: 44.045876, lng: -72.710686, abbr: 'VT' },
  'Virginia': { lat: 37.769337, lng: -78.169083, abbr: 'VA' },
  'Washington': { lat: 47.400902, lng: -121.490494, abbr: 'WA' },
  'West Virginia': { lat: 38.491226, lng: -80.954453, abbr: 'WV' },
  'Wisconsin': { lat: 44.268543, lng: -89.616508, abbr: 'WI' },
  'Wyoming': { lat: 42.755966, lng: -107.302490, abbr: 'WY' }
};

// Export utility functions
export const exportToExcel = (data: any[], filename: string = 'data') => {
  // Convert data to CSV format (Excel compatible)
  if (!data || data.length === 0) return;
  
  const headers = Object.keys(data[0]);
  const csvContent = [
    headers.join(','), // Header row
    ...data.map(row => 
      headers.map(header => {
        const value = row[header];
        // Handle values that contain commas by wrapping in quotes
        if (typeof value === 'string' && value.includes(',')) {
          return `"${value}"`;
        }
        return value;
      }).join(',')
    )
  ].join('\n');
  
  // Create blob and download
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  const url = URL.createObjectURL(blob);
  link.setAttribute('href', url);
  link.setAttribute('download', `${filename}.csv`);
  link.style.visibility = 'hidden';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};

export const exportChartToPDF = async (filename: string = 'chart') => {
  try {
    // Create a canvas for the export
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // Set canvas dimensions
    canvas.width = 800;
    canvas.height = 600;
    
    // Fill background with app theme
    ctx.fillStyle = '#0F1220'; // Dark background matching app theme
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    // Draw chart content (simplified approach for demo)
    ctx.fillStyle = '#E5E7EB';
    ctx.font = '16px system-ui, sans-serif';
    ctx.fillText(`Chart Export: ${filename}`, 20, 40);
    ctx.fillText('Exported from Quinsight Workspace', 20, 70);
    ctx.fillText(`Generated on: ${new Date().toLocaleDateString()}`, 20, 100);
    
    // Convert to image and download
    canvas.toBlob((blob) => {
      if (blob) {
        const link = document.createElement('a');
        const url = URL.createObjectURL(blob);
        link.setAttribute('href', url);
        link.setAttribute('download', `${filename}.png`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      }
    }, 'image/png');
    
  } catch (error) {
    console.error('Error exporting chart:', error);
    // Fallback: show alert
    alert('Export functionality is being enhanced. Please use browser print function for now.');
  }
};

// Sharing utility functions
export const generateShareableLink = (query: string, summary: any): string => {
  // Generate a shareable link with encoded query and summary data
  const baseUrl = window.location.origin;
  const encodedQuery = encodeURIComponent(query);
  const encodedSummary = encodeURIComponent(JSON.stringify(summary));
  
  // Create a shareable URL with query parameters
  return `${baseUrl}?q=${encodedQuery}&s=${encodedSummary}&t=${Date.now()}`;
};

export const copyToClipboard = async (text: string): Promise<boolean> => {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (error) {
    // Fallback for older browsers
    try {
      const textArea = document.createElement('textarea');
      textArea.value = text;
      textArea.style.position = 'fixed';
      textArea.style.left = '-999999px';
      textArea.style.top = '-999999px';
      document.body.appendChild(textArea);
      textArea.focus();
      textArea.select();
      const result = document.execCommand('copy');
      document.body.removeChild(textArea);
      return result;
    } catch (fallbackError) {
      console.error('Failed to copy to clipboard:', fallbackError);
      return false;
    }
  }
};

export const generateReportSummary = (data: any, query: string): string => {
  const timestamp = new Date().toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });

  let summaryText = `📊 Quinsight Analysis Report\n`;
  summaryText += `Generated: ${timestamp}\n\n`;
  summaryText += `🔍 Query: "${query}"\n\n`;
  summaryText += `📈 Key Findings:\n`;

  // Generate dynamic summary based on data type
  if (data.summary) {
    const summary = data.summary;
    if (summary.totalRevenue) {
      summaryText += `• Total Revenue: ${formatCurrency(summary.totalRevenue)}\n`;
    }
    if (summary.totalInquiries) {
      summaryText += `• Total Inquiries: ${formatNumber(summary.totalInquiries)}\n`;
    }
    if (summary.overallRPI) {
      summaryText += `• Overall RPI: ${formatCurrency(summary.overallRPI)}\n`;
    }
    if (summary.growth) {
      summaryText += `• Growth Rate: ${summary.growth}%\n`;
    }
    if (summary.totalClients) {
      summaryText += `• Total Clients: ${summary.totalClients}\n`;
    }
    if (summary.avgMargin) {
      summaryText += `• Average Margin: ${summary.avgMargin}%\n`;
    }
    if (summary.bestPerformer) {
      summaryText += `• Best Performer: ${summary.bestPerformer}\n`;
    }
  }

  summaryText += `\n📋 Data Points: ${data.tableData?.length || 0} records analyzed\n`;
  summaryText += `\n💡 Generated by Quinsight Workspace\n`;
  summaryText += `Role: Personal Loans | Data as of ${timestamp}`;

  return summaryText;
};

export const shareViaEmail = (query: string, reportSummary: string) => {
  const shareableLink = generateShareableLink(query, {});
  
  const subject = encodeURIComponent(`Quinsight Analysis: ${query}`);
  const body = encodeURIComponent(`${reportSummary}\n\nView full interactive report: ${shareableLink}`);
  
  const mailtoUrl = `mailto:?subject=${subject}&body=${body}`;
  window.open(mailtoUrl, '_blank');
};

export const shareViaTeams = (query: string, _reportSummary: string) => {
  const shareableLink = generateShareableLink(query, {});
  const text = encodeURIComponent(`📊 New Quinsight analysis: "${query}"\n\nView results: ${shareableLink}`);
  
  // Microsoft Teams deep link
  const teamsUrl = `https://teams.microsoft.com/share?msgText=${text}`;
  window.open(teamsUrl, '_blank');
};

export const shareViaSlack = (query: string, _reportSummary: string) => {
  const shareableLink = generateShareableLink(query, {});
  const text = encodeURIComponent(`📊 New Quinsight analysis: "${query}"\n\nView results: ${shareableLink}`);
  
  // Slack share URL
  const slackUrl = `https://slack.com/intl/en-us/help/articles/115004071768?text=${text}`;
  window.open(slackUrl, '_blank');
};