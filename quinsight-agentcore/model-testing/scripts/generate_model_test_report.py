#!/usr/bin/env python3
"""
Generate comprehensive report from model test results

Usage:
    python scripts/generate_model_test_report.py <results.json> [--output report.md]
"""

import json
import sys
import argparse
from datetime import datetime
from collections import defaultdict


def generate_report(results_file: str, output_file: str = None):
    """Generate markdown report from test results."""
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    results = data.get('results', [])
    use_cases = data.get('use_cases_tested', [])
    region = data.get('region', 'unknown')
    timestamp = data.get('timestamp', '')
    
    # Organize results
    by_model = defaultdict(list)
    by_use_case = defaultdict(list)
    by_provider = defaultdict(lambda: {'success': 0, 'failed': 0, 'requires_profile': 0})
    
    successful_models = set()
    failed_models = set()
    profile_required_models = set()
    
    for result in results:
        model_id = result['model_id']
        use_case = result['use_case']
        provider = result['provider']
        
        by_model[model_id].append(result)
        by_use_case[use_case].append(result)
        
        if result.get('success'):
            by_provider[provider]['success'] += 1
            successful_models.add(model_id)
        elif result.get('requires_inference_profile'):
            by_provider[provider]['requires_profile'] += 1
            profile_required_models.add(model_id)
        else:
            by_provider[provider]['failed'] += 1
            failed_models.add(model_id)
    
    # Generate report
    report = []
    report.append("# Comprehensive Bedrock Model Test Report")
    report.append("")
    report.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"**Test Date**: {timestamp}")
    report.append(f"**Region**: {region}")
    report.append(f"**Use Cases Tested**: {', '.join(use_cases)}")
    report.append(f"**Total Tests**: {len(results)}")
    report.append("")
    
    # Summary
    report.append("## Executive Summary")
    report.append("")
    report.append(f"- **Total Models Tested**: {len(by_model)}")
    report.append(f"- **Successful Models**: {len(successful_models)}")
    report.append(f"- **Failed Models**: {len(failed_models)}")
    report.append(f"- **Models Requiring Inference Profile**: {len(profile_required_models)}")
    report.append(f"- **Overall Success Rate**: {len(successful_models) / len(by_model) * 100:.1f}%")
    report.append("")
    
    # Results by Provider
    report.append("## Results by Provider")
    report.append("")
    report.append("| Provider | Successful | Failed | Requires Profile | Total | Success Rate |")
    report.append("|----------|------------|--------|------------------|-------|--------------|")
    for provider in sorted(by_provider.keys()):
        stats = by_provider[provider]
        total = stats['success'] + stats['failed'] + stats['requires_profile']
        success_rate = (stats['success'] / total * 100) if total > 0 else 0
        report.append(f"| {provider} | {stats['success']} | {stats['failed']} | {stats['requires_profile']} | {total} | {success_rate:.1f}% |")
    report.append("")
    
    # Successful Models
    report.append("## ✅ Successful Models")
    report.append("")
    report.append("These models successfully responded to test prompts:")
    report.append("")
    report.append("| Model ID | Provider | Use Cases Working | Avg Response Time |")
    report.append("|----------|----------|-------------------|-------------------|")
    
    for model_id in sorted(successful_models):
        model_results = by_model[model_id]
        working_use_cases = [r['use_case'] for r in model_results if r.get('success')]
        avg_time = sum(r['elapsed_time'] for r in model_results if r.get('success')) / len(working_use_cases) if working_use_cases else 0
        provider = model_results[0]['provider']
        report.append(f"| `{model_id}` | {provider} | {len(working_use_cases)}/{len(use_cases)} | {avg_time:.2f}s |")
    report.append("")
    
    # Detailed Results for Successful Models
    report.append("### Detailed Results - Successful Models")
    report.append("")
    
    for model_id in sorted(successful_models):
        model_results = by_model[model_id]
        successful_results = [r for r in model_results if r.get('success')]
        
        if not successful_results:
            continue
        
        report.append(f"#### {model_id}")
        report.append("")
        report.append(f"**Provider**: {successful_results[0]['provider']}")
        report.append("")
        
        for result in successful_results:
            use_case_name = result['use_case_name']
            elapsed_time = result['elapsed_time']
            output_preview = result.get('output_preview', '')[:200]
            
            report.append(f"**{use_case_name}** ({elapsed_time:.2f}s):")
            report.append(f"```")
            report.append(f"{output_preview}")
            report.append(f"```")
            report.append("")
            report.append(f"**API Endpoint**: `{result.get('api_endpoint', 'N/A')}`")
            report.append("")
            report.append(f"**Request Payload**:")
            report.append(f"```json")
            report.append(json.dumps(result.get('request_payload', {}), indent=2))
            report.append(f"```")
            report.append("")
            report.append("---")
            report.append("")
    
    # Models Requiring Inference Profile
    if profile_required_models:
        report.append("## ⚠️ Models Requiring Inference Profile")
        report.append("")
        report.append("These models require an inference profile and cannot be invoked directly:")
        report.append("")
        for model_id in sorted(profile_required_models):
            model_results = by_model[model_id]
            provider = model_results[0]['provider']
            report.append(f"- `{model_id}` ({provider})")
        report.append("")
    
    # Failed Models
    report.append("## ❌ Failed Models")
    report.append("")
    report.append("These models failed to respond or returned errors:")
    report.append("")
    
    # Group failures by error type
    error_types = defaultdict(list)
    for model_id in failed_models:
        model_results = by_model[model_id]
        for result in model_results:
            if not result.get('success'):
                error = result.get('error', 'Unknown error')
                error_code = result.get('error_code', '')
                error_key = f"{error_code}: {error[:100]}"
                error_types[error_key].append((model_id, result))
    
    for error_key, models in sorted(error_types.items()):
        report.append(f"### {error_key}")
        report.append("")
        for model_id, result in models:
            provider = result['provider']
            use_case = result['use_case_name']
            report.append(f"- `{model_id}` ({provider}) - {use_case}")
        report.append("")
    
    # Recommendations
    report.append("## Recommendations")
    report.append("")
    report.append("### Models Ready for Production Use")
    report.append("")
    for model_id in sorted(successful_models):
        model_results = by_model[model_id]
        working_use_cases = [r['use_case'] for r in model_results if r.get('success')]
        if len(working_use_cases) == len(use_cases):
            provider = model_results[0]['provider']
            report.append(f"- ✅ `{model_id}` ({provider}) - All use cases working")
    report.append("")
    
    report.append("### Next Steps")
    report.append("")
    report.append("1. Review successful models for your use cases")
    report.append("2. Test successful models with real application workloads")
    report.append("3. For models requiring inference profiles, set up inference profiles if needed")
    report.append("4. Monitor performance and costs for selected models")
    report.append("")
    
    # Write report
    report_text = "\n".join(report)
    
    if output_file:
        with open(output_file, 'w') as f:
            f.write(report_text)
        print(f"✓ Report saved to: {output_file}")
    else:
        print(report_text)
    
    return report_text


def main():
    parser = argparse.ArgumentParser(description='Generate report from model test results')
    parser.add_argument('results_file', help='JSON file with test results')
    parser.add_argument('--output', help='Output markdown file (default: print to stdout)')
    args = parser.parse_args()
    
    generate_report(args.results_file, args.output)


if __name__ == "__main__":
    main()
