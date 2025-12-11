#!/usr/bin/env python3
"""
In-depth analysis of model test results

Analyzes test results to identify:
- Parsing issues and gaps
- Model performance by use case
- Response format patterns
- Recommendations

Usage:
    python scripts/analyze_model_results.py [results.json] [--output analysis.md]
"""

import json
import sys
import argparse
from collections import defaultdict
from datetime import datetime
from typing import Dict, Any, List


def analyze_results(results_file: str) -> Dict[str, Any]:
    """Perform in-depth analysis of test results."""
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    results = data.get('results', [])
    
    analysis = {
        'summary': {},
        'by_provider': defaultdict(lambda: {'success': 0, 'failed': 0, 'profile_required': 0}),
        'by_use_case': defaultdict(lambda: {'success': 0, 'failed': 0}),
        'parsing_issues': [],
        'response_formats': defaultdict(list),
        'performance': defaultdict(list),
        'recommendations': []
    }
    
    # Overall summary
    total = len(results)
    successful = sum(1 for r in results if r.get('success'))
    failed = sum(1 for r in results if not r.get('success'))
    profile_required = sum(1 for r in results if r.get('requires_inference_profile'))
    
    analysis['summary'] = {
        'total_tests': total,
        'successful': successful,
        'failed': failed,
        'profile_required': profile_required,
        'success_rate': (successful / total * 100) if total > 0 else 0
    }
    
    # Analyze by provider
    for result in results:
        provider = result.get('provider', 'Unknown')
        if result.get('success'):
            analysis['by_provider'][provider]['success'] += 1
        elif result.get('requires_inference_profile'):
            analysis['by_provider'][provider]['profile_required'] += 1
        else:
            analysis['by_provider'][provider]['failed'] += 1
    
    # Analyze by use case
    for result in results:
        use_case = result.get('use_case', 'unknown')
        if result.get('success'):
            analysis['by_use_case'][use_case]['success'] += 1
        else:
            analysis['by_use_case'][use_case]['failed'] += 1
    
    # Identify parsing issues
    for result in results:
        if not result.get('success') and 'full_response' in result:
            # Check if response exists but text wasn't extracted
            response = result['full_response']
            if isinstance(response, dict) and response:
                # Response exists but parsing failed
                analysis['parsing_issues'].append({
                    'model_id': result.get('model_id'),
                    'provider': result.get('provider'),
                    'use_case': result.get('use_case'),
                    'response_keys': list(response.keys()) if isinstance(response, dict) else [],
                    'error': result.get('error', '')
                })
    
    # Analyze response formats
    for result in results:
        if result.get('success') and 'full_response' in result:
            response = result['full_response']
            if isinstance(response, dict):
                format_type = identify_response_format(response)
                analysis['response_formats'][format_type].append({
                    'model_id': result.get('model_id'),
                    'provider': result.get('provider')
                })
    
    # Performance analysis
    for result in results:
        if result.get('success') and 'elapsed_time' in result:
            use_case = result.get('use_case')
            provider = result.get('provider')
            analysis['performance'][f"{provider}_{use_case}"].append(result['elapsed_time'])
    
    # Generate recommendations
    # Find models that work for all use cases
    model_success_by_use_case = defaultdict(lambda: defaultdict(int))
    for result in results:
        model_id = result.get('model_id')
        use_case = result.get('use_case')
        if result.get('success'):
            model_success_by_use_case[model_id][use_case] = 1
    
    all_use_cases = set(data.get('use_cases_tested', []))
    fully_working_models = []
    for model_id, use_cases in model_success_by_use_case.items():
        if set(use_cases.keys()) == all_use_cases:
            fully_working_models.append(model_id)
    
    analysis['recommendations'] = {
        'fully_working_models': fully_working_models,
        'parsing_improvements_needed': len(analysis['parsing_issues']),
        'models_requiring_profiles': profile_required
    }
    
    return analysis


def identify_response_format(response: Dict[str, Any]) -> str:
    """Identify the response format type."""
    if 'choices' in response and isinstance(response['choices'], list):
        if len(response['choices']) > 0:
            choice = response['choices'][0]
            if 'message' in choice and 'content' in choice.get('message', {}):
                return 'chat_completion'
    if 'content' in response:
        if isinstance(response['content'], list):
            return 'anthropic_list'
        elif isinstance(response['content'], str):
            return 'anthropic_string'
    if 'outputs' in response:
        return 'mistral_outputs'
    if 'results' in response:
        return 'amazon_results'
    if 'generations' in response:
        return 'cohere_generations'
    if 'completions' in response:
        return 'ai21_completions'
    if 'generation' in response:
        return 'meta_generation'
    return 'unknown'


