#!/usr/bin/env python3
"""
Quinstreet Supervisor V2 - Deployment Script (Python)

Deploys V2 stacks for model optimization testing:
1. QuinstreetAgentCoreInfraV2 - CodeBuild + ECR
2. QuinstreetAgentCoreRuntimeV2 - AgentCore + Lambda + DynamoDB
3. QuinstreetAPIV2 - API Gateway + Lambda

This script uses Python CDK (not Node/TypeScript).
"""

import subprocess
import sys
import os
import time
from pathlib import Path
from typing import Optional, Tuple

def run_command(cmd: list, check: bool = True, capture_output: bool = False) -> Tuple[int, str, str]:
    """Run a shell command and return the result."""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        capture_output=capture_output,
        text=True,
        check=check
    )
    if capture_output:
        return result.returncode, result.stdout, result.stderr
    return result.returncode, "", ""

def check_aws_cli() -> Tuple[bool, Optional[str], Optional[str]]:
    """Check if AWS CLI is configured and get account/region."""
    try:
        account = subprocess.check_output(
            ['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text'],
            stderr=subprocess.PIPE
        ).decode('utf-8').strip()
        
        try:
            region = subprocess.check_output(
                ['aws', 'configure', 'get', 'region'],
                stderr=subprocess.PIPE
            ).decode('utf-8').strip()
        except:
            region = 'us-west-2'
        
        print(f"[OK] AWS CLI configured")
        print(f"Account: {account}")
        print(f"Region: {region}")
        print()
        return True, account, region
    except subprocess.CalledProcessError:
        print("[ERROR] AWS CLI is not configured. Please run 'aws configure' first.")
        return False, None, None
    except FileNotFoundError:
        print("[ERROR] AWS CLI is not installed. Please install it first.")
        return False, None, None

def check_cdk() -> bool:
    """Check if CDK CLI is installed."""
    try:
        # Try to find cdk command
        result = subprocess.run(['cdk', '--version'], capture_output=True, check=True, shell=True)
        version = result.stdout.decode('utf-8').strip() if result.stdout else 'unknown'
        print(f"[OK] AWS CDK CLI installed (version: {version})")
        print()
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        # On Windows, try using 'where' command to find cdk
        if sys.platform == 'win32':
            try:
                where_result = subprocess.run(['where', 'cdk'], capture_output=True, check=True, shell=True)
                if where_result.stdout:
                    print("[OK] AWS CDK CLI found")
                    print()
                    return True
            except:
                pass
        
        print("[WARN] AWS CDK CLI not found in PATH.")
        print("Attempting to install AWS CDK CLI via npm...")
        try:
            # Check if npm is available
            subprocess.run(['npm', '--version'], capture_output=True, check=True, shell=True)
            subprocess.run(['npm', 'install', '-g', 'aws-cdk'], check=True, shell=True)
            print("[OK] AWS CDK CLI installed")
            print()
            return True
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            print(f"[ERROR] Failed to install CDK CLI: {e}")
            print()
            print("CDK CLI is required but not found. Please install it manually:")
            print("  1. Install Node.js from https://nodejs.org/")
            print("  2. Run: npm install -g aws-cdk")
            print("  3. Verify: cdk --version")
            print()
            print("Or if CDK is already installed, ensure it's in your PATH.")
            return False

def install_dependencies(project_root: Path) -> bool:
    """Install Python dependencies."""
    print("Installing Python dependencies...")
    requirements_file = project_root / 'requirements.txt'
    
    if not requirements_file.exists():
        print("[WARN] requirements.txt not found, skipping Python dependencies")
        print()
        return True
    
    try:
        subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '-r', str(requirements_file)],
            check=True
        )
        print()
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed to install dependencies: {e}")
        return False

def bootstrap_cdk(cdk_dir: Path) -> bool:
    """Bootstrap CDK if needed."""
    print("Bootstrapping CDK...")
    try:
        subprocess.run(['cdk', 'bootstrap'], cwd=cdk_dir, check=True, shell=True)
        print()
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] CDK bootstrap failed: {e}")
        return False

def deploy_stack(cdk_dir: Path, stack_name: str, app_file: str = "app_v2.py") -> bool:
    """Deploy a CDK stack."""
    print(f"Deploying {stack_name}...")
    try:
        # Use --app flag to specify the Python app file
        app_path = cdk_dir / app_file
        subprocess.run(
            ['cdk', 'deploy', stack_name, '--app', f'python {app_path}', '--require-approval', 'never'],
            cwd=cdk_dir,
            check=True,
            shell=True
        )
        print()
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed to deploy {stack_name}: {e}")
        return False

