"""
Runtime Stack V2 - Supervisor Agent + FAQ Lambda + DynamoDB (V2 Prompts)

Creates:
1. DynamoDB table for FAQ queries (shared with v1)
2. FAQ Lambda function (shared with v1)
3. Bedrock AgentCore Runtime for Supervisor Agent V2 (with PROMPT_VERSION=v2)
4. IAM roles and permissions

This is the V2 version using enhanced prompts (system_v2.md and thinking_instructions_v2.md).
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import json
import base64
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


class AgentCoreRuntimeStackV2(Stack):
    """Runtime stack V2 for Supervisor Agent with enhanced prompts and Lambda tools."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        ecr_repository: ecr.IRepository,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # ========================================
        # Load Configuration from env/dev.json
        # ========================================
        config_path = Path(__file__).parent.parent.parent / "env" / "dev.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        redshift_config = config.get("redshift", {})
        vpc_config = config.get("vpc", {})
        
        # Decode password if it's Base64 encoded
        redshift_password = redshift_config.get("password", "")
        if redshift_config.get("password_encoded", False):
            try:
                redshift_password = base64.b64decode(redshift_password).decode('utf-8')
            except Exception as e:
                raise ValueError(f"Failed to decode Base64 encoded password: {str(e)}")
        
        # ========================================
        # Agent Source Code Asset & Build Trigger
        # ========================================
        
        # Import source bucket from Infra stack
        source_bucket_name = Fn.import_value("SupervisorAgentSourceBucket")
        source_bucket = s3.Bucket.from_bucket_name(
            self, "SourceBucketV2", source_bucket_name
        )
        
        # Deploy agent code to source bucket
        # CDK will automatically upload to S3 when code changes
        agent_source_path = str(Path(__file__).parent.parent.parent)  # quinsight-agentcore/
        
        agent_deployment = s3deploy.BucketDeployment(
            self,
            "DeployAgentSourceV2",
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
        import os
        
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
            "TriggerBuildLambdaV2",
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
        physical_id = f"build-v2-{source_hash}"
        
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
            "TriggerCodeBuildV2",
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
        # DynamoDB Table for FAQ Cache (shared with v1)
        # ========================================
        # Import the existing table from v1 stack
        self.faq_table = dynamodb.Table.from_table_name(
            self,
            "FAQTableV2",
            table_name="quinstreet_FAQ"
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
                "RedshiftVPCV2",
                vpc_id=vpc_id,
            )
            
            # Import subnets by ID
            subnets = [
                ec2.Subnet.from_subnet_id(self, f"SubnetV2{i}", subnet_id)
                for i, subnet_id in enumerate(subnet_ids)
            ]
            
            # Import existing security group from v1 stack
            try:
                lambda_security_group_id = Fn.import_value("FAQLambdaSecurityGroupId")
                lambda_security_group = ec2.SecurityGroup.from_security_group_id(
                    self,
                    "FAQLambdaSecurityGroupV2",
                    security_group_id=lambda_security_group_id,
                    allow_all_outbound=True
                )
            except:
                # If v1 stack doesn't exist yet, create a new one
                lambda_security_group = ec2.SecurityGroup(
                    self,
                    "FAQLambdaSecurityGroupV2",
                    vpc=vpc,
                    description="Security group for FAQ Lambda to access Redshift (V2)",
                    allow_all_outbound=True,
                )

        # ========================================
        # FAQ Lambda Function (shared with v1)
        # ========================================
        # Import the existing Lambda from v1 stack
        # Use fromFunctionAttributes with sameEnvironment to allow permission grants
        faq_lambda_arn = Fn.import_value("FAQLambdaArn")
        faq_lambda = lambda_.Function.from_function_attributes(
            self,
            "FAQLambdaV2",
            function_arn=faq_lambda_arn,
            same_environment=True  # Allows granting permissions
        )

        # ========================================
        # Bedrock AgentCore Runtime for Supervisor V2
        # ========================================
        
        # IAM role for AgentCore Runtime V2
        agentcore_role = iam.Role(
            self,
            "SupervisorAgentCoreRoleV2",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("bedrock.amazonaws.com"),
                iam.ServicePrincipal("bedrock-agentcore.amazonaws.com")
            ),
            description="Execution role for Supervisor AgentCore Runtime V2",
        )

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
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0",
                ],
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
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*"],
            )
        )
        
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["logs:DescribeLogGroups"],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:*"],
            )
        )
        
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"],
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
        # Create Bedrock AgentCore Runtime V2
        # ========================================
        
        # Create AgentCore Runtime using CDK construct
        # Note: agent_runtime_name must match pattern: [a-zA-Z][a-zA-Z0-9_]{0,47} (no hyphens!)
        # IMPORTANT: Use source_hash as Docker image tag to trigger version creation
        # Runtime Versions are automatically created when the container URI changes
        # Using :latest doesn't trigger version creation, so we use the source hash tag
        image_tag = source_hash  # Use hash as tag to force version creation
        
        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntimeV2",
            agent_runtime_name="quinstreet_supervisor_v2",
            role_arn=agentcore_role.role_arn,
            agent_runtime_artifact=bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    # Use source_hash tag instead of :latest to trigger version creation
                    container_uri=f"{ecr_repository.repository_uri}:{image_tag}"
                )
            ),
            network_configuration=bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'
            ),
            protocol_configuration='HTTP',
            environment_variables={
                "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
                "LOG_LEVEL": "INFO",  # Enable detailed logging
                "IMAGE_VERSION": f"v{source_hash}",  # Also track in env var
                "PROMPT_VERSION": "v2",  # KEY: Use v2 prompts
                # Redshift configuration for QueryExec Agent
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,  # Decoded password
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
            },
            description="Supervisor Agent Runtime V2 for Quinstreet data analytics (Enhanced Prompts)"
        )
        
        # Add dependency on ECR repository (image must exist)
        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        supervisor_runtime.node.add_dependency(trigger_build)  # Wait for Docker image build
        
        # Note: Using DEFAULT qualifier - no separate endpoint needed
        # DEFAULT qualifier automatically uses the latest active version
        
        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "AgentCoreRoleArnV2",
            value=agentcore_role.role_arn,
            description="IAM role for AgentCore Runtime V2",
            export_name="SupervisorAgentCoreRoleArnV2",
        )

        CfnOutput(
            self,
            "ECRImageUriV2",
            value=f"{ecr_repository.repository_uri}:latest",
            description="Docker image URI for AgentCore V2",
            export_name="SupervisorAgentECRImageUriV2",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeArnV2",
            value=supervisor_runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN V2",
            export_name="SupervisorAgentRuntimeArnV2",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeIdV2",
            value=supervisor_runtime.attr_agent_runtime_id,
            description="AgentCore Runtime ID V2",
            export_name="SupervisorAgentRuntimeIdV2",
        )

        # Construct HTTPS endpoint URL using DEFAULT qualifier (automatically uses latest version)
        # Format: https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{runtime-arn}/invocations?qualifier=DEFAULT
        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtimes/{supervisor_runtime.attr_agent_runtime_arn}/invocations?qualifier=DEFAULT"
        
        CfnOutput(
            self,
            "SupervisorEndpointV2",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent V2 using DEFAULT qualifier (POST requests here)",
            export_name="SupervisorAgentEndpointV2",
        )

