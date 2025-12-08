#!/usr/bin/env python3
"""
Batch Compare FAQ vs Non-FAQ Path

Runs comparison tests for all FAQs in DynamoDB, comparing the FAQ path
(pre-configured SQL) with the Non-FAQ path (dynamic SQL generation).

Usage:
    python scripts/batch_compare_faq_vs_non_faq.py
    python scripts/batch_compare_faq_vs_non_faq.py [token]
    python scripts/batch_compare_faq_vs_non_faq.py --table-name quinstreet_FAQ_v2
"""

import boto3
import json
import sys
import subprocess
import time
from pathlib import Path
import argparse

# Try to import msal for OAuth
try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Color codes
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def get_all_faqs_from_dynamodb(table_name='quinstreet_FAQ'):
    """Get all FAQ IDs and questions from DynamoDB."""
    try:
        dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
        table = dynamodb.Table(table_name)
        
        faqs = []
        last_evaluated_key = None
        
        while True:
            scan_kwargs = {
                "ProjectionExpression": "question_id, question_text"
            }
            
            if last_evaluated_key:
                scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = table.scan(**scan_kwargs)
            
            for item in response.get('Items', []):
                question_id = item.get('question_id')
                question_text = item.get('question_text')
                
                if question_id and question_text:
                    faqs.append({
                        'id': str(question_id),
                        'question': str(question_text)
                    })
            
            last_evaluated_key = response.get('LastEvaluatedKey')
            if not last_evaluated_key:
                break
        
        return faqs
    except Exception as e:
        print_error(f"Failed to get FAQs from DynamoDB: {e}")
        return []

def get_auth_token():
    """Get OAuth token if Azure AD is enabled."""
    # Get Azure AD config
    config_path = Path(__file__).parent.parent / "env" / "dev.json"
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        azure_config = config.get("azure_ad", {"enabled": False, "tenant_id": "", "client_id": ""})
    except Exception:
        azure_config = {"enabled": False, "tenant_id": "", "client_id": ""}
    
    # Check if manual token provided
    manual_token = None
    if len(sys.argv) > 1 and sys.argv[1].startswith("eyJ") and len(sys.argv[1]) > 100:
        manual_token = sys.argv[1]
        return manual_token
    
    # Auto-acquire token if Azure AD enabled
    if azure_config.get("enabled", False) and azure_config.get("tenant_id") and azure_config.get("client_id") and MSAL_AVAILABLE:
        try:
            authority = f"https://login.microsoftonline.com/{azure_config['tenant_id']}"
            app = msal.PublicClientApplication(
                client_id=azure_config["client_id"],
                authority=authority,
            )
            scopes = [f"api://{azure_config['client_id']}/Quinstreet.Read"]
            
            # Try cached token first
            accounts = app.get_accounts()
            if accounts:
                result = app.acquire_token_silent(scopes, account=accounts[0])
                if result and "access_token" in result:
                    return result["access_token"]
            
            # If no cached token, use device code flow
            print_info("Azure AD authentication required...")
            print("=" * 80)
            flow = app.initiate_device_flow(scopes=scopes)
            if "user_code" in flow:
                print(f"\n1. Visit: {flow['verification_uri']}")
                print(f"2. Enter code: {flow['user_code']}")
                print("\nWaiting for authentication... (this may take up to 5 minutes)")
                print("=" * 80)
                result = app.acquire_token_by_device_flow(flow)
                if "access_token" in result:
                    print_success("✓ Authentication successful! Token acquired.")
                    return result["access_token"]
                else:
                    error = result.get("error_description", result.get("error", "Unknown error"))
                    print_error(f"✗ Authentication failed: {error}")
                    return None
            else:
                print_error(f"✗ Failed to initiate device flow: {flow.get('error_description', 'Unknown error')}")
                return None
        except Exception as e:
            print_error(f"OAuth token acquisition failed: {e}")
            if azure_config.get("enabled", False):
                print_error("Azure AD is enabled but token acquisition failed. Cannot proceed.")
                return None
    
    return None

def run_comparison(faq_id, question, token=None):
    """Run compare_faq_vs_non_faq.py for a single FAQ."""
    script_path = Path(__file__).parent / "compare_faq_vs_non_faq.py"
    
    cmd = ["python", str(script_path)]
    
    # Add token if provided
    if token:
        cmd.append(token)
    
    # Add FAQ ID and question
    cmd.append(faq_id)
    cmd.append(question)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout per comparison
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Comparison timed out after 5 minutes"
    except Exception as e:
        return False, "", str(e)