def monitor_codebuild(project_name: str, region: str, max_wait_minutes: int = 20) -> bool:
    """Monitor CodeBuild project status."""
    print("Waiting for Docker build to complete...")
    print("   (CodeBuild is running in background, this takes 10-15 minutes)")
    print()
    
    wait_start = time.time()
    build_complete = False
    
    while not build_complete and (time.time() - wait_start) < (max_wait_minutes * 60):
        time.sleep(30)
        
        try:
            # Get latest build ID
            list_output = subprocess.check_output(
                ['aws', 'codebuild', 'list-builds-for-project',
                 '--project-name', project_name,
                 '--region', region,
                 '--max-items', '1',
                 '--query', 'ids[0]',
                 '--output', 'text'],
                stderr=subprocess.PIPE
            ).decode('utf-8').strip()
            
            if list_output and list_output != 'None':
                build_id = list_output
                
                # Get build status
                build_output = subprocess.check_output(
                    ['aws', 'codebuild', 'batch-get-builds',
                     '--ids', build_id,
                     '--region', region,
                     '--query', 'builds[0].[buildStatus,currentPhase]',
                     '--output', 'text'],
                    stderr=subprocess.PIPE
                ).decode('utf-8').strip()
                
                if build_output:
                    parts = build_output.split('\t')
                    build_status = parts[0] if len(parts) > 0 else 'UNKNOWN'
                    current_phase = parts[1] if len(parts) > 1 else 'UNKNOWN'
                    
                    print(f"   Build status: {build_status}, Phase: {current_phase}")
                    
                    if build_status == 'SUCCEEDED':
                        print()
                        print("   [OK] Docker build completed successfully!")
                        build_complete = True
                    elif build_status in ['FAILED', 'STOPPED', 'FAULT', 'TIMED_OUT']:
                        print()
                        print(f"   [ERROR] Build failed with status: {build_status}")
                        print(f"   Check logs: aws logs tail /aws/codebuild/{project_name} --follow")
                        return False
        except Exception as e:
            # Continue monitoring even if there's an error getting status
            pass
    
    if not build_complete:
        print()
        print(f"   [WARN] Build is still in progress after {max_wait_minutes} minutes")
        print("   You can monitor it manually:")
        print(f"   aws logs tail /aws/codebuild/{project_name} --follow")
        print()
    
    return True

def get_stack_outputs(stack_name: str) -> None:
    """Print stack outputs."""
    try:
        subprocess.run(
            ['aws', 'cloudformation', 'describe-stacks',
             '--stack-name', stack_name,
             '--query', 'Stacks[0].Outputs',
             '--output', 'table'],
            check=True
        )
        print()
    except Exception as e:
        print(f"[WARN] Could not get outputs for {stack_name}: {e}")

def main():
    """Main deployment function."""
    print("=" * 50)
    print("Quinstreet Supervisor V2 - Deployment Script")
    print("=" * 50)
    print()
    
    # Check AWS CLI
    aws_ok, account, region = check_aws_cli()
    if not aws_ok:
        sys.exit(1)
    
    # Check CDK
    if not check_cdk():
        sys.exit(1)
    
    # Get script directory and project root
    script_dir = Path(__file__).parent.resolve()
    project_root = script_dir.parent.resolve()
    cdk_dir = project_root / 'cdk'
    
    # Install Python dependencies
    if not install_dependencies(project_root):
        sys.exit(1)
    
    # Bootstrap CDK
    if not bootstrap_cdk(cdk_dir):
        sys.exit(1)
    
    # Deploy stacks
    print("Deploying V2 stacks...")
    print()
    
    print("1. Deploying Infrastructure Stack V2 (CodeBuild + ECR)...")
    if not deploy_stack(cdk_dir, "QuinstreetAgentCoreInfraV2"):
        sys.exit(1)
    
    print("2. Deploying Runtime Stack V2 (AgentCore + Lambda + DynamoDB)...")
    print("   This will:")
    print("   - Bundle and upload agent source code to S3")
    print("   - Trigger CodeBuild to build Docker image (ARM64) - async")
    print("   - Create/update AgentCore Runtime")
    print("   - Deploy Lambda functions and DynamoDB table")
    print()
    print("   Note: CodeBuild runs async (10-15 min), deployment completes in ~5 min")
    print()
    if not deploy_stack(cdk_dir, "QuinstreetAgentCoreRuntimeV2"):
        sys.exit(1)
    
    print("3. Deploying API Stack V2 (API Gateway + List Questions Lambda)...")
    print("   This will:")
    print("   - Create API Gateway REST API")
    print("   - Deploy List Questions Lambda")
    print("   - Create GET /questions endpoint")
    print()
    if not deploy_stack(cdk_dir, "QuinstreetAPIV2"):
        sys.exit(1)
    
    # Monitor CodeBuild
    codebuild_project = "quinstreet-supervisor-agent-build-v2"
    monitor_codebuild(codebuild_project, region or 'us-west-2')
    
    print()
    print("=" * 50)
    print("[OK] Deployment Complete!")
    print("=" * 50)
    print()
    
    # Get outputs
    print("Stack Outputs:")
    get_stack_outputs("QuinstreetAgentCoreInfraV2")
    get_stack_outputs("QuinstreetAgentCoreRuntimeV2")
    get_stack_outputs("QuinstreetAPIV2")
    print()
    
    print("Next Steps:")
    print("1. Populate DynamoDB table with FAQ data:")
    print("   python scripts/seed_dynamodb.py")
    print()
    print("2. Test the Supervisor Agent:")
    print("   python scripts/test_faq_flow.py faq_001      # Test FAQ path")
    print("   python scripts/test_non_faq_flow.py \"question\"  # Test Non-FAQ path")
    print()
    print("3. Test the API Gateway:")
    print("   GET <APIEndpoint>/questions          # List all FAQ questions")
    print("   (Check stack outputs above for API endpoint URL)")
    print()
    print("4. View logs:")
    print("   aws logs tail /aws/bedrock-agentcore/runtimes/quinstreet_supervisor_v2 --follow")
    print("   aws logs tail /aws/lambda/quinstreet-list-questions-v2 --follow")
    print()
    print("5. To redeploy after code changes:")
    print("   python scripts/deploy_v2.py  # Will detect changes and rebuild")
    print()

if __name__ == "__main__":
    main()