def generate_analysis_report(analysis: Dict[str, Any], output_file: str = None):
    """Generate markdown report from analysis."""
    report = []
    report.append("# In-Depth Model Test Analysis")
    report.append("")
    report.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("")
    
    # Summary
    summary = analysis['summary']
    report.append("## Executive Summary")
    report.append("")
    report.append(f"- **Total Tests**: {summary['total_tests']}")
    report.append(f"- **Successful**: {summary['successful']} ({summary['success_rate']:.1f}%)")
    report.append(f"- **Failed**: {summary['failed']}")
    report.append(f"- **Require Inference Profile**: {summary['profile_required']}")
    report.append("")
    
    # By Provider
    report.append("## Results by Provider")
    report.append("")
    report.append("| Provider | Successful | Failed | Profile Required | Total | Success Rate |")
    report.append("|----------|------------|--------|------------------|-------|--------------|")
    for provider, stats in sorted(analysis['by_provider'].items()):
        total = stats['success'] + stats['failed'] + stats['profile_required']
        success_rate = (stats['success'] / total * 100) if total > 0 else 0
        report.append(f"| {provider} | {stats['success']} | {stats['failed']} | {stats['profile_required']} | {total} | {success_rate:.1f}% |")
    report.append("")
    
    # By Use Case
    report.append("## Results by Use Case")
    report.append("")
    report.append("| Use Case | Successful | Failed | Total | Success Rate |")
    report.append("|----------|------------|--------|-------|--------------|")
    for use_case, stats in sorted(analysis['by_use_case'].items()):
        total = stats['success'] + stats['failed']
        success_rate = (stats['success'] / total * 100) if total > 0 else 0
        report.append(f"| {use_case} | {stats['success']} | {stats['failed']} | {total} | {success_rate:.1f}% |")
    report.append("")
    
    # Parsing Issues
    if analysis['parsing_issues']:
        report.append("## ⚠️ Parsing Issues Identified")
        report.append("")
        report.append(f"Found {len(analysis['parsing_issues'])} cases where response exists but text extraction failed:")
        report.append("")
        for issue in analysis['parsing_issues'][:20]:  # Show first 20
            report.append(f"- **{issue['model_id']}** ({issue['provider']}) - {issue['use_case']}")
            report.append(f"  - Response keys: {', '.join(issue['response_keys'][:5])}")
            report.append(f"  - Error: {issue['error'][:100]}")
        report.append("")
    
    # Response Formats
    report.append("## Response Format Analysis")
    report.append("")
    for format_type, models in sorted(analysis['response_formats'].items()):
        report.append(f"### {format_type}")
        report.append(f"Used by {len(models)} models")
        report.append("")
        for model in models[:10]:  # Show first 10
            report.append(f"- `{model['model_id']}` ({model['provider']})")
        report.append("")
    
    # Recommendations
    recs = analysis['recommendations']
    report.append("## Recommendations")
    report.append("")
    report.append(f"### Fully Working Models ({len(recs['fully_working_models'])} models)")
    report.append("")
    for model_id in sorted(recs['fully_working_models']):
        report.append(f"- ✅ `{model_id}`")
    report.append("")
    
    if recs['parsing_improvements_needed'] > 0:
        report.append(f"### Parsing Improvements Needed")
        report.append(f"- {recs['parsing_improvements_needed']} models have responses but failed parsing")
        report.append("- Review response formats and update extraction logic")
        report.append("")
    
    report_text = "\n".join(report)
    
    if output_file:
        with open(output_file, 'w') as f:
            f.write(report_text)
        print(f"✓ Analysis report saved to: {output_file}")
    else:
        print(report_text)
    
    return report_text


def main():
    parser = argparse.ArgumentParser(description='Analyze model test results')
    parser.add_argument('results_file', nargs='?', default='thorough_all_models_results.json',
                       help='JSON file with test results')
    parser.add_argument('--output', help='Output markdown file')
    
    args = parser.parse_args()
    
    print("Analyzing test results...")
    analysis = analyze_results(args.results_file)
    
    output_file = args.output or 'MODEL_ANALYSIS_REPORT.md'
    generate_analysis_report(analysis, output_file)
    
    print(f"\nAnalysis complete!")
    print(f"  - Total tests: {analysis['summary']['total_tests']}")
    print(f"  - Success rate: {analysis['summary']['success_rate']:.1f}%")
    print(f"  - Parsing issues: {len(analysis['parsing_issues'])}")
    print(f"  - Fully working models: {len(analysis['recommendations']['fully_working_models'])}")


if __name__ == "__main__":
    main()
