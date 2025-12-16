#!/usr/bin/env python3
"""
Generate TEST_OUTPUTS_README.md from log files

Extracts actual response data from all priority log files and creates
a comprehensive README with all outputs for verification.
"""

import json
import glob
from pathlib import Path
from datetime import datetime

FAQ_QUESTIONS = [
    {"id": "faq_001", "description": "Revenue this month"},
    {"id": "faq_002", "description": "Revenue last month"},
    {"id": "faq_003", "description": "Revenue this week"},
    {"id": "faq_004", "description": "Revenue past 4 weeks"},
    {"id": "faq_005", "description": "Revenue past 3 months"},
    {"id": "faq_006", "description": "Show inquiries, revenue and RPI for past 13 months"},
    {"id": "faq_007", "description": "Top 5 clients by Revenue (last 3 months)"},
    {"id": "faq_008", "description": "Top 5 publishers by Media Margin$"},
]

NON_FAQ_QUESTIONS = [
    "Revenue this month",
    "Revenue last month",
    "Revenue this week",
    "Revenue past 4 weeks",
    "Revenue past 3 months",
    "Show inquiries, revenue and RPI for past 13 months",
    "Top 5 clients by Revenue last 3 months",
    "Top 5 publishers by Media Margin",
]

MODEL_CONFIGS = {
    "llama4-scout": {
        "supervisor": "us.meta.llama4-scout-17b-instruct-v1:0",
        "metadata": "us.meta.llama4-scout-17b-instruct-v1:0",
        "sql_generation": "us.meta.llama4-scout-17b-instruct-v1:0",
        "sql_authorization": "us.meta.llama4-scout-17b-instruct-v1:0",
        "visualization": "us.meta.llama4-scout-17b-instruct-v1:0",
        "description": "All Llama4 Scout Models"
    },
    "qwen3": {
        "supervisor": "qwen.qwen3-32b-v1:0",
        "metadata": "qwen.qwen3-32b-v1:0",
        "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
        "sql_authorization": "qwen.qwen3-32b-v1:0",
        "visualization": "qwen.qwen3-32b-v1:0",
        "description": "All Qwen3 Models"
    },
    "priority2": {
        "supervisor": "qwen.qwen3-32b-v1:0",
        "metadata": "qwen.qwen3-32b-v1:0",
        "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
        "sql_authorization": "mistral.mixtral-8x7b-instruct-v0:1",
        "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
        "description": "Qwen + Mistral"
    },
    "priority3": {
        "supervisor": "google.gemma-3-4b-it",
        "metadata": "qwen.qwen3-32b-v1:0",
        "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
        "sql_authorization": "qwen.qwen3-32b-v1:0",
        "visualization": "google.gemma-3-4b-it",
        "description": "Google Gemma + Qwen"
    },
    "priority4": {
        "supervisor": "anthropic.claude-3-haiku-20240307-v1:0",
        "metadata": "anthropic.claude-3-haiku-20240307-v1:0",
        "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
        "sql_authorization": "qwen.qwen3-32b-v1:0",
        "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
        "description": "Claude Haiku + Mistral"
    },
    "priority5": {
        "supervisor": "anthropic.claude-3-haiku-20240307-v1:0",
        "metadata": "anthropic.claude-3-haiku-20240307-v1:0",
        "sql_generation": "mistral.mixtral-8x7b-instruct-v0:1",
        "sql_authorization": "mistral.mixtral-8x7b-instruct-v0:1",
        "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
        "description": "Claude Haiku + Mistral (Full)"
    }
}

