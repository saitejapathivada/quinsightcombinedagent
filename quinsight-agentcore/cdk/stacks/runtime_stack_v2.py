"""
Runtime Stack V2 - Supervisor Agent + FAQ Lambda + DynamoDB

Creates:
1. DynamoDB table for FAQ queries (V2)
2. FAQ Lambda function (tool for Supervisor agent) (V2)
3. Bedrock AgentCore Runtime for Supervisor Agent (direct HTTPS endpoint) (V2)
4. IAM roles and permissions (V2)

This stack is for testing model optimization without affecting production stacks.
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
# Path resolution: __file__ is at cdk/stacks/runtime_stack_v2.py
# We need to go up to quinsight-agentcore/ to access shared/
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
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
    print(
        f"[OK] Successfully imported model config from {project_root}/shared/model_config.py")
except ImportError as e:
    MODELS_IMPORTED = False
    print(
        f"[WARN] Warning: Could not import model config from {project_root}/shared/model_config.py: {e}")
    print("   Using fallback configuration")


class AgentCoreRuntimeStackV2(Stack):
    """Runtime stack V2 for Supervisor Agent and Lambda tools (testing model optimization)."""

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
        # Get prompt version from CDK context or default to 'v4' for V2 stack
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
        role_mappings_config = config.get("role_mappings", {}) or {}
        langfuse_config = config.get("langfuse", {})
        # Model IDs from config file (for priority combinations)
        models_config = config.get("models", {})

        # Azure AD configuration for JWT authentication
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

        # Import source bucket from Infra stack V2
        source_bucket_name = Fn.import_value("SupervisorAgentSourceBucketV2")
        source_bucket = s3.Bucket.from_bucket_name(
            self, "SourceBucket", source_bucket_name
        )

        # Deploy agent code to source bucket
        # quinsight-agentcore/
        agent_source_path = str(Path(__file__).parent.parent.parent)

        agent_deployment = s3deploy.BucketDeployment(
            self,
            "DeployAgentSource",
            sources=[
                s3deploy.Source.asset(
                    agent_source_path,
                    exclude=[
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
                        "test_*.py",
                        "**/test_*.py",
                        "**/.cache/**",
                        ".cache/**",
                    ]
                )
            ],
            destination_bucket=source_bucket,
            destination_key_prefix="",
            prune=False,
            memory_limit=512,
        )

        # Compute a hash from the source directory content to detect changes
        # Uses file content (not mtime) for reliable change detection
        import hashlib

        def compute_source_hash(directory: str) -> str:
            """Compute hash of directory based on file content for reliable change detection."""
            hash_md5 = hashlib.md5()
            for root, _, files in os.walk(directory):
                # Skip build artifacts and dependencies
                if any(x in root for x in ['cdk', '.git', 'venv', '__pycache__', 'node_modules', 'cdk.out', '.pytest_cache']):
                    continue
                for file in sorted(files):
                    # Include all relevant source files
                    if file.endswith(('.py', '.md', '.txt', '.yaml', '.yml', '.json')):
                        filepath = os.path.join(root, file)
                        try:
                            # Hash file content for reliable change detection
                            # This ensures model_config.py changes always trigger rebuilds
                            with open(filepath, 'rb') as f:
                                file_content = f.read()
                                # Include relative path and content in hash
                                rel_path = os.path.relpath(filepath, directory)
                                hash_md5.update(f"{rel_path}:".encode())
                                hash_md5.update(file_content)
                        except (IOError, OSError):
                            # Skip files that can't be read (permissions, etc.)
                            pass
            return hash_md5.hexdigest()[:16]

        source_hash = compute_source_hash(agent_source_path)

        # Import CodeBuild project name from Infra stack V2
        codebuild_project_name = Fn.import_value(
            "SupervisorAgentBuildProjectV2")

        # Custom Resource Provider for CodeBuild trigger with waiter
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
        
        physical_id = f"build-{source_hash}"
        
        if request_type == 'Delete':
            cfnresponse.send(event, context, cfnresponse.SUCCESS, {}, physical_id)
            return
        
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
        
        max_wait_time = 900
        poll_interval = 30
        elapsed = 0
        
        while elapsed < max_wait_time:
            time.sleep(poll_interval)
            elapsed += poll_interval
            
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
        
        error_msg = f"Build did not complete within {max_wait_time}s"
        print(error_msg)
        cfnresponse.send(event, context, cfnresponse.FAILED, 
                       {'Error': error_msg}, physical_id)
        
    except Exception as e:
        print(f"Error: {str(e)}")
        cfnresponse.send(event, context, cfnresponse.FAILED, 
                       {'Error': str(e)}, physical_id)
"""),
            timeout=Duration.minutes(15),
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
                "SourceHash": source_hash,
            },
        )

        trigger_build.node.add_dependency(agent_deployment)

        # ========================================
        # DynamoDB Table for FAQ Cache (V2)
        # ========================================
        self.faq_table = dynamodb.Table(
            self,
            "FAQTable",
            table_name="quinstreet_FAQ_V2",
            partition_key=dynamodb.Attribute(
                name="question_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # DynamoDB Table for Metadata Instructions (V2)
        # ========================================
        self.metadata_instructions_table = dynamodb.Table(
            self,
            "MetadataInstructionsTable",
            table_name="quinstreet_metadata_instructions_V2",
            partition_key=dynamodb.Attribute(
                name="instructions_type",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # DynamoDB Table for Saved Queries (V2)
        # ========================================
        self.saved_queries_table = dynamodb.Table(
            self,
            "SavedQueriesTable",
            table_name="quinstreet_saved_queries_V2",
            partition_key=dynamodb.Attribute(
                name="user_id",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="question_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # DynamoDB Table for Recent Queries (V2)
        # ========================================
        self.recent_queries_table = dynamodb.Table(
            self,
            "RecentQueriesTable",
            table_name="quinstreet_recent_queries_V2",
            partition_key=dynamodb.Attribute(
                name="user_id",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="question_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # DynamoDB Table for Feedback (V2)
        # ========================================
        self.feedback_table = dynamodb.Table(
            self,
            "FeedbackTable",
            table_name="quinstreet_feedback_V2",
            partition_key=dynamodb.Attribute(
                name="user_id",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="feedback_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # VPC Configuration for Redshift Access and AgentCore Runtime
        # ========================================
        vpc_id = vpc_config.get("vpc_id")
        subnet_ids = vpc_config.get("subnet_ids", [])

        vpc = None
        subnets = []
        lambda_security_group = None
        agentcore_security_group = None
        vpc_endpoint_sg = None

        if vpc_id and subnet_ids:
            vpc = ec2.Vpc.from_lookup(
                self,
                "RedshiftVPC",
                vpc_id=vpc_id,
            )

            subnets = [
                ec2.Subnet.from_subnet_id(self, f"Subnet{i}", subnet_id)
                for i, subnet_id in enumerate(subnet_ids)
            ]

            lambda_security_group = ec2.SecurityGroup(
                self,
                "FAQLambdaSecurityGroup",
                vpc=vpc,
                description="Security group for FAQ Lambda to access Redshift (V2)",
                allow_all_outbound=True,
            )

            CfnOutput(
                self,
                "LambdaSecurityGroupId",
                value=lambda_security_group.security_group_id,
                description="Security Group ID for FAQ Lambda V2",
                export_name="FAQLambdaSecurityGroupIdV2",
            )

            # ========================================
            # Security Group for AgentCore Runtime (V2)
            # ========================================
            agentcore_security_group = ec2.SecurityGroup(
                self,
                "AgentCoreSecurityGroup",
                vpc=vpc,
                description="Security group for Bedrock AgentCore Runtime V2",
                allow_all_outbound=True,  # Allow outbound to VPC endpoints
            )

            # No inbound rules needed - AgentCore is invoked via HTTPS endpoint
            # The runtime makes outbound calls to AWS services via VPC endpoints

            CfnOutput(
                self,
                "AgentCoreSecurityGroupId",
                value=agentcore_security_group.security_group_id,
                description="Security Group ID for AgentCore Runtime V2",
                export_name="AgentCoreSecurityGroupIdV2",
            )

            # ========================================
            # VPC Endpoint Security Group Configuration (Optional)
            # ========================================
            # NOTE: In shared VPCs, consumer accounts cannot create VPC endpoints.
            # The VPC owner must create the endpoints, or they may already exist.
            #
            # If VPC endpoints exist (created by VPC owner), the security groups
            # on those endpoints should allow traffic from the AgentCore security group.
            #
            # AgentCore Runtime will work in VPC mode with:
            # 1. Existing VPC endpoints (if created by VPC owner)
            # 2. Internet access via NAT Gateway (if VPC has internet connectivity)
            #
            # The AgentCore security group allows all outbound traffic, so it can
            # communicate with AWS services via VPC endpoints or internet.
            #
            # To configure VPC endpoint security groups manually:
            # 1. Find the VPC endpoints in AWS Console (VPC → Endpoints)
            # 2. Edit their security groups to allow inbound HTTPS (443) from
            #    the AgentCore security group (exported as AgentCoreSecurityGroupIdV2)
            pass  # Security group configuration handled by VPC owner or existing endpoints

        # ========================================
        # FAQ Lambda Function (V2)
        # ========================================
        project_root = Path(__file__).parent.parent.parent
        lambda_dir = project_root / "lambda"
        shared_dir = project_root / "shared"

        # Extract cluster identifier from hostname
        redshift_cluster_id = redshift_config.get("cluster_id", "")
        if not redshift_cluster_id and redshift_config.get("host", ""):
            host = redshift_config.get("host", "")
            host_without_port = host.split(':')[0]
            import re
            pattern = r'^([^.]+)\.[^.]+\.redshift\.amazonaws\.com'
            match = re.match(pattern, host_without_port)
            if match:
                redshift_cluster_id = match.group(1)
            else:
                parts = host_without_port.split('.')
                if len(parts) > 0:
                    redshift_cluster_id = parts[0]

        # Create Lambda bundle locally (V2 bundle directory)
        import shutil
        bundle_dir = Path(__file__).parent / "cdk.out" / "faq-lambda-bundle-v2"
        bundle_dir.mkdir(parents=True, exist_ok=True)
        (bundle_dir / "lambda").mkdir(exist_ok=True)
        (bundle_dir / "shared").mkdir(exist_ok=True)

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
            function_name="quinstreet-faq-handler-v2",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(str(bundle_dir)),
            handler="lambda.faq_redshift_handler.lambda_handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "DYNAMODB_TABLE": self.faq_table.table_name,
                "SAVED_QUERIES_TABLE_NAME": self.saved_queries_table.table_name,
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
                "REDSHIFT_CLUSTER_ID": redshift_cluster_id,
                "USE_REDSHIFT_DATA_API": "true",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
            vpc=vpc if vpc_id else None,
            vpc_subnets=ec2.SubnetSelection(
                subnets=subnets) if subnets else None,
            security_groups=[
                lambda_security_group] if lambda_security_group else None,
            allow_public_subnet=False,
        )

        # ========================================
        # Lambda Layer for redshift-connector (V2)
        # ========================================
        import subprocess
        layer_bundle_dir = Path(__file__).parent / \
            "cdk.out" / "redshift-layer-bundle-v2"
        layer_bundle_dir.mkdir(parents=True, exist_ok=True)
        python_dir = layer_bundle_dir / "python"
        python_dir.mkdir(exist_ok=True)

        try:
            result = subprocess.run(
                ["pip", "install", "redshift-connector>=2.0.0",
                    "-t", str(python_dir)],
                check=True,
                capture_output=True,
                text=True
            )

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
            layer_version_name="quinstreet-redshift-connector-v2",
            description="Lambda layer with redshift-connector for ARM64 (V2)",
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
            compatible_architectures=[lambda_.Architecture.ARM_64],
            code=lambda_.Code.from_asset(str(layer_bundle_dir)),
        )

        faq_lambda.add_layers(redshift_layer)

        CfnOutput(
            self,
            "RedshiftLayerArn",
            value=redshift_layer.layer_version_arn,
            description="ARN of the Lambda layer containing redshift-connector (V2)",
            export_name="RedshiftConnectorLayerArnV2",
        )

        self.faq_table.grant_read_data(faq_lambda)
        self.saved_queries_table.grant_read_data(faq_lambda)

        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftDataAPIPermissions",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:BatchExecuteStatement",
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                    "redshift-data:CancelStatement",
                ],
                resources=["*"],
            )
        )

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
        # Query Execution Lambda Function (V2)
        # ========================================
        query_exec_bundle_dir = Path(
            __file__).parent / "cdk.out" / "queryexec-lambda-bundle-v2"
        query_exec_bundle_dir.mkdir(parents=True, exist_ok=True)
        (query_exec_bundle_dir / "lambda").mkdir(exist_ok=True)
        (query_exec_bundle_dir / "shared").mkdir(exist_ok=True)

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
            function_name="quinstreet-query-exec-handler-v2",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(str(query_exec_bundle_dir)),
            handler="lambda.query_exec_redshift_handler.lambda_handler",
            timeout=Duration.seconds(300),
            memory_size=512,
            environment={
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
                "REDSHIFT_CLUSTER_ID": redshift_cluster_id,
                "USE_REDSHIFT_DATA_API": "true",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
            vpc=vpc if vpc_id else None,
            vpc_subnets=ec2.SubnetSelection(
                subnets=subnets) if subnets else None,
            security_groups=[
                lambda_security_group] if lambda_security_group else None,
            allow_public_subnet=False,
        )

        query_exec_lambda.add_layers(redshift_layer)

        query_exec_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="RedshiftDataAPIPermissions",
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:BatchExecuteStatement",
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                    "redshift-data:CancelStatement",
                ],
                resources=["*"],
            )
        )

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
        # Bedrock AgentCore Runtime for Supervisor (V2)
        # ========================================

        agentcore_role = iam.Role(
            self,
            "SupervisorAgentCoreRole",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("bedrock.amazonaws.com"),
                iam.ServicePrincipal("bedrock-agentcore.amazonaws.com")
            ),
            description="Execution role for Supervisor AgentCore Runtime V2",
        )

        # Collect all model IDs from all 5 priority combinations for IAM permissions
        # This ensures the runtime can use any of the 5 model combinations
        all_priority_models = {
            # Priority 1: Ultra-Fast (All Qwen)
            "qwen.qwen3-32b-v1:0",
            "qwen.qwen3-coder-30b-a3b-v1:0",
            # Priority 2: Fast + Quality (Qwen + Mistral)
            "mistral.mixtral-8x7b-instruct-v0:1",
            # Priority 3: Balanced Speed (Mixed Providers)
            "google.gemma-3-4b-it",
            # Priority 4: Fast + Proven (Qwen + Claude)
            "anthropic.claude-3-haiku-20240307-v1:0",
            # Priority 5: Conservative Fast (Mistral + Claude)
            # (already included above)
            # Visualization model (used by viz agent)
            "mistral.mistral-large-2407-v1:0",
            # Supervisor and SQL generation models (commonly used)
            "anthropic.claude-3-5-sonnet-20241022-v2:0",
            # Nova models (for nova_micro, nova_lite, nova_pro configurations)
            "us.amazon.nova-micro-v1:0",
            "us.amazon.nova-lite-v1:0",
            "us.amazon.nova-pro-v1:0",
            # Llama models (for llama4-scout and other configurations)
            "us.meta.llama4-scout-17b-instruct-v1:0",
            "us.meta.llama4-maverick-17b-instruct-v1:0",
        }

        # Add models from config file if present
        if models_config:
            all_priority_models.update(models_config.values())

        # Build model ARNs for IAM permissions (both foundation-model and inference-profile formats)
        # Some models like Llama and Nova are accessed via inference profiles, not just foundation models
        # Also need to handle model ID variations (e.g., us.meta.* vs meta.*, us.amazon.* vs amazon.*) and multiple regions
        # AWS Bedrock may route to different regions, so we need permissions for primary region and us-east-1 (common fallback)
        model_arns = []
        # Use primary region and common fallback regions to keep policy size manageable
        # IAM policy has a 6144 character limit, so we optimize by limiting regions
        # AWS Bedrock may route to us-east-1 or us-east-2, so we need permissions for both
        regions_to_try = [
            self.region,  # Primary stack region (us-west-2)
            # Common default region (where AWS sometimes routes requests)
            "us-east-1",
            # Another common routing region (found in error messages)
            "us-east-2",
        ]

        # Models that require inference profiles (Nova, Llama, and Claude models with us.anthropic. prefix)
        inference_profile_models = {
            "us.amazon.nova-micro-v1:0", "us.amazon.nova-lite-v1:0", "us.amazon.nova-pro-v1:0",
            "amazon.nova-micro-v1:0", "amazon.nova-lite-v1:0", "amazon.nova-pro-v1:0",
            "us.meta.llama4-scout-17b-instruct-v1:0", "us.meta.llama4-maverick-17b-instruct-v1:0",
            "meta.llama4-scout-17b-instruct-v1:0", "meta.llama4-maverick-17b-instruct-v1:0",
        }
        
        # Helper function to check if a model needs inference profile ARN
        def needs_inference_profile(model_id):
            """Check if model requires inference profile ARN."""
            # Models explicitly in the list
            if model_id in inference_profile_models:
                return True
            # Claude models with us.anthropic. prefix need inference profiles
            if model_id.startswith("us.anthropic."):
                return True
            # Claude models with global.anthropic. prefix need inference profiles
            if model_id.startswith("global.anthropic."):
                return True
            return False

        for model_id in all_priority_models:
            # Handle model ID variations (e.g., us.meta.llama4-* vs meta.llama4-*, us.amazon.nova-* vs amazon.nova-*, us.anthropic.* vs anthropic.*)
            # Only add variants for models that actually have the us.* prefix to reduce policy size
            model_variants = [model_id]
            if model_id.startswith("us.meta."):
                # Also add variant without 'us.' prefix (AWS sometimes strips it)
                model_variants.append(model_id.replace("us.meta.", "meta.", 1))
            elif model_id.startswith("us.amazon."):
                # Also add variant without 'us.' prefix (AWS sometimes strips it)
                model_variants.append(
                    model_id.replace("us.amazon.", "amazon.", 1))
            elif model_id.startswith("us.anthropic."):
                # Also add variant without 'us.' prefix (AWS sometimes strips it)
                model_variants.append(
                    model_id.replace("us.anthropic.", "anthropic.", 1))
            elif model_id.startswith("global.anthropic."):
                # Also add variant without 'global.' prefix (AWS sometimes strips it)
                model_variants.append(
                    model_id.replace("global.anthropic.", "anthropic.", 1))
            # Note: We don't add 'us.' or 'global.' prefix for models that don't have it, to reduce policy size
            # If a model without prefix is used, it will work with the original model_id

            for variant_model_id in model_variants:
                for region in regions_to_try:
                    # Foundation model ARN format (always needed)
                    model_arns.append(
                        f"arn:aws:bedrock:{region}::foundation-model/{variant_model_id}")

                    # Only add inference profile ARNs for models that actually need them (Nova, Llama, Claude with us.anthropic.)
                    if needs_inference_profile(variant_model_id):
                        # Inference profile ARN format (needed for Nova, Llama, and Claude models with us.anthropic. prefix)
                        model_arns.append(
                            f"arn:aws:bedrock:{region}::inference-profile/{variant_model_id}")
                        # Account-specific inference profile (only for primary region to save space)
                        if region == self.region:
                            model_arns.append(
                                f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{variant_model_id}")

        # Also include models from model_config.py if available (for backward compatibility)
        # Only add for primary region to avoid policy size issues
        if MODELS_IMPORTED:
            try:
                config_model_arns = get_model_arns(self.region)
                model_arns.extend(config_model_arns)
                # Only add inference-profile versions for models that need them (Nova, Llama, Claude with us.anthropic.)
                for arn in config_model_arns:
                    if "foundation-model" in arn:
                        model_id = arn.split("/")[-1]
                        # Add inference profiles for Nova/Llama models or Claude models with us.anthropic. or global.anthropic. prefix
                        if any(nova_or_llama in model_id for nova_or_llama in ["nova", "llama4"]) or model_id.startswith("us.anthropic.") or model_id.startswith("global.anthropic."):
                            model_arns.append(
                                f"arn:aws:bedrock:{self.region}::inference-profile/{model_id}")
                            model_arns.append(
                                f"arn:aws:bedrock:{self.region}:{self.account}:inference-profile/{model_id}")
            except Exception as e:
                print(
                    f"Warning: Could not get model ARNs from model_config: {e}")

        # Remove duplicates while preserving order
        model_arns = list(dict.fromkeys(model_arns))

        # Add inference profile ARNs for global Claude Sonnet 4 model
        # This model requires inference profile access (not direct foundation model access)
        global_claude_sonnet4_model_id = "global.anthropic.claude-sonnet-4-20250514-v1:0"
        # Also handle the non-global version in case SDK strips the prefix
        non_global_claude_sonnet4_model_id = "anthropic.claude-sonnet-4-20250514-v1:0"

        for region in regions_to_try:
            # Global inference profile ARN format (for model ID with global. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{global_claude_sonnet4_model_id}"
            )
            # Inference profile ARN for non-global version (in case SDK strips global. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{non_global_claude_sonnet4_model_id}"
            )
            # Foundation model ARN for non-global version (in case SDK tries to use it as foundation model)
            # Note: This may fail with "on-demand not supported" but we need IAM permission to try
            model_arns.append(
                f"arn:aws:bedrock:{region}::foundation-model/{non_global_claude_sonnet4_model_id}"
            )
            # Account-specific inference profile (only for primary region to save space)
            if region == self.region:
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{global_claude_sonnet4_model_id}"
                )
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{non_global_claude_sonnet4_model_id}"
                )

        # Add regionless ARNs (for global/wildcard access patterns)
        # AWS Bedrock may use regionless ARNs (arn:aws:bedrock:::) for global resources
        # This is required to fix AccessDeniedException when AWS uses regionless ARN format
        model_arns.append(
            f"arn:aws:bedrock:::foundation-model/{non_global_claude_sonnet4_model_id}"
        )
        model_arns.append(
            f"arn:aws:bedrock:::inference-profile/{global_claude_sonnet4_model_id}"
        )
        model_arns.append(
            f"arn:aws:bedrock:::inference-profile/{non_global_claude_sonnet4_model_id}"
        )

        # Add Claude 3.7 Sonnet model ARNs (both with and without us. prefix, all regions)
        # AWS may route to different regions and may strip the us. prefix
        claude_37_sonnet_with_us = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"
        claude_37_sonnet_without_us = "anthropic.claude-3-7-sonnet-20250219-v1:0"
        
        for region in regions_to_try:
            # Foundation model ARNs (with us. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::foundation-model/{claude_37_sonnet_with_us}")
            # Inference profile ARNs (with us. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{claude_37_sonnet_with_us}")
            # Foundation model ARNs (without us. prefix - AWS sometimes strips it)
            model_arns.append(
                f"arn:aws:bedrock:{region}::foundation-model/{claude_37_sonnet_without_us}")
            # Inference profile ARNs (without us. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{claude_37_sonnet_without_us}")
            # Account-specific inference profile (only for primary region to save space)
            if region == self.region:
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{claude_37_sonnet_with_us}")
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{claude_37_sonnet_without_us}")

        # Add Claude Opus 4.5 model ARNs (global model - requires inference profiles)
        # This model requires inference profile access (not direct foundation model access)
        global_claude_opus45_model_id = "global.anthropic.claude-opus-4-5-20251101-v1:0"
        # Also handle the non-global version in case SDK strips the prefix
        non_global_claude_opus45_model_id = "anthropic.claude-opus-4-5-20251101-v1:0"

        for region in regions_to_try:
            # Global inference profile ARN format (for model ID with global. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{global_claude_opus45_model_id}"
            )
            # Inference profile ARN for non-global version (in case SDK strips global. prefix)
            model_arns.append(
                f"arn:aws:bedrock:{region}::inference-profile/{non_global_claude_opus45_model_id}"
            )
            # Foundation model ARN for non-global version (in case SDK tries to use it as foundation model)
            # Note: This may fail with "on-demand not supported" but we need IAM permission to try
            model_arns.append(
                f"arn:aws:bedrock:{region}::foundation-model/{non_global_claude_opus45_model_id}"
            )
            # Account-specific inference profile (only for primary region to save space)
            if region == self.region:
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{global_claude_opus45_model_id}"
                )
                model_arns.append(
                    f"arn:aws:bedrock:{region}:{self.account}:inference-profile/{non_global_claude_opus45_model_id}"
                )

        # Add regionless ARNs (for global/wildcard access patterns)
        # AWS Bedrock may use regionless ARNs (arn:aws:bedrock:::) for global resources
        model_arns.append(
            f"arn:aws:bedrock:::foundation-model/{non_global_claude_opus45_model_id}"
        )
        model_arns.append(
            f"arn:aws:bedrock:::inference-profile/{global_claude_opus45_model_id}"
        )
        model_arns.append(
            f"arn:aws:bedrock:::inference-profile/{non_global_claude_opus45_model_id}"
        )

        # Remove duplicates again after adding Claude Opus 4.5 ARNs
        model_arns = list(dict.fromkeys(model_arns))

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
                resources=model_arns if model_arns else [
                    # Fallback if no models found
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                    f"arn:aws:bedrock:{self.region}::foundation-model/mistral.mistral-large-2407-v1:0",
                ],
            )
        )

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

        faq_lambda.grant_invoke(agentcore_role)
        query_exec_lambda.grant_invoke(agentcore_role)
        self.metadata_instructions_table.grant_read_data(agentcore_role)
        ecr_repository.grant_pull(agentcore_role)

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
        # Create Bedrock AgentCore Runtime (V2)
        # ========================================

        image_tag = source_hash

        # Build network configuration based on VPC availability
        # Per AWS Bedrock AgentCore Developer Guide (pages 1056-1081):
        # networkModeConfig property contains subnets and securityGroups (not subnet_ids/security_group_ids)
        if vpc_id and subnet_ids and agentcore_security_group:
            # Configure for VPC mode with networkModeConfig
            # Structure matches AWS CLI/SDK examples from official documentation
            network_config = bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='VPC',
                network_mode_config={
                    "subnets": [subnet.subnet_id for subnet in subnets],
                    "securityGroups": [agentcore_security_group.security_group_id],
                }
            )
        else:
            # Fallback to PUBLIC mode if VPC not configured
            network_config = bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'
            )

        runtime_props = {
            "agent_runtime_name": "quinstreet_supervisor_v2",  # Unique name for V2
            "role_arn": agentcore_role.role_arn,
            "agent_runtime_artifact": bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    container_uri=f"{ecr_repository.repository_uri}:{image_tag}"
                )
            ),
            "network_configuration": network_config,
            "protocol_configuration": 'HTTP',
            # Configure header forwarding to handler (now available in CDK 2.232.2+)
            # Standard headers (X-Amzn-Bedrock-AgentCore-Runtime-Session-Id, X-Amzn-Trace-Id) are
            # automatically forwarded by Bedrock AgentCore Runtime - no need to add them to allowlist.
            # Only custom headers that match the pattern X-Amzn-Bedrock-AgentCore-Runtime-Custom-* need to be allowlisted.
            "request_header_configuration": bedrockagentcore.CfnRuntime.RequestHeaderConfigurationProperty(
                request_header_allowlist=[
                    # JWT token (used by authorizer, also available in handler)
                    "Authorization",
                    "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid",  # Custom user ID
                    "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role",
                    "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id",
                    "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id"  # Custom role
                ]
            ),
        }

        if azure_ad_enabled and azure_discovery_url and azure_client_id:
            runtime_props["authorizer_configuration"] = bedrockagentcore.CfnRuntime.AuthorizerConfigurationProperty(
                custom_jwt_authorizer=bedrockagentcore.CfnRuntime.CustomJWTAuthorizerConfigurationProperty(
                    discovery_url=azure_discovery_url,
                    allowed_audience=[azure_client_id, azure_api_audience]
                )
            )

        # Get model IDs from config file if available, otherwise fall back to model_config.py
        # This allows using priority combinations from env/{priority}.json files
        if models_config:
            # Use models from config file (priority combinations)
            supervisor_model = models_config.get("supervisor")
            sql_generation_model = models_config.get("sql_generation")
            sql_authorization_model = models_config.get("sql_authorization")
            metadata_model = models_config.get("metadata")
            visualization_model = models_config.get("visualization")

            # Validate all required models are present
            if not all([supervisor_model, sql_generation_model, sql_authorization_model, metadata_model, visualization_model]):
                raise ValueError(
                    f"Config file {config_path} missing required model IDs in 'models' section")

            print(f"Using model IDs from config file {config_path}:")
            print(f"  Supervisor: {supervisor_model}")
            print(f"  SQL Generation: {sql_generation_model}")
            print(f"  SQL Authorization: {sql_authorization_model}")
            print(f"  Metadata: {metadata_model}")
            print(f"  Visualization: {visualization_model}")
        else:
            # Fall back to model_config.py (backward compatibility)
            if MODELS_IMPORTED:
                supervisor_model = get_supervisor_model()
                sql_generation_model = get_sql_generation_model()
                sql_authorization_model = get_sql_authorization_model()
                metadata_model = get_metadata_model()
                visualization_model = get_visualization_model()
                print("Using model IDs from model_config.py:")
                print(f"  Supervisor: {supervisor_model}")
                print(f"  SQL Generation: {sql_generation_model}")
                print(f"  SQL Authorization: {sql_authorization_model}")
                print(f"  Metadata: {metadata_model}")
                print(f"  Visualization: {visualization_model}")
            else:
                # Final fallback to hardcoded defaults (matching model_config.py)
                # These should match the MODELS dict in shared/model_config.py
                supervisor_model = "qwen.qwen3-32b-v1:0"
                sql_generation_model = "qwen.qwen3-32b-v1:0"
                sql_authorization_model = "qwen.qwen3-coder-30b-a3b-v1:0"
                metadata_model = "qwen.qwen3-32b-v1:0"
                visualization_model = "qwen.qwen3-32b-v1:0"
                print(
                    "[WARN] Warning: Using hardcoded default model IDs (model_config.py import failed)")
                print("   These defaults match model_config.py MODELS dict:")
                print(f"     Supervisor: {supervisor_model}")
                print(f"     SQL Generation: {sql_generation_model}")
                print(f"     SQL Authorization: {sql_authorization_model}")
                print(f"     Metadata: {metadata_model}")
                print(f"     Visualization: {visualization_model}")

        runtime_props["environment_variables"] = {
            "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
            "METADATA_INSTRUCTIONS_TABLE_NAME": self.metadata_instructions_table.table_name,
            "QUERY_EXEC_LAMBDA_ARN": query_exec_lambda.function_arn,
            "LOG_LEVEL": "INFO",
            "IMAGE_VERSION": f"v{source_hash}",
            "PROMPT_VERSION": prompt_version,
            # AWS Region configuration (critical for Strands Agent to use correct region)
            "AWS_REGION": self.region,
            "AWS_DEFAULT_REGION": self.region,
            "BEDROCK_REGION": self.region,
            # Langfuse observability configuration
            "LANGFUSE_PUBLIC_KEY": langfuse_public_key,
            "LANGFUSE_SECRET_KEY": langfuse_secret_key,
            "LANGFUSE_BASE_URL": langfuse_base_url,
            "DISABLE_STRANDS_OTEL": "true",  # Prevent duplicate traces
            # Disable AWS ADOT to use only Langfuse OTEL
            "DISABLE_ADOT_OBSERVABILITY": "true",
            # Model IDs (from config file or fallback)
            "SUPERVISOR_MODEL_ID": supervisor_model,
            "SQL_GENERATION_MODEL_ID": sql_generation_model,
            "SQL_AUTHORIZATION_MODEL_ID": sql_authorization_model,
            "METADATA_MODEL_ID": metadata_model,
            "VISUALIZATION_MODEL_ID": visualization_model,
            # Legacy compatibility
            "CLAUDE_MODEL_ID": visualization_model,
            "BEDROCK_MODEL_ID": sql_generation_model,
            # Runtime auth/RBAC configuration (used inside Supervisor runtime container)
            "AZURE_DISCOVERY_URL": azure_discovery_url or "",
            "AZURE_ALLOWED_AUDIENCES": json.dumps([azure_client_id, azure_api_audience])
            if (azure_client_id and azure_api_audience)
            else "[]",
            "ROLE_MAPPINGS_JSON": json.dumps(role_mappings_config),
        }

        runtime_props[
            "description"] = "Supervisor Agent Runtime V2 for Quinstreet data analytics (model optimization testing)"

        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntime",
            **runtime_props
        )

        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        supervisor_runtime.node.add_dependency(trigger_build)

        # ========================================
        # Outputs (V2 exports)
        # ========================================
        CfnOutput(
            self,
            "FAQTableName",
            value=self.faq_table.table_name,
            description="DynamoDB table for FAQ queries (V2)",
            export_name="FAQTableNameV2",
        )

        CfnOutput(
            self,
            "FAQLambdaArn",
            value=faq_lambda.function_arn,
            description="FAQ Lambda function ARN (V2)",
            export_name="FAQLambdaArnV2",
        )

        CfnOutput(
            self,
            "QueryExecLambdaArn",
            value=query_exec_lambda.function_arn,
            description="Query Execution Lambda function ARN (V2)",
            export_name="QueryExecLambdaArnV2",
        )

        CfnOutput(
            self,
            "MetadataInstructionsTableName",
            value=self.metadata_instructions_table.table_name,
            description="DynamoDB table for metadata instructions (V2)",
            export_name="MetadataInstructionsTableNameV2",
        )

        CfnOutput(
            self,
            "SavedQueriesTableName",
            value=self.saved_queries_table.table_name,
            description="DynamoDB table for saved queries (V2)",
            export_name="SavedQueriesTableNameV2",
        )

        CfnOutput(
            self,
            "RecentQueriesTableName",
            value=self.recent_queries_table.table_name,
            description="DynamoDB table for recent queries (V2)",
            export_name="RecentQueriesTableNameV2",
        )

        CfnOutput(
            self,
            "FeedbackTableName",
            value=self.feedback_table.table_name,
            description="DynamoDB table for feedback (V2)",
            export_name="FeedbackTableNameV2",
        )

        # NOTE:
        # Do NOT manually define "ExportsOutputRef..." outputs.
        # CDK auto-generates those outputs when another stack (e.g., QuinstreetAPIV2)
        # references values from this stack. Manually adding them causes duplicate
        # output IDs during synth ("section 'Outputs' already contains ...").

        CfnOutput(
            self,
            "AgentCoreRoleArn",
            value=agentcore_role.role_arn,
            description="IAM role for AgentCore Runtime (V2)",
            export_name="SupervisorAgentCoreRoleArnV2",
        )

        CfnOutput(
            self,
            "ECRImageUri",
            value=f"{ecr_repository.repository_uri}:latest",
            description="Docker image URI for AgentCore (V2)",
            export_name="SupervisorAgentECRImageUriV2",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeArn",
            value=supervisor_runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN (V2)",
            export_name="SupervisorAgentRuntimeArnV2",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeId",
            value=supervisor_runtime.attr_agent_runtime_id,
            description="AgentCore Runtime ID (V2)",
            export_name="SupervisorAgentRuntimeIdV2",
        )

        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtimes/{supervisor_runtime.attr_agent_runtime_arn}/invocations?qualifier=DEFAULT"

        CfnOutput(
            self,
            "SupervisorEndpoint",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent V2",
            export_name="SupervisorAgentEndpointV2",
        )
