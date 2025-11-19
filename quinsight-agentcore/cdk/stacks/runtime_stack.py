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
    custom_resources as cr,
)
from constructs import Construct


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
        # Agent Source Code Asset & Build Trigger
        # ========================================
        
        # Import source bucket from Infra stack
        source_bucket_name = Fn.import_value("SupervisorAgentSourceBucket")
        source_bucket = s3.Bucket.from_bucket_name(
            self, "SourceBucket", source_bucket_name
        )
        
        # Deploy agent code to source bucket
        # CDK will automatically upload to S3 when code changes
        agent_source_path = str(Path(__file__).parent.parent.parent)  # quinsight-agentcore/
        
        agent_deployment = s3deploy.BucketDeployment(
            self,
            "DeployAgentSource",
            sources=[
                s3deploy.Source.asset(
                    agent_source_path,
                    exclude=[
                        # Exclude CDK and build artifacts
                        "cdk/**",
                        "cdk.out/**",
                        ".git/**",
                        ".venv/**",
                        "venv/**",
                        "__pycache__/**",
                        "*.pyc",
                        ".pytest_cache/**",
                        "node_modules/**",
                        "*.egg-info/**",
                        
                        # Exclude test files
                        "test_*.py",
                        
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
        faq_table = dynamodb.Table(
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
        # FAQ Lambda Function (Tool for Supervisor)
        # ========================================
        faq_lambda = lambda_.Function(
            self,
            "FAQLambda",
            function_name="quinstreet-faq-handler",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md","list_questions_handler.py"]
            ),
            handler="faq_redshift_handler.lambda_handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "DYNAMODB_TABLE": faq_table.table_name,
                "REDSHIFT_WORKGROUP": "quinstreet-redshift-serverless-workgroup", 
                "REDSHIFT_DATABASE": "dev",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant permissions to FAQ Lambda
        faq_table.grant_read_data(faq_lambda)
        
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                ],
                resources=["*"],  # TODO: Scope down to specific workgroup
            )
        )
        
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-serverless:GetCredentials",
                ],
                resources=["*"],  # TODO: Scope down to specific workgroup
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

        # Grant permissions for AgentCore
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                sid="InvokeBedrockModels",
                effect=iam.Effect.ALLOW,
                actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                    f"arn:aws:bedrock:{self.region}::foundation-model/us.anthropic.claude-3-5-sonnet-20241022-v2:0",
                ],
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

        # ========================================
        # Create Bedrock AgentCore Runtime
        # ========================================
        
        # Create AgentCore Runtime using CDK construct
        # Note: agent_runtime_name must match pattern: [a-zA-Z][a-zA-Z0-9_]{0,47} (no hyphens!)
        # IMPORTANT: Use source_hash as Docker image tag to trigger version creation
        # Runtime Versions are automatically created when the container URI changes
        # Using :latest doesn't trigger version creation, so we use the source hash tag
        image_tag = source_hash  # Use hash as tag to force version creation
        
        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntime",
            agent_runtime_name="quinstreet_supervisor",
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
                "IMAGE_VERSION": f"v{source_hash}"  # Also track in env var
            },
            description="Supervisor Agent Runtime for Quinstreet data analytics"
        )
        
        # Add dependency on ECR repository (image must exist)
        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        supervisor_runtime.node.add_dependency(trigger_build)  # Wait for Docker image build
        
        # Create Runtime Endpoint (provides HTTPS endpoint)
        # Note: Name must match pattern: ^[a-zA-Z][a-zA-Z0-9_]{0,47}$ (no hyphens!)
        supervisor_endpoint = bedrockagentcore.CfnRuntimeEndpoint(
            self,
            "SupervisorAgentEndpoint",
            name="quinstreet_supervisor_endpoint",
            agent_runtime_id=supervisor_runtime.attr_agent_runtime_id
        )
        
        supervisor_endpoint.node.add_dependency(supervisor_runtime)
        
        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "FAQTableName",
            value=faq_table.table_name,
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

        CfnOutput(
            self,
            "AgentCoreRuntimeEndpointArn",
            value=supervisor_endpoint.attr_agent_runtime_endpoint_arn,
            description="AgentCore Runtime Endpoint ARN",
            export_name="SupervisorAgentEndpointArn",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeEndpointName",
            value=supervisor_endpoint.name,
            description="AgentCore Runtime Endpoint Name",
            export_name="SupervisorAgentEndpointName",
        )

        # Construct HTTPS endpoint URL (standard AgentCore pattern)
        # Format: https://bedrock-agentcore.{region}.amazonaws.com/runtime/{runtime-id}/endpoint/{endpoint-name}
        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtime/{supervisor_runtime.attr_agent_runtime_id}/endpoint/{supervisor_endpoint.name}"
        
        CfnOutput(
            self,
            "SupervisorEndpoint",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent (POST requests here)",
            export_name="SupervisorAgentEndpoint",
        )