def format_module_timings(component_timings, is_faq=True):
    """Format module-level timing details."""
    if not component_timings:
        return "*Timings not available*"
    
    output = []
    output.append("**Module-Level Timings:**")
    output.append("")
    
    if is_faq:
        # FAQ path: faq_lambda_time, viz_time, overhead, total
        total = component_timings.get('total', 0)
        faq_lambda = component_timings.get('faq_lambda_time', 0)
        viz_time = component_timings.get('viz_time', 0)
        overhead = component_timings.get('overhead', 0)
        
        output.append(f"- **Total Time**: {total:.3f}s")
        output.append(f"- **FAQ Lambda Time**: {faq_lambda:.3f}s ({faq_lambda/total*100:.1f}%)" if total > 0 else "- **FAQ Lambda Time**: N/A")
        output.append(f"- **Visualization Time**: {viz_time:.3f}s ({viz_time/total*100:.1f}%)" if total > 0 else "- **Visualization Time**: N/A")
        output.append(f"- **Overhead**: {overhead:.3f}s ({overhead/total*100:.1f}%)" if total > 0 else "- **Overhead**: N/A")
    else:
        # Non-FAQ path: metadata_time, queryexec_time, viz_time, overhead, total
        total = component_timings.get('total', 0)
        metadata_time = component_timings.get('metadata_time', 0)
        queryexec_time = component_timings.get('queryexec_time', 0)
        viz_time = component_timings.get('viz_time', 0)
        overhead = component_timings.get('overhead', 0)
        
        output.append(f"- **Total Time**: {total:.3f}s")
        output.append(f"- **Metadata Time**: {metadata_time:.3f}s ({metadata_time/total*100:.1f}%)" if total > 0 else "- **Metadata Time**: N/A")
        output.append(f"- **Query Execution Time**: {queryexec_time:.3f}s ({queryexec_time/total*100:.1f}%)" if total > 0 else "- **Query Execution Time**: N/A")
        output.append(f"- **Visualization Time**: {viz_time:.3f}s ({viz_time/total*100:.1f}%)" if total > 0 else "- **Visualization Time**: N/A")
        output.append(f"- **Overhead**: {overhead:.3f}s ({overhead/total*100:.1f}%)" if total > 0 else "- **Overhead**: N/A")
    
    return "\n".join(output)

def format_response_data(response_data, max_rows=10, max_viz_length=5000):
    """Format response data for display in README."""
    if not response_data:
        return "*No response data available*"
    
    output = []
    
    # Query
    if 'query' in response_data:
        output.append(f"**SQL Query:**\n```sql\n{response_data['query']}\n```\n")
    
    # Data
    if 'data' in response_data:
        data = response_data['data']
        if isinstance(data, list):
            output.append(f"**Data Rows:** {len(data)}\n")
            if len(data) > 0:
                output.append("**Sample Data (first few rows):**\n```json")
                sample = data[:max_rows]
                output.append(json.dumps(sample, indent=2))
                output.append("```\n")
                if len(data) > max_rows:
                    output.append(f"*... and {len(data) - max_rows} more rows*\n")
        else:
            output.append(f"**Data:** {json.dumps(data, indent=2)}\n")
    
    # Visualization
    if 'visualization' in response_data:
        viz = response_data['visualization']
        if isinstance(viz, dict):
            viz_str = json.dumps(viz, indent=2)
            if len(viz_str) > max_viz_length:
                viz_str = viz_str[:max_viz_length] + "\n... (truncated)"
            output.append(f"**Visualization:**\n```json\n{viz_str}\n```\n")
        else:
            output.append(f"**Visualization:** {viz}\n")
    
    # Error
    if 'error' in response_data:
        output.append(f"**Error:** {response_data['error']}\n")
    
    return "\n".join(output) if output else "*No data available*"

