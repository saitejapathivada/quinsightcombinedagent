// Currency and number formatting utilities
import jsPDF from 'jspdf';
import React from 'react';

export const formatCurrency = (value: number): string => {
  if (value == null || isNaN(value)) return '$0.00';
  if (Math.abs(value) >= 10000) {
    // Format as K for values >= 10,000
    const kValue = value / 1000;
    const roundedKValue = Math.round(kValue * 100) / 100; // Round to 2 decimal places
    
    // Format the K value with commas if it's >= 1,000
    let formattedKValue: string;
    if (Math.abs(roundedKValue) >= 1000) {
      // Add commas to the K value itself
      const kInteger = Math.floor(Math.abs(roundedKValue));
      formattedKValue = kInteger.toLocaleString();
      
      // Add decimal if present (extract 2 decimal digits properly)
      const decimalPart = Math.round((roundedKValue % 1) * 100);
      if (decimalPart !== 0) {
        formattedKValue += '.' + decimalPart.toString().padStart(2, '0');
      } else {
        formattedKValue += '.00';
      }
      
      // Add sign if negative
      if (value < 0) {
        formattedKValue = '-' + formattedKValue;
      }
    } else {
      // For K values < 1,000, use regular formatting with 2 decimals
      formattedKValue = roundedKValue.toFixed(2);
    }
    
    return `$${formattedKValue}K`;
  } else if (Math.abs(value) >= 1000) {
    // Add comma separators for values >= 1,000 but < 10,000
    return `$${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  } else {
    // Show values < 1,000 with 2 decimals
    return `$${value.toFixed(2)}`;
  }
};

export const formatNumber = (value: number): string => {
  if (value == null || isNaN(value)) return '0.00';
  if (Math.abs(value) >= 10000) {
    const kValue = value / 1000;
    const roundedKValue = Math.round(kValue * 100) / 100; // Round to 2 decimal places
    
    // Format the K value with commas if it's >= 1,000
    let formattedKValue: string;
    if (Math.abs(roundedKValue) >= 1000) {
      // Add commas to the K value itself
      const kInteger = Math.floor(Math.abs(roundedKValue));
      formattedKValue = kInteger.toLocaleString();
      
      // Add decimal if present (extract 2 decimal digits properly)
      const decimalPart = Math.round((roundedKValue % 1) * 100);
      if (decimalPart !== 0) {
        formattedKValue += '.' + decimalPart.toString().padStart(2, '0');
      } else {
        formattedKValue += '.00';
      }
      
      // Add sign if negative
      if (value < 0) {
        formattedKValue = '-' + formattedKValue;
      }
    } else {
      // For K values < 1,000, use regular formatting with 2 decimals
      formattedKValue = roundedKValue.toFixed(2);
    }
    
    return `${formattedKValue}K`;
  } else if (Math.abs(value) >= 1000) {
    // Add comma separators for values >= 1,000 but < 10,000
    return value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  } else {
    // Show values < 1,000 with 2 decimals
    return value.toFixed(2);
  }
};

export const formatPercentage = (value: number): string => {
  if (value == null || isNaN(value)) return '0.0%';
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

export const exportChartToPDF = async (filename: string = 'chart', chartTitle?: string) => {
  try {
    // Find the chart container - check visible one first, then fall back to hidden export container
    let chartContainer = document.getElementById('chart-container');
    
    // If not found in visible DOM, check the hidden export container
    if (!chartContainer) {
      const exportContainer = document.querySelector('[data-chart-export-container]');
      if (exportContainer) {
        chartContainer = exportContainer.querySelector('#chart-container') as HTMLElement;
      }
    }
    
    if (!chartContainer) {
      alert('Chart not found. Please ensure a chart is displayed.');
      return;
    }

    // Find the SVG element within the chart container (Recharts uses SVG)
    const svgElement = chartContainer.querySelector('svg');
    if (!svgElement) {
      alert('Chart SVG not found. Please ensure a chart is displayed.');
      return;
    }

    // Clone the SVG to avoid modifying the original
    const clonedSvg = svgElement.cloneNode(true) as SVGElement;
    
    // Get SVG dimensions - try getBoundingClientRect first, fallback to SVG attributes
    const svgRect = svgElement.getBoundingClientRect();
    let svgWidth = svgRect.width || 800;
    let svgHeight = svgRect.height || 600;
    
    // If dimensions are zero (element is hidden), use SVG's intrinsic dimensions
    if (svgWidth === 0 || svgHeight === 0) {
      const viewBox = svgElement.getAttribute('viewBox');
      if (viewBox) {
        const parts = viewBox.split(' ');
        if (parts.length >= 4) {
          svgWidth = parseFloat(parts[2]) || 800;
          svgHeight = parseFloat(parts[3]) || 600;
        }
      } else {
        // Fallback to width/height attributes
        const widthAttr = svgElement.getAttribute('width');
        const heightAttr = svgElement.getAttribute('height');
        if (widthAttr) svgWidth = parseFloat(widthAttr) || 800;
        if (heightAttr) svgHeight = parseFloat(heightAttr) || 600;
      }
    }

    // Create a canvas with extra space for metadata at the top
    const metadataHeight = 70; // Space for title and metadata
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // Set canvas dimensions: SVG size + metadata space
    canvas.width = svgWidth;
    canvas.height = svgHeight + metadataHeight;
    
    // Fill background with app theme (dark background)
    ctx.fillStyle = '#0F1220'; // Dark background matching app theme
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    // Draw metadata text at the top
    ctx.fillStyle = '#E5E7EB'; // Light text color
    ctx.font = '12px system-ui, sans-serif';
    
    // Chart title
    const title = chartTitle || filename;
    ctx.fillText(`Chart Export: ${title}`, 20, 22);
    
    // Source text
    ctx.fillText('Exported from Quinsight Workspace', 20, 40);
    
    // Generated date
    const generatedDate = new Date().toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: '2-digit', 
      day: '2-digit' 
    });
    ctx.fillText(`Generated on: ${generatedDate}`, 20, 58);

    // Convert SVG to data URL
    const svgData = new XMLSerializer().serializeToString(clonedSvg);
    const svgBlob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(svgBlob);

    // Create an image from the SVG
    const img = new Image();
    img.onload = () => {
      // Draw the chart image below the metadata (starting at metadataHeight)
      ctx.drawImage(img, 0, metadataHeight);
      
      // Clean up the object URL
      URL.revokeObjectURL(url);
    
      // Convert canvas to PNG and download
    canvas.toBlob((blob) => {
      if (blob) {
        const link = document.createElement('a');
          const downloadUrl = URL.createObjectURL(blob);
          link.setAttribute('href', downloadUrl);
        link.setAttribute('download', `${filename}.png`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
          URL.revokeObjectURL(downloadUrl);
      }
    }, 'image/png');
    };

    img.onerror = () => {
      URL.revokeObjectURL(url);
      console.error('Error loading SVG image');
      alert('Error exporting chart. Please try again.');
    };

    img.src = url;
    
  } catch (error) {
    console.error('Error exporting chart:', error);
    alert('Error exporting chart. Please try again.');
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

// Simple SQL formatter for better readability in PDF
const formatSQL = (sql: string): string => {
  if (!sql) return sql;
  
  // SQL keywords to format (case-insensitive)
  const keywords = [
    'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING',
    'JOIN', 'INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL JOIN',
    'UNION', 'UNION ALL', 'INSERT INTO', 'UPDATE', 'DELETE FROM',
    'WITH', 'AS', 'AND', 'OR', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
    'LIMIT', 'OFFSET', 'DISTINCT'
  ];
  
  let formatted = sql.trim();
  
  // Add newlines before major keywords
  keywords.forEach(keyword => {
    const regex = new RegExp(`\\s+${keyword}\\s+`, 'gi');
    formatted = formatted.replace(regex, `\n${keyword.toUpperCase()} `);
  });
  
  // Clean up multiple newlines
  formatted = formatted.replace(/\n{3,}/g, '\n\n');
  
  // Add basic indentation for subqueries and clauses
  const lines = formatted.split('\n');
  const indented: string[] = [];
  let indentLevel = 0;
  const indentSize = 2;
  
  lines.forEach(line => {
    const trimmed = line.trim();
    if (!trimmed) {
      indented.push('');
      return;
    }
    
    // Decrease indent before certain keywords
    if (trimmed.match(/^(FROM|WHERE|GROUP BY|ORDER BY|HAVING|LIMIT)/i)) {
      indentLevel = Math.max(0, indentLevel - 1);
    }
    
    // Add indented line
    indented.push(' '.repeat(indentLevel * indentSize) + trimmed);
    
    // Increase indent after SELECT or FROM
    if (trimmed.match(/^(SELECT|FROM|WHERE|JOIN)/i)) {
      indentLevel++;
    }
  });
  
  return indented.join('\n').trim();
};

// Export to PDF function - includes metadata, query, chart, data, and insights
export const exportToPDF = async (
  query: string,
  chartTitle: string,
  sqlQuery: string,
  tableData: any[],
  visualization: any
) => {
  try {
    const doc = new jsPDF('p', 'mm', 'a4');
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 20;
    let yPos = margin;

    // Helper function to add new page if needed
    const checkPageBreak = (requiredHeight: number) => {
      if (yPos + requiredHeight > pageHeight - margin) {
        doc.addPage();
        yPos = margin;
        return true;
      }
      return false;
    };

    // 1. Metadata Header
    doc.setFontSize(10);
    doc.setTextColor(0, 0, 0); // Black text
    doc.text('Exported from Quinsight Workspace', margin, yPos);
    yPos += 6;
    
    const generatedDate = new Date().toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: '2-digit', 
      day: '2-digit' 
    });
    doc.text(`Generated on: ${generatedDate}`, margin, yPos);
    yPos += 15; // Extra spacing before next section

    // 2. Question Section (changed from Query)
    checkPageBreak(25);
    doc.setFontSize(11);
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(0, 0, 0); // Black text
    doc.text('Question:', margin, yPos);
    yPos += 8;
    
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(9);
    doc.setTextColor(0, 0, 0); // Black text
    const queryLines = doc.splitTextToSize(query, pageWidth - 2 * margin);
    queryLines.forEach((line: string) => {
      checkPageBreak(6);
      doc.text(line, margin, yPos);
      yPos += 6;
    });
    yPos += 10; // Extra spacing before next section

    // 3. SQL Query Section (formatted)
    if (sqlQuery && sqlQuery !== '-- SQL query will be generated by backend') {
      checkPageBreak(25);
      doc.setFontSize(11);
      doc.setFont('helvetica', 'bold');
      doc.setTextColor(0, 0, 0); // Black text
      doc.text('SQL Query:', margin, yPos);
      yPos += 8;
      
      // Format SQL for better readability
      const formattedSQL = formatSQL(sqlQuery);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(7);
      doc.setTextColor(0, 0, 0); // Black text
      
      // Split formatted SQL into lines and add each line
      const sqlLines = formattedSQL.split('\n');
      sqlLines.forEach((line: string) => {
        // Split long lines if needed
        const wrappedLines = doc.splitTextToSize(line, pageWidth - 2 * margin);
        wrappedLines.forEach((wrappedLine: string) => {
          checkPageBreak(5);
          doc.text(wrappedLine, margin, yPos);
          yPos += 5;
        });
      });
      yPos += 10; // Extra spacing before chart
    }

    // 4. Visualization Image (changed from Chart)
    // Find the chart container - check visible one first, then fall back to hidden export container
    let chartContainer = document.getElementById('chart-container');
    
    // If not found in visible DOM, check the hidden export container
    if (!chartContainer) {
      const exportContainer = document.querySelector('[data-chart-export-container]');
      if (exportContainer) {
        chartContainer = exportContainer.querySelector('#chart-container') as HTMLElement;
      }
    }
    
    if (chartContainer) {
      const svgElement = chartContainer.querySelector('svg');
      if (svgElement) {
        const svgData = new XMLSerializer().serializeToString(svgElement);
        const svgBlob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
        const url = URL.createObjectURL(svgBlob);
        
        const img = new Image();
        img.onload = () => {
          // Create a temporary canvas to convert SVG to image
          const canvas = document.createElement('canvas');
          const ctx = canvas.getContext('2d');
          if (ctx) {
            // Use actual SVG dimensions - try getBoundingClientRect first, fallback to SVG attributes
            const svgRect = svgElement.getBoundingClientRect();
            let svgWidth = svgRect.width || 800;
            let svgHeight = svgRect.height || 600;
            
            // If dimensions are zero (element is hidden), use SVG's intrinsic dimensions
            if (svgWidth === 0 || svgHeight === 0) {
              const viewBox = svgElement.getAttribute('viewBox');
              if (viewBox) {
                const parts = viewBox.split(' ');
                if (parts.length >= 4) {
                  svgWidth = parseFloat(parts[2]) || 800;
                  svgHeight = parseFloat(parts[3]) || 600;
                }
              } else {
                // Fallback to width/height attributes
                const widthAttr = svgElement.getAttribute('width');
                const heightAttr = svgElement.getAttribute('height');
                if (widthAttr) svgWidth = parseFloat(widthAttr) || 800;
                if (heightAttr) svgHeight = parseFloat(heightAttr) || 600;
              }
            }
            
            canvas.width = svgWidth;
            canvas.height = svgHeight;
            ctx.fillStyle = '#ffffff'; // White background for PDF
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.drawImage(img, 0, 0);
            
            const imgData = canvas.toDataURL('image/png');
            const maxImgWidth = pageWidth - 2 * margin;
            const maxImgHeight = 100; // Limit chart height to 100mm to prevent overlap
            const aspectRatio = canvas.height / canvas.width;
            
            let imgWidth = maxImgWidth;
            let imgHeight = imgWidth * aspectRatio;
            
            // If image is too tall, scale it down
            if (imgHeight > maxImgHeight) {
              imgHeight = maxImgHeight;
              imgWidth = imgHeight / aspectRatio;
            }
            
            // Check if we need a new page for the visualization
            if (yPos + imgHeight + 10 > pageHeight - margin) {
              doc.addPage();
              yPos = margin;
            }
            
            // Add section title (changed from Chart to Visualization)
            doc.setFontSize(11);
            doc.setFont('helvetica', 'bold');
            doc.text('Visualization:', margin, yPos);
            yPos += 8;
            
            doc.setFontSize(10);
            doc.setFont('helvetica', 'normal');
            doc.text(`Chart Export: ${chartTitle}`, margin, yPos);
            yPos += 6;
            
            doc.addImage(imgData, 'PNG', margin, yPos, imgWidth, imgHeight);
            yPos += imgHeight + 15; // Extra spacing after visualization
            URL.revokeObjectURL(url);
            
            // Continue with data and insights
            addDataAndInsightsToPDF(doc, tableData, visualization, margin, pageWidth, pageHeight, yPos, query);
          }
        };
        img.onerror = () => {
          URL.revokeObjectURL(url);
          // Continue without chart
          addDataAndInsightsToPDF(doc, tableData, visualization, margin, pageWidth, pageHeight, yPos, query);
        };
        img.src = url;
        return; // Will continue in img.onload callback
      }
    }

    // If no chart, continue directly
    addDataAndInsightsToPDF(doc, tableData, visualization, margin, pageWidth, pageHeight, yPos, query);
    
  } catch (error) {
    console.error('Error exporting to PDF:', error);
    alert('Error exporting to PDF. Please try again.');
  }
};

// Helper function to add data and insights to PDF
const addDataAndInsightsToPDF = (
  doc: jsPDF,
  tableData: any[],
  visualization: any,
  margin: number,
  pageWidth: number,
  pageHeight: number,
  startYPos: number,
  query: string
) => {
  let yPos = startYPos;

  // Helper to check page break
  const checkPageBreak = (requiredHeight: number) => {
    if (yPos + requiredHeight > pageHeight - margin) {
      doc.addPage();
      yPos = margin;
      return true;
    }
    return false;
  };

  // 5. Data Table Section
  if (tableData && tableData.length > 0) {
    checkPageBreak(50);
    doc.setFontSize(11);
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(0, 0, 0); // Black text
    doc.text('Data', margin, yPos);
    yPos += 10;

    // Get columns
    const columns = Object.keys(tableData[0]);
    const colWidth = Math.min((pageWidth - 2 * margin) / columns.length, 40);
    
    // Table header
    doc.setFontSize(9);
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(0, 0, 0); // Black text
    columns.forEach((col, index) => {
      const colName = col.charAt(0).toUpperCase() + col.slice(1).replace(/_/g, ' ');
      doc.text(colName.substring(0, 15), margin + index * colWidth, yPos);
    });
    yPos += 7;

    // Table rows - display all rows (with automatic page breaks)
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(8);
    doc.setTextColor(0, 0, 0); // Black text
    
    tableData.forEach((row: any) => {
      checkPageBreak(6);
      
      columns.forEach((col, index) => {
        const value = row[col];
        const cellValue = typeof value === 'number' 
          ? (value >= 1000 ? formatCurrency(value).replace('$', '') : value.toString())
          : String(value || '');
        doc.text(cellValue.substring(0, 15), margin + index * colWidth, yPos);
      });
      yPos += 6;
    });
    
    yPos += 10; // Extra spacing after table
  }

  // 6. Insights Section (groups Key Metrics, Key Findings, and Recommendations)
  const hasKPIs = visualization?.kpis && visualization.kpis.length > 0;
  const hasFindings = visualization?.insights?.key_findings && visualization.insights.key_findings.length > 0;
  const hasRecommendations = visualization?.insights?.recommendations && visualization.insights.recommendations.length > 0;
  
  if (hasKPIs || hasFindings || hasRecommendations) {
    checkPageBreak(50);
    
    // Main Insights section header
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(0, 0, 0); // Black text
    doc.text('Insights', margin, yPos);
    yPos += 12;

    // 6a. Key Metrics (within Insights)
    if (hasKPIs) {
      doc.setFontSize(11);
      doc.setFont('helvetica', 'bold');
      doc.setTextColor(0, 0, 0); // Black text
      doc.text('Key Metrics', margin, yPos);
      yPos += 8;

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(9);
      doc.setTextColor(0, 0, 0); // Black text
      visualization.kpis.forEach((kpi: any) => {
        checkPageBreak(8);
        doc.text(`${kpi.label}: ${kpi.value}${kpi.trend ? ` (${kpi.trend})` : ''}`, margin, yPos);
        yPos += 8;
      });
      yPos += 8; // Extra spacing after Key Metrics
    }

    // 6b. Key Findings (within Insights)
    if (hasFindings) {
      checkPageBreak(35);
      doc.setFontSize(11);
      doc.setFont('helvetica', 'bold');
      doc.setTextColor(0, 0, 0); // Black text
      doc.text('Key Findings', margin, yPos);
      yPos += 8;

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(9);
      doc.setTextColor(0, 0, 0); // Black text
      visualization.insights.key_findings.forEach((finding: string) => {
        const lines = doc.splitTextToSize(`• ${finding}`, pageWidth - 2 * margin);
        lines.forEach((line: string) => {
          checkPageBreak(7);
          doc.text(line, margin, yPos);
          yPos += 7;
        });
        yPos += 3; // Spacing between findings
      });
      yPos += 8; // Extra spacing after findings
    }

    // 6c. Recommendations (within Insights)
    if (hasRecommendations) {
      checkPageBreak(35);
      doc.setFontSize(11);
      doc.setFont('helvetica', 'bold');
      doc.setTextColor(0, 0, 0); // Black text
      doc.text('Recommendations', margin, yPos);
      yPos += 8;

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(9);
      doc.setTextColor(0, 0, 0); // Black text
      visualization.insights.recommendations.forEach((rec: any) => {
        const text = `• ${rec.text}${rec.priority ? ` (${rec.priority} priority)` : ''}`;
        const lines = doc.splitTextToSize(text, pageWidth - 2 * margin);
        lines.forEach((line: string) => {
          checkPageBreak(7);
          doc.text(line, margin, yPos);
          yPos += 7;
        });
        yPos += 3; // Spacing between recommendations
      });
    }
  }

  // Generate filename from query/question - use same format as PNG (query as-is)
  const filename = query || 'quinsight_report';

  // Save the PDF
  doc.save(`${filename}.pdf`);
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

// Parse markdown bold (**text**) and return JSX elements
export const parseMarkdownBold = (text: string): React.ReactNode[] => {
  const parts: React.ReactNode[] = [];
  const regex = /\*\*(.+?)\*\*/g;
  let lastIndex = 0;
  let match;

  while ((match = regex.exec(text)) !== null) {
    // Add text before the match
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    // Add the bold text
    parts.push(React.createElement('strong', { key: match.index }, match[1]));
    lastIndex = regex.lastIndex;
  }

  // Add remaining text
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts.length > 0 ? parts : [text];
};