#!/usr/bin/env python3
"""
Comprehensive Supervisor Agent Routing Test Suite

This test suite verifies that:
1. Supervisor Agent is being invoked correctly
2. Request routing works properly (FAQ vs Non-FAQ paths)
3. Agent orchestration functions correctly
4. Error handling works as expected
5. Authentication and authorization are enforced
6. Response structure is correct
7. Streaming responses work properly

Usage:
    python supervisor-testing/test_supervisor_routing.py
    python supervisor-testing/test_supervisor_routing.py --test faq
    python supervisor-testing/test_supervisor_routing.py --test non-faq
    python supervisor-testing/test_supervisor_routing.py --test all --verbose
"""

import requests
import boto3
import json
import sys
import time
import os
import uuid
from urllib.parse import quote
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

# Try to import msal for OAuth
try:
    import msal  # type: ignore
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Color codes for output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class TestStatus(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"
    ERROR = "ERROR"

@dataclass
class TestResult:
    name: str
    status: TestStatus
    message: str
    duration: float
    details: Optional[Dict[str, Any]] = None

class SupervisorAgentTestSuite:
    """Comprehensive test suite for Supervisor Agent routing and orchestration."""
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.region = 'us-west-2'
        self.supervisor_url = None
        self.auth_token = None
        self.auth_headers = {}
        self.test_results: List[TestResult] = []
        self.config = None
        
        # Initialize configuration
        self._load_config()
        
    def _load_config(self):
        """Load configuration from env/dev.json"""
        config_path = Path(__file__).parent.parent / "env" / "dev.json"
        try:
            with open(config_path, 'r') as f:
                self.config = json.load(f)
        except Exception as e:
            self._print_error(f"Failed to load config: {e}")
            sys.exit(1)
    
    def _print_error(self, text: str):
        """Print error message"""
        print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")
    
    def _print_success(self, text: str):
        """Print success message"""
        print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")
    
    def _print_info(self, text: str):
        """Print info message"""
        print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")
    
    def _print_warning(self, text: str):
        """Print warning message"""
        print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")
    
    def _print_step(self, num: int, title: str):
        """Print step header"""
        print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
        print(f"STEP {num}: {title}")
        print(f"{'='*80}{Colors.ENDC}")
    
    def _print_test_header(self, test_name: str):
        """Print test header"""
        print(f"\n{Colors.BOLD}{Colors.HEADER}{'─'*80}")
        print(f"TEST: {test_name}")
        print(f"{'─'*80}{Colors.ENDC}")
    
    def _record_result(self, name: str, status: TestStatus, message: str, 
                       duration: float, details: Optional[Dict[str, Any]] = None):
        """Record test result"""
        result = TestResult(name, status, message, duration, details)
        self.test_results.append(result)
        
        # Print result
        status_symbol = {
            TestStatus.PASS: f"{Colors.OKGREEN}✓ PASS{Colors.ENDC}",
            TestStatus.FAIL: f"{Colors.FAIL}✗ FAIL{Colors.ENDC}",
            TestStatus.SKIP: f"{Colors.WARNING}⊘ SKIP{Colors.ENDC}",
            TestStatus.ERROR: f"{Colors.FAIL}✗ ERROR{Colors.ENDC}"
        }
        
        print(f"{status_symbol[status]}: {name} ({duration:.2f}s)")
        if message:
            print(f"  {message}")
        if details and self.verbose:
            print(f"  Details: {json.dumps(details, indent=2)}")
    
    def setup(self) -> bool:
        """Setup test environment - get endpoint and authentication"""
        try:
            self._print_step(1, "SETUP TEST ENVIRONMENT")
            
            # Get Supervisor endpoint
            self._print_info("Locating Supervisor Agent endpoint...")
            cf_client = boto3.client('cloudformation', region_name=self.region)
            
            # Try V2 stack first, then fall back to V1
            stack_name = None
            try:
                response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntimeV2')
                stack_name = 'QuinstreetAgentCoreRuntimeV2'
                self._print_info("Found V2 stack")
            except Exception:
                try:
                    response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
                    stack_name = 'QuinstreetAgentCoreRuntime'
                    self._print_info("Found V1 stack")
                except Exception as e:
                    self._print_error(f"Failed to find runtime stack: {e}")
                    return False
            
            outputs = response['Stacks'][0]['Outputs']
            runtime_arn = None
            
            # Try different output key names
            for key in ['AgentCoreRuntimeArn', 'SupervisorAgentRuntimeArn']:
                matching = [o['OutputValue'] for o in outputs if o['OutputKey'] == key]
                if matching:
                    runtime_arn = matching[0]
                    break
            
            if not runtime_arn:
                self._print_error("Could not find runtime ARN in stack outputs")
                return False
            
            encoded_arn = quote(runtime_arn, safe='')
            self.supervisor_url = f'https://bedrock-agentcore.{self.region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
            
            self._print_success(f"Found Supervisor endpoint: {self.supervisor_url}")
            
            # Get authentication token
            self._print_info("Getting authentication token...")
            if not self._get_auth_token():
                return False
            
            self._print_success("Test environment setup complete")
            return True
            
        except Exception as e:
            self._print_error(f"Setup failed: {e}")
            import traceback
            if self.verbose:
                traceback.print_exc()
            return False
    
    def _get_auth_token(self) -> bool:
        """Get Azure AD authentication token"""
        azure_config = self.config.get("azure_ad", {})
        
        if not azure_config.get("enabled", False):
            self._print_warning("Azure AD not enabled - some tests may fail")
            return False
        
        if not MSAL_AVAILABLE:
            self._print_error("msal library not available - install with: pip install msal")
            return False
        
        try:
            tenant_id = azure_config.get("tenant_id")
            client_id = azure_config.get("client_id")
            
            if not tenant_id or not client_id:
                self._print_error("Azure AD tenant_id or client_id not configured")
                return False
            
            authority = f"https://login.microsoftonline.com/{tenant_id}"
            app = msal.PublicClientApplication(
                client_id=client_id,
                authority=authority,
            )
            scopes = [f"api://{client_id}/Quinstreet.Read"]
            
            # Try cached token first
            accounts = app.get_accounts()
            if accounts:
                result = app.acquire_token_silent(scopes, account=accounts[0])
                if result and "access_token" in result:
                    self.auth_token = result["access_token"]
                    self.auth_headers = {"Authorization": f"Bearer {self.auth_token}"}
                    self._print_info("Using cached OAuth token")
                    return True
            
            # Device code flow
            self._print_info("Initiating device code flow...")
            flow = app.initiate_device_flow(scopes=scopes)
            if "user_code" in flow:
                print(f"\n1. Visit: {flow['verification_uri']}")
                print(f"2. Enter code: {flow['user_code']}")
                print("\nWaiting for authentication...")
                
                result = app.acquire_token_by_device_flow(flow)
                if "access_token" in result:
                    self.auth_token = result["access_token"]
                    self.auth_headers = {"Authorization": f"Bearer {self.auth_token}"}
                    self._print_success("Authentication successful")
                    return True
                else:
                    error = result.get("error_description", result.get("error", "Unknown error"))
                    self._print_error(f"Authentication failed: {error}")
                    return False
            else:
                self._print_error(f"Failed to initiate device flow: {flow.get('error_description', 'Unknown error')}")
                return False
                
        except Exception as e:
            self._print_error(f"Token acquisition failed: {e}")
            if self.verbose:
                import traceback
                traceback.print_exc()
            return False
    
    def test_supervisor_endpoint_accessible(self) -> bool:
        """Test 1: Verify Supervisor endpoint is accessible"""
        self._print_test_header("Supervisor Endpoint Accessibility")
        start_time = time.time()
        
        try:
            if not self.supervisor_url:
                self._record_result(
                    "Endpoint Accessibility",
                    TestStatus.FAIL,
                    "Supervisor URL not set",
                    time.time() - start_time
                )
                return False
            
            # Test basic connectivity (without auth, should get auth error, not connection error)
            response = requests.post(
                self.supervisor_url,
                json={"test": "ping"},
                timeout=10
            )
            
            # Any response (even 401/403) means endpoint is accessible
            if response.status_code in [200, 401, 403, 400]:
                self._record_result(
                    "Endpoint Accessibility",
                    TestStatus.PASS,
                    f"Endpoint accessible (status: {response.status_code})",
                    time.time() - start_time,
                    {"status_code": response.status_code}
                )
                return True
            else:
                self._record_result(
                    "Endpoint Accessibility",
                    TestStatus.FAIL,
                    f"Unexpected status code: {response.status_code}",
                    time.time() - start_time,
                    {"status_code": response.status_code, "response": response.text[:200]}
                )
                return False
                
        except requests.exceptions.ConnectionError:
            self._record_result(
                "Endpoint Accessibility",
                TestStatus.FAIL,
                "Connection refused - endpoint may not be deployed",
                time.time() - start_time
            )
            return False
        except Exception as e:
            self._record_result(
                "Endpoint Accessibility",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            return False
    
    def test_auth_required(self) -> bool:
        """Test 2: Verify authentication is required"""
        self._print_test_header("Authentication Requirement")
        start_time = time.time()
        
        try:
            if not self.supervisor_url:
                self._record_result(
                    "Auth Requirement",
                    TestStatus.SKIP,
                    "Supervisor URL not set",
                    time.time() - start_time
                )
                return False
            
            # Send request without auth
            response = requests.post(
                self.supervisor_url,
                json={"question_id": "faq_001"},
                timeout=10
            )
            
            if response.status_code == 401 or response.status_code == 403:
                self._record_result(
                    "Auth Requirement",
                    TestStatus.PASS,
                    f"Authentication required (status: {response.status_code})",
                    time.time() - start_time,
                    {"status_code": response.status_code}
                )
                return True
            elif response.status_code == 200:
                self._record_result(
                    "Auth Requirement",
                    TestStatus.FAIL,
                    "Request succeeded without authentication - security issue!",
                    time.time() - start_time,
                    {"status_code": response.status_code}
                )
                return False
            else:
                self._record_result(
                    "Auth Requirement",
                    TestStatus.FAIL,
                    f"Unexpected status code: {response.status_code}",
                    time.time() - start_time,
                    {"status_code": response.status_code}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "Auth Requirement",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            return False
    
    def test_faq_path_routing(self) -> bool:
        """Test 3: Verify FAQ path routing works"""
        self._print_test_header("FAQ Path Routing")
        start_time = time.time()
        
        try:
            if not self.supervisor_url or not self.auth_token:
                self._record_result(
                    "FAQ Path Routing",
                    TestStatus.SKIP,
                    "Endpoint or auth token not available",
                    time.time() - start_time
                )
                return False
            
            # Generate session ID
            session_id = f"test-faq-{int(time.time())}"
            trace_id = uuid.uuid4().hex
            
            # Prepare payload for FAQ path
            payload = {
                "question_id": "faq_001",  # Use a common FAQ ID
                "question": None
            }
            
            # Headers with auth and custom headers
            headers = {
                'Content-Type': 'application/json',
                'Authorization': self.auth_headers["Authorization"],
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': 'test-user-id',
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
                'X-Amzn-Trace-Id': trace_id,
                'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id
            }
            
            if self.verbose:
                self._print_info(f"Sending FAQ request: question_id=faq_001")
            
            # Send request
            response = requests.post(
                self.supervisor_url,
                json=payload,
                headers=headers,
                stream=True,
                timeout=300
            )
            
            if response.status_code != 200:
                self._record_result(
                    "FAQ Path Routing",
                    TestStatus.FAIL,
                    f"Request failed with status {response.status_code}: {response.text[:200]}",
                    time.time() - start_time,
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                return False
            
            # Parse streaming response
            response_data = None
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            response_data = json.loads(line_str[6:])
                            break
                        except json.JSONDecodeError:
                            continue
            
            if not response_data:
                self._record_result(
                    "FAQ Path Routing",
                    TestStatus.FAIL,
                    "No valid response data received",
                    time.time() - start_time
                )
                return False
            
            # Verify response structure
            checks = {
                "has_query": "query" in response_data,
                "has_data": "data" in response_data,
                "has_type": "type" in response_data,
                "is_faq_response": response_data.get("type") == "final_response",
                "query_not_empty": bool(response_data.get("query")),
            }
            
            all_checks_passed = all(checks.values())
            
            if all_checks_passed:
                self._record_result(
                    "FAQ Path Routing",
                    TestStatus.PASS,
                    f"FAQ path routed correctly. Query length: {len(response_data.get('query', ''))}, Rows: {len(response_data.get('data', []))}",
                    time.time() - start_time,
                    {
                        "response_structure": checks,
                        "query_preview": response_data.get("query", "")[:100] if response_data.get("query") else None,
                        "row_count": len(response_data.get("data", []))
                    }
                )
                return True
            else:
                self._record_result(
                    "FAQ Path Routing",
                    TestStatus.FAIL,
                    f"Response structure invalid. Checks: {checks}",
                    time.time() - start_time,
                    {"response": response_data, "checks": checks}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "FAQ Path Routing",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            if self.verbose:
                import traceback
                traceback.print_exc()
            return False
    
    def test_non_faq_path_routing(self) -> bool:
        """Test 4: Verify Non-FAQ path routing works"""
        self._print_test_header("Non-FAQ Path Routing")
        start_time = time.time()
        
        try:
            if not self.supervisor_url or not self.auth_token:
                self._record_result(
                    "Non-FAQ Path Routing",
                    TestStatus.SKIP,
                    "Endpoint or auth token not available",
                    time.time() - start_time
                )
                return False
            
            # Generate session ID
            session_id = f"test-nonfaq-{int(time.time())}"
            trace_id = uuid.uuid4().hex
            
            # Prepare payload for Non-FAQ path
            question = "Show me top 5 vendors by revenue"
            payload = {
                "question": question,
                "question_id": None
            }
            
            # Headers with auth and custom headers
            headers = {
                'Content-Type': 'application/json',
                'Authorization': self.auth_headers["Authorization"],
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': 'test-user-id',
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
                'X-Amzn-Trace-Id': trace_id,
                'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id
            }
            
            if self.verbose:
                self._print_info(f"Sending Non-FAQ request: question='{question}'")
            
            # Send request
            response = requests.post(
                self.supervisor_url,
                json=payload,
                headers=headers,
                stream=True,
                timeout=300
            )
            
            if response.status_code != 200:
                self._record_result(
                    "Non-FAQ Path Routing",
                    TestStatus.FAIL,
                    f"Request failed with status {response.status_code}: {response.text[:200]}",
                    time.time() - start_time,
                    {"status_code": response.status_code, "response": response.text[:500]}
                )
                return False
            
            # Parse streaming response
            response_data = None
            pipeline_progress = []
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            if data.get("type") == "final_response":
                                response_data = data
                            elif data.get("type") == "pipeline_progress":
                                pipeline_progress.append(data)
                        except json.JSONDecodeError:
                            continue
            
            if not response_data:
                self._record_result(
                    "Non-FAQ Path Routing",
                    TestStatus.FAIL,
                    "No final response data received",
                    time.time() - start_time,
                    {"pipeline_progress": pipeline_progress}
                )
                return False
            
            # Verify response structure
            checks = {
                "has_type": "type" in response_data and response_data["type"] == "final_response",
                "has_query_or_grounding": "query" in response_data or "grounding_payload" in response_data,
                "has_data_or_error": "data" in response_data or "error" in response_data,
            }
            
            # Check if it's a successful query execution or grounding payload only
            has_query = bool(response_data.get("query"))
            has_grounding = bool(response_data.get("grounding_payload"))
            has_data = bool(response_data.get("data"))
            has_error = bool(response_data.get("error"))
            
            # Success if we got query+data OR grounding payload (degraded mode)
            routing_success = (has_query and has_data) or (has_grounding and not has_error)
            
            if routing_success and all(checks.values()):
                message = "Non-FAQ path routed correctly"
                if has_query and has_data:
                    message += f". Query executed. Rows: {len(response_data.get('data', []))}"
                elif has_grounding:
                    message += ". Grounding payload generated (QueryExec may not be available)"
                
                self._record_result(
                    "Non-FAQ Path Routing",
                    TestStatus.PASS,
                    message,
                    time.time() - start_time,
                    {
                        "has_query": has_query,
                        "has_grounding": has_grounding,
                        "has_data": has_data,
                        "has_error": has_error,
                        "pipeline_stages": [p.get("stage") for p in pipeline_progress],
                        "row_count": len(response_data.get("data", [])) if has_data else 0
                    }
                )
                return True
            else:
                self._record_result(
                    "Non-FAQ Path Routing",
                    TestStatus.FAIL,
                    f"Response indicates routing issue. Query: {has_query}, Grounding: {has_grounding}, Data: {has_data}, Error: {has_error}",
                    time.time() - start_time,
                    {"response": response_data, "checks": checks, "pipeline_progress": pipeline_progress}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "Non-FAQ Path Routing",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            if self.verbose:
                import traceback
                traceback.print_exc()
            return False
    
    def test_invalid_request_handling(self) -> bool:
        """Test 5: Verify invalid requests are handled correctly"""
        self._print_test_header("Invalid Request Handling")
        start_time = time.time()
        
        try:
            if not self.supervisor_url or not self.auth_token:
                self._record_result(
                    "Invalid Request Handling",
                    TestStatus.SKIP,
                    "Endpoint or auth token not available",
                    time.time() - start_time
                )
                return False
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': self.auth_headers["Authorization"],
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': 'test-user-id',
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
            }
            
            # Test: No question_id and no question
            payload = {}
            response = requests.post(
                self.supervisor_url,
                json=payload,
                headers=headers,
                stream=True,
                timeout=60
            )
            
            # Should get an error response
            response_data = None
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            response_data = json.loads(line_str[6:])
                            if response_data.get("type") == "final_response":
                                break
                        except json.JSONDecodeError:
                            continue
            
            if response_data and response_data.get("error"):
                self._record_result(
                    "Invalid Request Handling",
                    TestStatus.PASS,
                    "Invalid request correctly rejected with error message",
                    time.time() - start_time,
                    {"error": response_data.get("error")}
                )
                return True
            else:
                self._record_result(
                    "Invalid Request Handling",
                    TestStatus.FAIL,
                    "Invalid request not properly handled",
                    time.time() - start_time,
                    {"response": response_data}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "Invalid Request Handling",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            return False
    
    def test_streaming_response(self) -> bool:
        """Test 6: Verify streaming responses work"""
        self._print_test_header("Streaming Response")
        start_time = time.time()
        
        try:
            if not self.supervisor_url or not self.auth_token:
                self._record_result(
                    "Streaming Response",
                    TestStatus.SKIP,
                    "Endpoint or auth token not available",
                    time.time() - start_time
                )
                return False
            
            session_id = f"test-stream-{int(time.time())}"
            trace_id = uuid.uuid4().hex
            
            payload = {
                "question_id": "faq_001"
            }
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': self.auth_headers["Authorization"],
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': 'test-user-id',
                'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
                'X-Amzn-Trace-Id': trace_id,
                'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id
            }
            
            response = requests.post(
                self.supervisor_url,
                json=payload,
                headers=headers,
                stream=True,
                timeout=300
            )
            
            if response.status_code != 200:
                self._record_result(
                    "Streaming Response",
                    TestStatus.FAIL,
                    f"Request failed: {response.status_code}",
                    time.time() - start_time
                )
                return False
            
            # Collect streaming events
            events = []
            final_response = None
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            events.append(data)
                            if data.get("type") == "final_response":
                                final_response = data
                        except json.JSONDecodeError:
                            continue
            
            if len(events) > 1:
                # Check for pipeline progress events
                progress_events = [e for e in events if e.get("type") == "pipeline_progress"]
                
                self._record_result(
                    "Streaming Response",
                    TestStatus.PASS,
                    f"Received {len(events)} streaming events ({len(progress_events)} progress events)",
                    time.time() - start_time,
                    {
                        "total_events": len(events),
                        "progress_events": len(progress_events),
                        "event_types": [e.get("type") for e in events]
                    }
                )
                return True
            else:
                self._record_result(
                    "Streaming Response",
                    TestStatus.FAIL,
                    "Streaming not working - only received final response",
                    time.time() - start_time,
                    {"events": events}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "Streaming Response",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            return False
    
    def test_role_based_routing(self) -> bool:
        """Test 7: Verify role-based routing works"""
        self._print_test_header("Role-Based Routing")
        start_time = time.time()
        
        try:
            if not self.supervisor_url or not self.auth_token:
                self._record_result(
                    "Role-Based Routing",
                    TestStatus.SKIP,
                    "Endpoint or auth token not available",
                    time.time() - start_time
                )
                return False
            
            # Test with different roles
            roles = ["Personal Loans", "Credit"]
            session_id = f"test-role-{int(time.time())}"
            trace_id = uuid.uuid4().hex
            
            results = {}
            for role in roles:
                headers = {
                    'Content-Type': 'application/json',
                    'Authorization': self.auth_headers["Authorization"],
                    'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': 'test-user-id',
                    'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': role,
                    'X-Amzn-Trace-Id': trace_id,
                    'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': f"{session_id}-{role}"
                }
                
                payload = {
                    "question": "Show me revenue data"
                }
                
                response = requests.post(
                    self.supervisor_url,
                    json=payload,
                    headers=headers,
                    stream=True,
                    timeout=300
                )
                
                # Parse response
                response_data = None
                for line in response.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith('data: '):
                            try:
                                data = json.loads(line_str[6:])
                                if data.get("type") == "final_response":
                                    response_data = data
                                    break
                            except json.JSONDecodeError:
                                continue
                
                results[role] = {
                    "status_code": response.status_code,
                    "has_response": response_data is not None,
                    "has_error": response_data.get("error") if response_data else None
                }
            
            # Check if role routing works (different roles may get different metadata instructions)
            if all(r["status_code"] == 200 for r in results.values()):
                self._record_result(
                    "Role-Based Routing",
                    TestStatus.PASS,
                    f"All roles ({len(roles)}) processed successfully",
                    time.time() - start_time,
                    {"results": results}
                )
                return True
            else:
                self._record_result(
                    "Role-Based Routing",
                    TestStatus.FAIL,
                    f"Some roles failed: {results}",
                    time.time() - start_time,
                    {"results": results}
                )
                return False
                
        except Exception as e:
            self._record_result(
                "Role-Based Routing",
                TestStatus.ERROR,
                f"Exception: {str(e)}",
                time.time() - start_time
            )
            return False
    
    def print_summary(self):
        """Print test summary"""
        print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*80}")
        print("TEST SUMMARY")
        print(f"{'='*80}{Colors.ENDC}\n")
        
        total = len(self.test_results)
        passed = len([r for r in self.test_results if r.status == TestStatus.PASS])
        failed = len([r for r in self.test_results if r.status == TestStatus.FAIL])
        errors = len([r for r in self.test_results if r.status == TestStatus.ERROR])
        skipped = len([r for r in self.test_results if r.status == TestStatus.SKIP])
        
        total_duration = sum(r.duration for r in self.test_results)
        
        print(f"Total Tests: {total}")
        print(f"{Colors.OKGREEN}Passed: {passed}{Colors.ENDC}")
        print(f"{Colors.FAIL}Failed: {failed}{Colors.ENDC}")
        print(f"{Colors.FAIL}Errors: {errors}{Colors.ENDC}")
        print(f"{Colors.WARNING}Skipped: {skipped}{Colors.ENDC}")
        print(f"\nTotal Duration: {total_duration:.2f}s")
        print(f"Average Duration: {total_duration/total:.2f}s" if total > 0 else "N/A")
        
        if failed > 0 or errors > 0:
            print(f"\n{Colors.FAIL}{Colors.BOLD}FAILED/ERROR TESTS:{Colors.ENDC}")
            for result in self.test_results:
                if result.status in [TestStatus.FAIL, TestStatus.ERROR]:
                    print(f"  - {result.name}: {result.message}")
        
        print(f"\n{Colors.BOLD}{'='*80}{Colors.ENDC}\n")


def main():
    """Main test runner"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Supervisor Agent routing and orchestration")
    parser.add_argument("--test", choices=["faq", "non-faq", "auth", "streaming", "all"], 
                       default="all", help="Which test to run")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    args = parser.parse_args()
    
    # Create test suite
    suite = SupervisorAgentTestSuite(verbose=args.verbose)
    
    # Setup
    if not suite.setup():
        print(f"\n{Colors.FAIL}Setup failed. Cannot run tests.{Colors.ENDC}")
        sys.exit(1)
    
    # Run tests based on argument
    if args.test == "all":
        suite.test_supervisor_endpoint_accessible()
        suite.test_auth_required()
        suite.test_faq_path_routing()
        suite.test_non_faq_path_routing()
        suite.test_invalid_request_handling()
        suite.test_streaming_response()
        suite.test_role_based_routing()
    elif args.test == "faq":
        suite.test_faq_path_routing()
    elif args.test == "non-faq":
        suite.test_non_faq_path_routing()
    elif args.test == "auth":
        suite.test_auth_required()
    elif args.test == "streaming":
        suite.test_streaming_response()
    
    # Print summary
    suite.print_summary()
    
    # Exit with appropriate code
    failed_or_errors = any(r.status in [TestStatus.FAIL, TestStatus.ERROR] 
                          for r in suite.test_results)
    sys.exit(1 if failed_or_errors else 0)


if __name__ == "__main__":
    main()