def generate_readme():
    """Generate the TEST_OUTPUTS_README.md file."""
    reports_dir = Path(__file__).parent / "test2"
    readme_path = reports_dir / "TEST_OUTPUTS_README.md"
    
    content = []
    content.append("# Test Outputs Verification - All Priority Combinations")
    content.append("")
    content.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    content.append("")
    content.append("This document contains the actual outputs/responses returned for all test questions across all 5 priority model combinations. Use this to verify the correctness of responses.")
    content.append("")
    content.append("---")
    content.append("")
    content.append("## Overview")
    content.append("")
    content.append("This README documents the actual API responses for:")
    content.append("- **8 FAQ questions** (faq_001 through faq_008)")
    content.append("- **8 Non-FAQ questions** (natural language queries)")
    content.append("- **5 Priority model combinations** (Priority1 through Priority5)")
    content.append("")
    content.append("**Note**: All response data shown below is extracted from test log files. If response data is missing, tests may need to be re-run with the updated test script.")
    content.append("")
    content.append("---")
    content.append("")
    content.append("## Response Structure")
    content.append("")
    content.append("### FAQ Path Response Format")
    content.append("```json")
    content.append("{")
    content.append('  "query": "<SQL query>",')
    content.append('  "data": [<array of result rows>],')
    content.append('  "visualization": {')
    content.append('    "status": "complete",')
    content.append('    "kpis": [...],')
    content.append('    "data": {...},')
    content.append('    "visualization": {...},')
    content.append('    "insights": {...},')
    content.append('    "metadata": {...}')
    content.append("  }")
    content.append("}")
    content.append("```")
    content.append("")
    content.append("### Non-FAQ Path Response Format")
    content.append("```json")
    content.append("{")
    content.append('  "query": "<SQL query>",')
    content.append('  "data": [<array of result rows>],')
    content.append('  "visualization": {')
    content.append('    "status": "complete",')
    content.append('    "kpis": [...],')
    content.append('    "data": {...},')
    content.append('    "visualization": {...},')
    content.append('    "insights": {...},')
    content.append('    "metadata": {...}')
    content.append("  }")
    content.append("}")
    content.append("")
    content.append("---")
    content.append("")
    
    # Process each priority
    for priority_num in range(1, 6):
        priority = f"priority{priority_num}"
        config = MODEL_CONFIGS[priority]
        
        # Find log file in test2 folder
        log_files = glob.glob(str(reports_dir / f"priority_{priority}_log_*.json"))
        if not log_files:
            content.append(f"## Priority {priority_num}: {config['description']}")
            content.append("")
            content.append("*No log file found*")
            content.append("")
            continue
        
        log_file = log_files[0]
        with open(log_file, 'r') as f:
            log_data = json.load(f)
        
        content.append(f"## Priority {priority_num}: {config['description']}")
        content.append("")
        content.append("**Model Configuration:**")
        content.append(f"- Supervisor: `{config['supervisor']}`")
        content.append(f"- Metadata: `{config['metadata']}`")
        content.append(f"- SQL Generation: `{config['sql_generation']}`")
        content.append(f"- SQL Authorization: `{config['sql_authorization']}`")
        content.append(f"- Visualization: `{config['visualization']}`")
        content.append("")
        content.append("### FAQ Questions")
        content.append("")
        
        # Process FAQ results
        faq_results = log_data.get('faq_results', [])
        for i, faq_q in enumerate(FAQ_QUESTIONS):
            faq_id = faq_q['id']
            result = next((r for r in faq_results if r.get('faq_id') == faq_id), None)
            
            content.append(f"#### {faq_id.upper()}: {faq_q['description']}")
            if result:
                status = "✅ Success" if result.get('success') else "❌ Failed"
                duration = result.get('duration', 0)
                row_count = result.get('row_count', 0)
                has_viz = result.get('has_viz', False)
                has_error = result.get('has_error', False)
                
                content.append(f"**Status**: {status}")
                content.append(f"**Duration**: {duration:.2f}s")
                content.append(f"**Rows Returned**: {row_count}")
                content.append(f"**Has Visualization**: {has_viz}")
                if has_error:
                    content.append(f"**Error**: {result.get('error', 'Unknown')}")
                content.append("")
                
                # Module timings
                component_timings = result.get('component_timings', {})
                content.append(format_module_timings(component_timings, is_faq=True))
                content.append("")
                
                # Response data
                response_data = result.get('response_data')
                if response_data:
                    content.append("**Response Data:**")
                    content.append("")
                    content.append(format_response_data(response_data))
                else:
                    content.append("**Response Data**: *Not available in log file*")
                    content.append("")
            else:
                content.append("**Status**: ⚠️ Not tested")
                content.append("")
            
            content.append("---")
            content.append("")
        
        # Process Non-FAQ results
        content.append("### Non-FAQ Questions")
        content.append("")
        
        non_faq_results = log_data.get('non_faq_results', [])
        for i, question in enumerate(NON_FAQ_QUESTIONS):
            result = non_faq_results[i] if i < len(non_faq_results) else None
            
            content.append(f"#### {i+1}. {question}")
            if result:
                status = "✅ Success" if result.get('success') else "❌ Failed"
                duration = result.get('duration', 0)
                row_count = result.get('row_count', 0)
                has_viz = result.get('has_viz', False)
                has_query = result.get('has_query', False)
                has_error = result.get('has_error', False)
                
                content.append(f"**Status**: {status}")
                content.append(f"**Duration**: {duration:.2f}s")
                content.append(f"**Rows Returned**: {row_count}")
                content.append(f"**Has Query**: {has_query}")
                content.append(f"**Has Visualization**: {has_viz}")
                if has_error:
                    content.append(f"**Error**: {result.get('error', 'Unknown')}")
                content.append("")
                
                # Module timings
                component_timings = result.get('component_timings', {})
                content.append(format_module_timings(component_timings, is_faq=False))
                content.append("")
                
                # Response data
                response_data = result.get('response_data')
                if response_data:
                    content.append("**Response Data:**")
                    content.append("")
                    content.append(format_response_data(response_data))
                else:
                    content.append("**Response Data**: *Not available in log file*")
                    content.append("")
            else:
                content.append("**Status**: ⚠️ Not tested")
                content.append("")
            
            content.append("---")
            content.append("")
    
    # Write README
    with open(readme_path, 'w') as f:
        f.write('\n'.join(content))
    
    print(f"✅ Generated TEST_OUTPUTS_README.md at {readme_path}")

if __name__ == "__main__":
    generate_readme()
