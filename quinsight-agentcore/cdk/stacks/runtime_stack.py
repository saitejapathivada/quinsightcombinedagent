"""
Runtime Stack - Supervisor Agent + FAQ Lambda + DynamoDB

Creates:
1. DynamoDB table for FAQ queries
2. FAQ Lambda function (tool for Supervisor agent)
3. Bedrock AgentCore Runtime for Supervisor Agent (direct HTTPS endpoint)
4. IAM roles and permissions

This is the main application stack.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import json
import base64
import os
import sys
from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    Fn,
    CustomResource,
    aws_dynamodb as dynamodb,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ecr as ecr,
    aws_logs as logs,
    aws_bedrockagentcore as bedrockagentcore,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    aws_ec2 as ec2,
    custom_resources as cr,
    BundlingOptions,
)
from constructs import Construct

# Add parent directory to path to import model config
sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    from shared.model_config import (
        get_supervisor_model,
        get_sql_generation_model,
        get_sql_authorization_model,
        get_metadata_model,
        get_visualization_model,
        get_model_arns
    )
    MODELS_IMPORTED = True
except ImportError:
    MODELS_IMPORTED = False
    print("Warning: Could not import model config, using fallback configuration")


class AgentCoreRuntimeStack(Stack):
    """Runtime stack for Supervisor Agent and Lambda tools."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        ecr_repository: ecr.IRepository,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # Load Configuration from env/{environment}.json
        # ========================================
        # Get environment from CDK context or default to 'dev'
        environment = self.node.try_get_context("env") or "dev"
        # Get prompt version from CDK context or default to 'v4'
        prompt_version = self.node.try_get_context("prompt_version") or "v4"
        config_path = Path(__file__).parent.parent.parent / \
            "env" / f"{environment}.json"

        if not config_path.exists():
            # Fallback to dev.json if environment-specific config doesn't exist
            print(
                f"Warning: Config file {config_path} not found, falling back to dev.json")
            config_path = Path(
                __file__).parent.parent.parent / "env" / "dev.json"

        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        redshift_config = config.get("redshift", {})
        vpc_config = config.get("vpc", {})
        azure_ad_config = config.get("azure_ad", {})
        langfuse_config = config.get("langfuse", {})

        # Azure AD configuration for JWT authentication
        # OAuth is enabled when "enabled": true in env/dev.json (currently enabled)
        azure_ad_enabled = azure_ad_config.get("enabled", False)
        azure_tenant_id = azure_ad_config.get("tenant_id", "")
        azure_client_id = azure_ad_config.get("client_id", "")

        # Langfuse observability configuration
        # Read from env/dev.json or fall back to environment variables
        langfuse_public_key = langfuse_config.get(
            "public_key", os.environ.get("LANGFUSE_PUBLIC_KEY", ""))
        langfuse_secret_key = langfuse_config.get(
            "secret_key", os.environ.get("LANGFUSE_SECRET_KEY", ""))
        langfuse_base_url = langfuse_config.get("base_url", os.environ.get(
            "LANGFUSE_BASE_URL", "https://cloud.langfuse.com"))

        # Build Azure AD discovery URL if enabled
        azure_discovery_url = None
        azure_api_audience = None
        if azure_ad_enabled and azure_tenant_id and azure_client_id:
            # Using v1.0 endpoint because access tokens with custom API scopes use v1.0 issuer format
            # Access tokens have issuer: https://sts.windows.net/{tenant-id}/ (v1.0 format)
            azure_discovery_url = f"https://login.microsoftonline.com/{azure_tenant_id}/.well-known/openid-configuration"
            azure_api_audience = f"api://{azure_client_id}"

        # Decode password if it's Base64 encoded
        redshift_password = redshift_config.get("password", "")
        if redshift_config.get("password_encoded", False):
            try:
                redshift_password = base64.b64decode(
                    redshift_password).decode('utf-8')
            except Exception as e:
                raise ValueError(
                    f"Failed to decode Base64 encoded password: {str(e)}")

        # ========================================
        # Agent Source Code Asset & Build Trigger
        # ========================================

        # Import source bucket from Infra stack
        source_bucket_name = Fn.import_value("SupervisorAgentSourceBucket")
        source_bucket = s3.Bucket.from_bucket_name(
            self, "SourceBucket", source_bucket_name
        )

        # Deploy agent code to source bucket
        # CDK will automatically upload to S3 when code changes
        # quinsight-agentcore/
        agent_source_path = str(Path(__file__).parent.parent.parent)

        agent_deployment = s3deploy.BucketDeployment(
            self,
            "DeployAgentSource",
            sources=[
                s3deploy.Source.asset(
                    agent_source_path,
                    exclude=[
                        # Exclude CDK and build artifacts (use absolute patterns)
                        "cdk",
                        "cdk/**",
                        "cdk.out",
                        "cdk.out/**",
                        "**/cdk/**",
                        "**/cdk.out/**",
                        ".git",
                        ".git/**",
                        ".venv",
                        ".venv/**",
                        "venv",
                        "venv/**",
                        "__pycache__",
                        "__pycache__/**",
                        "**/__pycache__/**",
                        "*.pyc",
                        "**/*.pyc",
                        ".pytest_cache",
                        ".pytest_cache/**",
                        "node_modules",
                        "node_modules/**",
                        "**/node_modules/**",
                        "*.egg-info",
                        "*.egg-info/**",
                        "**/*.egg-info/**",

                        # Exclude test files
                        "test_*.py",
                        "**/test_*.py",

                        # Exclude large cache files
                        "**/.cache/**",
                        ".cache/**",

                        # Everything else is included:
                        # - agents/** (all agents)
                        # - prompts/** (all prompts)
                        # - lambda/** (Lambda code)
                        # - requirements.txt
                        # - scripts/**
                    ]
                )
            ],
            destination_bucket=source_bucket,
            destination_key_prefix="",  # Root of bucket
            prune=False,  # Keep previous versions
            memory_limit=512,  # Increase memory to handle larger uploads
        )

        # Compute a hash from the source directory mtime to detect changes
        import hashlib

        def compute_source_hash(directory: str) -> str:
            """Compute hash of directory based on file modification times"""
            hash_md5 = hashlib.md5()
            for root, _, files in os.walk(directory):
                # Skip excluded directories
                if any(x in root for x in ['cdk', '.git', 'venv', '__pycache__', 'node_modules', 'cdk.out']):
                    continue
                for file in sorted(files):
                    if file.endswith(('.py', '.md', '.txt', '.yaml', '.yml', '.json')):
                        filepath = os.path.join(root, file)
                        try:
                            mtime = str(os.path.getmtime(filepath))
                            hash_md5.update(f"{file}:{mtime}".encode())
                        except:
                            pass
            return hash_md5.hexdigest()[:16]

        source_hash = compute_source_hash(agent_source_path)

        # Import CodeBuild project name from Infra stack
        codebuild_project_name = Fn.import_value("SupervisorAgentBuildProject")

        # Custom Resource Provider for CodeBuild trigger with waiter
        # This Lambda function will trigger the build AND wait for completion
        trigger_build_lambda = lambda_.Function(
            self,
            "TriggerBuildLambda",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=lambda_.Code.from_inline("""
import boto3
import time
import cfnresponse

codebuild = boto3.client('codebuild')

def handler(event, context):
    try:
        request_type = event['RequestType']
        project_name = event['ResourceProperties']['ProjectName']
        source_hash = event['ResourceProperties']['SourceHash']
        
        # Physical resource ID includes source hash to trigger updates
        physical_id = f"build-{source_hash}"
        
        if request_type == 'Delete':
            cfnresponse.send(event, context, cfnresponse.SUCCESS, {}, physical_id)
            return
        
        # Start the build with source_hash as environment variable
        # CodeBuild will use this to tag the Docker image
        print(f"Starting CodeBuild project: {project_name}")
        print(f"Source hash: {source_hash}")
        response = codebuild.start_build(
            projectName=project_name,
            environmentVariablesOverride=[
                {
                    'name': 'SOURCE_HASH',
                    'value': source_hash,
                    'type': 'PLAINTEXT'
                }
            ]
        )
        build_id = response['build']['id']
        print(f"Build started: {build_id}")
        
        # Wait for build to complete (with timeout)
        max_wait_time = 900  # 15 minutes (Lambda max timeout)
        poll_interval = 30   # Check every 30 seconds
        elapsed = 0
        
        while elapsed < max_wait_time:
            time.sleep(poll_interval)
            elapsed += poll_interval
            
            # Get build status
            build_response = codebuild.batch_get_builds(ids=[build_id])
            build = build_response['builds'][0]
            status = build['buildStatus']
            phase = build.get('currentPhase', 'UNKNOWN')
            
            print(f"Build status: {status}, phase: {phase}, elapsed: {elapsed}s")
            
            if status == 'SUCCEEDED':
                print(f"Build completed successfully: {build_id}")
                cfnresponse.send(event, context, cfnresponse.SUCCESS, 
                               {'BuildId': build_id, 'Status': status, 'SourceHash': source_hash}, physical_id)
                return
            elif status in ['FAILED', 'FAULT', 'TIMED_OUT', 'STOPPED']:
                error_msg = f"Build failed with status: {status}"
                print(error_msg)
                cfnresponse.send(event, context, cfnresponse.FAILED, 
                               {'Error': error_msg}, physical_id)
                return
        
        # Timeout reached
        error_msg = f"Build did not complete within {max_wait_time}s"
        print(error_msg)
        cfnresponse.send(event, context, cfnresponse.FAILED, 
                       {'Error': error_msg}, physical_id)
        
    except Exception as e:
        print(f"Error: {str(e)}")
        cfnresponse.send(event, context, cfnresponse.FAILED, 
                       {'Error': str(e)}, physical_id)
"""),
            timeout=Duration.minutes(15),  # Maximum Lambda timeout
            memory_size=256,
        )

        # Grant permissions to trigger and monitor CodeBuild
        trigger_build_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["codebuild:StartBuild", "codebuild:BatchGetBuilds"],
                resources=[
                    f"arn:aws:codebuild:{self.region}:{self.account}:project/{codebuild_project_name}"
                ],
            )
        )

        # Custom Resource to invoke the Lambda
        trigger_build = CustomResource(
            self,
            "TriggerCodeBuild",
            service_token=trigger_build_lambda.function_arn,
            resource_type="Custom::CodeBuildTrigger",
            properties={
                "ProjectName": codebuild_project_name,
                "SourceHash": source_hash,  # Changes trigger rebuild
            },
        )

        # Add explicit dependency on asset deployment
        trigger_build.node.add_dependency(agent_deployment)

        # ========================================
        # DynamoDB Table for FAQ Cache
        # ========================================
        self.faq_table = dynamodb.Table(
            self,
            "FAQTable",
            table_name="quinstreet_FAQ",
            partition_key=dynamodb.Attribute(
                name="question_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # DynamoDB Table for Metadata Instructions
        # ========================================
        self.metadata_instructions_table = dynamodb.Table(
            self,
            "MetadataInstructionsTable",
            table_name="quinstreet_metadata_instructions",
            partition_key=dynamodb.Attribute(
                name="instructions_type",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # VPC Configuration for Redshift Access
        # ========================================
        vpc_id = vpc_config.get("vpc_id")
        subnet_ids = vpc_config.get("subnet_ids", [])

        vpc = None
        subnets = []
        lambda_security_group = None

        if vpc_id and subnet_ids:
            # Look up existing VPC (requires account/region to be set)
            # This will work during deployment but may fail during synth in some cases
            vpc = ec2.Vpc.from_lookup(
                self,
                "RedshiftVPC",
                vpc_id=vpc_id,
            )

            # Import subnets by ID
            subnets = [
                ec2.Subnet.from_subnet_id(self, f"Subnet{i}", subnet_id)
                for i, subnet_id in enumerate(subnet_ids)
            ]

            # Create security group for Lambda to access Redshift
            lambda_security_group = ec2.SecurityGroup(
                self,
                "FAQLambdaSecurityGroup",
                vpc=vpc,
                description="Security group for FAQ Lambda to access Redshift",
                allow_all_outbound=True,  # Allow outbound connections to Redshift
            )

            # Output security group ID for manual configuration of Redshift security group
            CfnOutput(
                self,
                "LambdaSecurityGroupId",
                value=lambda_security_group.security_group_id,
                description="Security Group ID for FAQ Lambda - add inbound rule in Redshift security group to allow traffic from this SG on port 5439",
                export_name="FAQLambdaSecurityGroupId",
            )

        # ========================================
        # FAQ Lambda Function (Tool for Supervisor)
        # ========================================
        # Note: Lambda needs redshift_connector, but boto3 is already in Lambda runtime
        # Package both lambda/ and shared/ directories since handler imports from shared
        # Use bundling to create proper structure: lambda/faq_redshift_handler.py and shared/redshift.py
        project_root = Path(__file__).parent.parent.parent
        lambda_dir = project_root / "lambda"
        shared_dir = project_root / "shared"

        # Extract cluster identifier from hostname if not explicitly provided
        # Redshift hostname formats:
        # - Provisioned: <cluster-identifier>.<account-number>.<region>.redshift.amazonaws.com
        # - RA3/Serverless: <cluster-identifier>.<namespace-id>.<region>.redshift.amazonaws.com
        # Note: If extraction fails, REDSHIFT_CLUSTER_ID will be empty and runtime will
        # automatically fall back to redshift_connector (no failure)
        redshift_cluster_id = redshift_config.get("cluster_id", "")
        if not redshift_cluster_id and redshift_config.get("host", ""):
            host = redshift_config.get("host", "")
            # Remove port if present (e.g., hostname:5439)
            host_without_port = host.split(':')[0]
            # Extract cluster identifier from hostname (first part before first dot)
            import re
            pattern = r'^([^.]+)\.[^.]+\.redshift\.amazonaws\.com'
            match = re.match(pattern, host_without_port)
            if match:
                redshift_cluster_id = match.group(1)
            else:
                # Fallback: use first part before first dot (for non-standard hostnames)
                parts = host_without_port.split('.')
                if len(parts) > 0:
                    redshift_cluster_id = parts[0]
                # If extraction still fails, redshift_cluster_id remains empty
                # Runtime code will automatically fall back to redshift_connector

        # Create Lambda bundle locally (no Docker required)
        # NOTE: All paths are relative using Path(__file__).parent, making this portable
        # across different machines and environments. The bundle directory is created
        # relative to the CDK stack file location.
        import shutil
        bundle_dir = Path(__file__).parent / "cdk.out" / "faq-lambda-bundle"
        bundle_dir.mkdir(parents=True, exist_ok=True)
        (bundle_dir / "lambda").mkdir(exist_ok=True)
        (bundle_dir / "shared").mkdir(exist_ok=True)

        # Copy files (using relative paths from project_root)
        shutil.copy2(lambda_dir / "faq_redshift_handler.py",
                     bundle_dir / "lambda" / "faq_redshift_handler.py")
        if (shared_dir / "__init__.py").exists():
            shutil.copy2(shared_dir / "__init__.py",
                         bundle_dir / "shared" / "__init__.py")
        shutil.copy2(shared_dir / "redshift.py",
                     bundle_dir / "shared" / "redshift.py")
        (bundle_dir / "lambda" / "__init__.py").touch()

        faq_lambda = lambda_.Function(
            self,
            "FAQLambda",
            function_name="quinstreet-faq-handler",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(str(bundle_dir)),
            handler="lambda.faq_redshift_handler.lambda_handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "DYNAMODB_TABLE": self.faq_table.table_name,
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,  # Decoded password
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
                "REDSHIFT_CLUSTER_ID": redshift_cluster_id,  # For Redshift Data API
                # Enable Data API by default (faster)
                "USE_REDSHIFT_DATA_API": "true",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
            vpc=vpc if vpc_id else None,
            vpc_subnets=ec2.SubnetSelection(
                subnets=subnets) if subnets else None,
            security_groups=[
                lambda_security_group] if lambda_security_group else None,
            allow_public_subnet=False,  # Ensure Lambda is in private subnets
        )

        # ========================================
        # Lambda Layer for redshift-connector
        # ========================================
        # Create a Lambda layer with redshift-connector for ARM64
        # NOTE: Using local pip install. For ARM64 Lambda, this should work as
        # redshift-connector is mostly pure Python. If there are architecture-specific
        # issues, they will surface at Lambda runtime, not deployment time.
        import subprocess
        layer_bundle_dir = Path(__file__).parent / \
            "cdk.out" / "redshift-layer-bundle"
        layer_bundle_dir.mkdir(parents=True, exist_ok=True)
        python_dir = layer_bundle_dir / "python"
        python_dir.mkdir(exist_ok=True)

        # Install redshift-connector locally (no Docker required)
        # NOTE: This installs for the current Python/architecture, but redshift-connector
        # is mostly pure Python and should work on ARM64 Lambda runtime.
        try:
            # Install with all dependencies (removed --no-deps flag)
            result = subprocess.run(
                ["pip", "install", "redshift-connector>=2.0.0",
                    "-t", str(python_dir)],
                check=True,
                capture_output=True,
                text=True
            )

            # Clean up __pycache__ and .pyc files
            for root, dirs, files in os.walk(python_dir):
                if "__pycache__" in dirs:
                    shutil.rmtree(os.path.join(root, "__pycache__"))
                for file in files:
                    if file.endswith(".pyc"):
                        os.remove(os.path.join(root, file))
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"Failed to install redshift-connector: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError(
                "pip not found. Please ensure Python and pip are installed.")

        redshift_layer = lambda_.LayerVersion(
            self,
            "RedshiftConnectorLayer",
            layer_version_name="quinstreet-redshift-connector",
            description="Lambda layer with redshift-connector for ARM64",
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
            compatible_architectures=[lambda_.Architecture.ARM_64],
            code=lambda_.Code.from_asset(str(layer_bundle_dir)),
        )

        # Add the layer to the FAQ Lambda
        faq_lambda.add_layers(redshift_layer)

        # Output layer ARN
        CfnOutput(
            self,
            "RedshiftLayerArn",
            value=redshift_layer.layer_version_arn,
            description="ARN of the Lambda layer containing redshift-connector",
            export_name="RedshiftConnectorLayerArn",
        )

        # Grant permissions to FAQ Lambda
        self.faq_table.grant_read_data(faq_lambda)

        # Grant Redshift Data API permissions to FAQ Lambda execution role
        # This allows the Lambda to use Redshift Data API (faster, no VPC overhead)
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftDataAPIPermissions",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:BatchExecuteStatement",  # For multi-statement queries
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                    "redshift-data:CancelStatement",
                ],
                # Data API doesn't support resource-level permissions
                resources=["*"],
            )
        )

        # Grant permission to get cluster credentials for Data API
        # Required when using database user/password authentication with Data API
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftGetClusterCredentials",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift:GetClusterCredentials",
                ],
                resources=[
                    f"arn:aws:redshift:{self.region}:{self.account}:dbuser:{redshift_cluster_id}/*",
                    f"arn:aws:redshift:{self.region}:{self.account}:dbname:{redshift_cluster_id}/{redshift_config.get('database', '')}",
                ],
            )
        )

        # ========================================
        # Query Execution Lambda Function (Shared Service)
        # ========================================
        # This Lambda executes SQL queries on Redshift and is used by both:
        # 1. Non-FAQ path (QueryExec agent calls this Lambda)
        # 2. FAQ path (future - will replace direct Redshift connection in FAQ Lambda)
        # Create QueryExec Lambda bundle locally (no Docker required)
        # NOTE: All paths are relative using Path(__file__).parent, making this portable
        # across different machines and environments. The bundle directory is created
        # relative to the CDK stack file location.
        query_exec_bundle_dir = Path(
            __file__).parent / "cdk.out" / "queryexec-lambda-bundle"
        query_exec_bundle_dir.mkdir(parents=True, exist_ok=True)
        (query_exec_bundle_dir / "lambda").mkdir(exist_ok=True)
        (query_exec_bundle_dir / "shared").mkdir(exist_ok=True)

        # Copy files (using relative paths from project_root)
        shutil.copy2(lambda_dir / "query_exec_redshift_handler.py",
                     query_exec_bundle_dir / "lambda" / "query_exec_redshift_handler.py")
        if (shared_dir / "__init__.py").exists():
            shutil.copy2(shared_dir / "__init__.py",
                         query_exec_bundle_dir / "shared" / "__init__.py")
        shutil.copy2(shared_dir / "redshift.py",
                     query_exec_bundle_dir / "shared" / "redshift.py")
        (query_exec_bundle_dir / "lambda" / "__init__.py").touch()

        query_exec_lambda = lambda_.Function(
            self,
            "QueryExecLambda",
            function_name="quinstreet-query-exec-handler",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(str(query_exec_bundle_dir)),
            handler="lambda.query_exec_redshift_handler.lambda_handler",
            # 5 minutes for long-running queries
            timeout=Duration.seconds(300),
            memory_size=512,
            environment={
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,  # Decoded password
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
                "REDSHIFT_CLUSTER_ID": redshift_cluster_id,  # For Redshift Data API
                # Enable Data API by default (faster)
                "USE_REDSHIFT_DATA_API": "true",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
            vpc=vpc if vpc_id else None,
            vpc_subnets=ec2.SubnetSelection(
                subnets=subnets) if subnets else None,
            security_groups=[
                lambda_security_group] if lambda_security_group else None,
            allow_public_subnet=False,  # Ensure Lambda is in private subnets
        )

        # Add the redshift-connector layer to QueryExec Lambda (for fallback)
        query_exec_lambda.add_layers(redshift_layer)

        # Grant Redshift Data API permissions to Lambda execution role
        # This allows the Lambda to use Redshift Data API (faster, no VPC overhead)
        query_exec_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftDataAPIPermissions",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:BatchExecuteStatement",  # For multi-statement queries
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                    "redshift-data:CancelStatement",
                ],
                # Data API doesn't support resource-level permissions
                resources=["*"],
            )
        )

        # Grant permission to get cluster credentials for Data API
        # Required when using database user/password authentication with Data API
        query_exec_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftGetClusterCredentials",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift:GetClusterCredentials",
                ],
                resources=[
                    f"arn:aws:redshift:{self.region}:{self.account}:dbuser:{redshift_cluster_id}/*",
                    f"arn:aws:redshift:{self.region}:{self.account}:dbname:{redshift_cluster_id}/{redshift_config.get('database', '')}",
                ],
            )
        )

        # ========================================
        # Bedrock AgentCore Runtime for Supervisor
        # ========================================

        # IAM role for AgentCore Runtime
        agentcore_role = iam.Role(
            self,
            "SupervisorAgentCoreRole",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("bedrock.amazonaws.com"),
                iam.ServicePrincipal("bedrock-agentcore.amazonaws.com")
            ),
            description="Execution role for Supervisor AgentCore Runtime",
        )

        # Build model ARNs including inference profiles for models that need them
        model_arns = []
        if MODELS_IMPORTED:
            # Get foundation model ARNs from config
            foundation_model_arns = get_model_arns(self.region)
            model_arns.extend(foundation_model_arns)
            
            # Add inference profile ARNs for Claude models with us.anthropic. prefix
            # These models are accessed via inference profiles, not just foundation models
            for arn in foundation_model_arns:
                if "foundation-model" in arn:
                    model_id = arn.split("/")[-1]
                    # Add inference profiles for Claude models with us.anthropic. prefix
                    if model_id.startswith("us.anthropic."):
                        model_arns.append(
                            f"arn:aws:bedrock:{self.region}::inference-profile/{model_id}")
                        model_arns.append(
                            f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{model_id}")
        else:
            # Fallback: Hardcoded model ARNs if shared config not available
            model_arns = [
                f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-haiku-20240307-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/mistral.mistral-large-2407-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/mistral.mistral-large-2402-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/mistral.mixtral-8x7b-instruct-v0:1",
                f"arn:aws:bedrock:{self.region}::foundation-model/mistral.mistral-7b-instruct-v0:2",
                f"arn:aws:bedrock:{self.region}::foundation-model/meta.llama3-1-70b-instruct-v1:0",
                f"arn:aws:bedrock:{self.region}::foundation-model/meta.llama3-1-8b-instruct-v1:0",
            ]
        
        # Grant permissions for AgentCore
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                sid="InvokeBedrockModels",
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                    "bedrock:ConverseStream",
                    "bedrock:Converse",
                ],
                resources=model_arns,
            )
        )

        # Grant AWS Marketplace permissions for model access (required for some models)
        # Condition ensures permissions are only used when called via Bedrock
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                sid="ViewMarketplaceSubscriptions",
                effect=iam.Effect.ALLOW,
                actions=[
                    "aws-marketplace:ViewSubscriptions",
                    "aws-marketplace:Subscribe",
                ],
                resources=["*"],
                conditions={
                    "StringEquals": {
                        "aws:CalledViaLast": "bedrock.amazonaws.com",
                    }
                },
            )
        )

        # Grant permission to invoke FAQ Lambda
        faq_lambda.grant_invoke(agentcore_role)

        # Grant permission to invoke QueryExec Lambda (for Non-FAQ path)
        query_exec_lambda.grant_invoke(agentcore_role)

        # Grant DynamoDB read permissions for metadata instructions table
        self.metadata_instructions_table.grant_read_data(agentcore_role)

        # Grant ECR permissions for pulling Docker image
        ecr_repository.grant_pull(agentcore_role)

        # Grant CloudWatch Logs permissions (matching AWS sample repo pattern)
        # https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:DescribeLogStreams",
                    "logs:CreateLogGroup",
                ],
                resources=[
                    f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*"],
            )
        )

        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["logs:DescribeLogGroups"],
                resources=[
                    f"arn:aws:logs:{self.region}:{self.account}:log-group:*"],
            )
        )

        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[
                    f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"],
            )
        )

        # Grant X-Ray permissions for tracing
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "xray:PutTraceSegments",
                    "xray:PutTelemetryRecords",
                ],
                resources=["*"],
            )
        )

        # ========================================
        # Create Bedrock AgentCore Runtime
        # ========================================

        # Create AgentCore Runtime using CDK construct
        # Note: agent_runtime_name must match pattern: [a-zA-Z][a-zA-Z0-9_]{0,47} (no hyphens!)
        # IMPORTANT: Use source_hash as Docker image tag to trigger version creation
        # Runtime Versions are automatically created when the container URI changes
        # Using :latest doesn't trigger version creation, so we use the source hash tag
        image_tag = source_hash  # Use hash as tag to force version creation

        # Build runtime properties dict, conditionally adding Azure AD authorizer
        runtime_props = {
            "agent_runtime_name": "quinstreet_supervisor",
            "role_arn": agentcore_role.role_arn,
            "agent_runtime_artifact": bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    # Use source_hash tag instead of :latest to trigger version creation
                    container_uri=f"{ecr_repository.repository_uri}:{image_tag}"
                )
            ),
            "network_configuration": bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'
            ),
            "protocol_configuration": 'HTTP',
        }

        # Add Azure AD JWT authorizer configuration if enabled
        if azure_ad_enabled and azure_discovery_url and azure_client_id:
            # Use CustomJWTAuthorizerConfigurationProperty for type safety
            runtime_props["authorizer_configuration"] = bedrockagentcore.CfnRuntime.AuthorizerConfigurationProperty(
                custom_jwt_authorizer=bedrockagentcore.CfnRuntime.CustomJWTAuthorizerConfigurationProperty(
                    discovery_url=azure_discovery_url,
                    # Accept both client ID (for ID tokens) and API audience (for access tokens)
                    # Access tokens use api://clientId format as audience
                    allowed_audience=[azure_client_id, azure_api_audience]
                )
            )

        # Add environment variables
        runtime_props["environment_variables"] = (
            {
                "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
                "METADATA_INSTRUCTIONS_TABLE_NAME": self.metadata_instructions_table.table_name,
                "QUERY_EXEC_LAMBDA_ARN": query_exec_lambda.function_arn,
                "LOG_LEVEL": "INFO",
                "IMAGE_VERSION": f"v{source_hash}",
                # Model configuration loaded from model_config.py
                "PROMPT_VERSION": prompt_version,
                # Langfuse observability configuration
                "LANGFUSE_PUBLIC_KEY": langfuse_public_key,
                "LANGFUSE_SECRET_KEY": langfuse_secret_key,
                "LANGFUSE_BASE_URL": langfuse_base_url,
                "DISABLE_STRANDS_OTEL": "true",  # Prevent duplicate traces
                # Disable AWS ADOT to use only Langfuse OTEL
                "DISABLE_ADOT_OBSERVABILITY": "true",
            } | (
                # Load model IDs from config file
                {
                    "SUPERVISOR_MODEL_ID": get_supervisor_model(),
                    "SQL_GENERATION_MODEL_ID": get_sql_generation_model(),
                    "SQL_AUTHORIZATION_MODEL_ID": get_sql_authorization_model(),
                    "METADATA_MODEL_ID": get_metadata_model(),
                    "VISUALIZATION_MODEL_ID": get_visualization_model(),
                    # Legacy compatibility
                    "CLAUDE_MODEL_ID": get_visualization_model(),
                    "BEDROCK_MODEL_ID": get_sql_generation_model(),
                } if MODELS_IMPORTED else {
                    "CLAUDE_MODEL_ID": "mistral.mistral-large-2407-v1:0",
                    "BEDROCK_MODEL_ID": "anthropic.claude-3-5-sonnet-20241022-v2:0",
                }
            )
        )

        runtime_props["description"] = "Supervisor Agent Runtime for Quinstreet data analytics"

        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntime",
            **runtime_props
        )

        # Add dependency on ECR repository (image must exist)
        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        supervisor_runtime.node.add_dependency(
            trigger_build)  # Wait for Docker image build

        # Note: Using DEFAULT qualifier - no separate endpoint needed
        # DEFAULT qualifier automatically uses the latest active version

        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "FAQTableName",
            value=self.faq_table.table_name,
            description="DynamoDB table for FAQ queries",
            export_name="FAQTableName",
        )

        CfnOutput(
            self,
            "FAQLambdaArn",
            value=faq_lambda.function_arn,
            description="FAQ Lambda function ARN",
            export_name="FAQLambdaArn",
        )

        CfnOutput(
            self,
            "QueryExecLambdaArn",
            value=query_exec_lambda.function_arn,
            description="Query Execution Lambda function ARN (shared service for Redshift queries)",
            export_name="QueryExecLambdaArn",
        )

        CfnOutput(
            self,
            "MetadataInstructionsTableName",
            value=self.metadata_instructions_table.table_name,
            description="DynamoDB table for metadata instructions",
            export_name="MetadataInstructionsTableName",
        )

        CfnOutput(
            self,
            "AgentCoreRoleArn",
            value=agentcore_role.role_arn,
            description="IAM role for AgentCore Runtime",
            export_name="SupervisorAgentCoreRoleArn",
        )

        CfnOutput(
            self,
            "ECRImageUri",
            value=f"{ecr_repository.repository_uri}:latest",
            description="Docker image URI for AgentCore",
            export_name="SupervisorAgentECRImageUri",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeArn",
            value=supervisor_runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN",
            export_name="SupervisorAgentRuntimeArn",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeId",
            value=supervisor_runtime.attr_agent_runtime_id,
            description="AgentCore Runtime ID",
            export_name="SupervisorAgentRuntimeId",
        )

        # Construct HTTPS endpoint URL using DEFAULT qualifier (automatically uses latest version)
        # Format: https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{runtime-arn}/invocations?qualifier=DEFAULT
        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtimes/{supervisor_runtime.attr_agent_runtime_arn}/invocations?qualifier=DEFAULT"

        CfnOutput(
            self,
            "SupervisorEndpoint",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent using DEFAULT qualifier (POST requests here)",
            export_name="SupervisorAgentEndpoint",
        )