def main():
    parser = argparse.ArgumentParser(description='Batch compare FAQ vs Non-FAQ paths')
    parser.add_argument('--table-name', default='quinstreet_FAQ', help='DynamoDB table name')
    parser.add_argument('--delay', type=int, default=5, help='Delay between comparisons (seconds)')
    args, unknown = parser.parse_known_args()
    
    # Check for manual token in unknown args
    manual_token = None
    if unknown and unknown[0].startswith("eyJ") and len(unknown[0]) > 100:
        manual_token = unknown[0]
    
    print(f"{Colors.HEADER}{Colors.BOLD}")
    print("=" * 80)
    print("BATCH COMPARE: FAQ vs NON-FAQ PATH")
    print("=" * 80)
    print(Colors.ENDC)
    
    # Get auth token - Azure AD authentication is required
    token = manual_token or get_auth_token()
    if not token:
        print_error("No OAuth token available. Azure AD authentication is required.")
        sys.exit(1)
    
    # Get all FAQs from DynamoDB
    print(f"\n{Colors.BOLD}Fetching FAQs from DynamoDB...{Colors.ENDC}")
    print(f"  Table: {args.table_name}")
    faqs = get_all_faqs_from_dynamodb(args.table_name)
    
    if not faqs:
        print_error("No FAQs found in DynamoDB")
        sys.exit(1)
    
    print_success(f"Found {len(faqs)} FAQ(s) to compare")
    print(f"\n{Colors.BOLD}FAQs to test:{Colors.ENDC}")
    for i, faq in enumerate(faqs, 1):
        print(f"  {i}. {faq['id']}: {faq['question']}")
    
    # Run comparisons
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"RUNNING COMPARISONS")
    print(f"{'='*80}{Colors.ENDC}\n")
    
    results = []
    start_time = time.time()
    
    for i, faq in enumerate(faqs, 1):
        faq_id = faq['id']
        question = faq['question']
        
        print(f"\n{Colors.BOLD}[{i}/{len(faqs)}] Testing: {faq_id} - {question}{Colors.ENDC}")
        print(f"{Colors.OKCYAN}{'─'*80}{Colors.ENDC}")
        
        comparison_start = time.time()
        success, stdout, stderr = run_comparison(faq_id, question, token)
        comparison_duration = time.time() - comparison_start
        
        if success:
            print_success(f"✓ Comparison completed ({comparison_duration:.2f}s)")
            results.append({
                'faq_id': faq_id,
                'question': question,
                'status': 'SUCCESS',
                'duration': comparison_duration
            })
        else:
            print_error(f"✗ Comparison failed ({comparison_duration:.2f}s)")
            if stderr:
                print(f"{Colors.WARNING}Error: {stderr[:200]}{Colors.ENDC}")
            results.append({
                'faq_id': faq_id,
                'question': question,
                'status': 'FAILED',
                'duration': comparison_duration,
                'error': stderr[:200] if stderr else "Unknown error"
            })
        
        # Delay between comparisons (except for last one)
        if i < len(faqs):
            print(f"\n{Colors.OKCYAN}Waiting {args.delay} seconds before next comparison...{Colors.ENDC}")
            time.sleep(args.delay)
    
    # Summary
    total_duration = time.time() - start_time
    successful = sum(1 for r in results if r['status'] == 'SUCCESS')
    failed = len(results) - successful
    
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"BATCH COMPARISON SUMMARY")
    print(f"{'='*80}{Colors.ENDC}\n")
    
    print(f"{Colors.BOLD}Overall Results:{Colors.ENDC}")
    print(f"  Total FAQs Tested: {len(results)}")
    print(f"  Successful: {Colors.OKGREEN}{successful}{Colors.ENDC}")
    print(f"  Failed: {Colors.FAIL}{failed}{Colors.ENDC}")
    print(f"  Success Rate: {(successful/len(results)*100):.1f}%")
    print(f"  Total Duration: {total_duration:.2f}s")
    print(f"  Average per FAQ: {total_duration/len(results):.2f}s")
    
    if failed > 0:
        print(f"\n{Colors.BOLD}{Colors.FAIL}Failed Comparisons:{Colors.ENDC}")
        for result in results:
            if result['status'] == 'FAILED':
                print(f"  • {result['faq_id']}: {result['question']}")
                if 'error' in result:
                    print(f"    Error: {result['error']}")
    
    print(f"\n{Colors.BOLD}Detailed Results:{Colors.ENDC}")
    for result in results:
        status_color = Colors.OKGREEN if result['status'] == 'SUCCESS' else Colors.FAIL
        print(f"  {status_color}{result['status']:8}{Colors.ENDC} {result['faq_id']:12} ({result['duration']:>6.2f}s) - {result['question']}")
    
    print(f"\n{Colors.OKGREEN}✓ Batch comparison complete!{Colors.ENDC}\n")
    
    # Exit with error code if any failed
    sys.exit(0 if failed == 0 else 1)

if __name__ == "__main__":
    main()

