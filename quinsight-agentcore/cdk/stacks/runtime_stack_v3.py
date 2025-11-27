"""
Runtime Stack V3 - Supervisor Agent + FAQ Lambda + DynamoDB (V3 Fast Enterprise Prompts)

Creates:
1. DynamoDB table for FAQ queries (shared with v1/v2)
2. FAQ Lambda function (shared with v1/v2)
3. Bedrock AgentCore Runtime for Supervisor Agent V3 (with PROMPT_VERSION=v3)
4. IAM roles and permissions

This is the V3 version using fast enterprise prompts (system_v3.md and thinking_instructions_v3.md).
Optimized for speed while maintaining quality - best of both worlds.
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


class AgentCoreRuntimeStackV3(Stack):
    """Runtime stack V3 for Supervisor Agent with fast enterprise prompts and Lambda tools."""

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
            self, "SourceBucketV3", source_bucket_name
        )
        
        # Deploy agent code to source bucket
        agent_source_path = str(Path(__file__).parent.parent.parent)  # quinsight-agentcore/
        
        agent_deployment = s3deploy.BucketDeployment(
            self,
            "DeployAgentSourceV3",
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
                        "**/.cache/**",
                        ".cache/**",
                        "test_*.py",
                        "**/test_*.py",
                    ]
                )
            ],
            destination_bucket=source_bucket,
            destination_key_prefix="",
            prune=False,
            memory_limit=512,
        )
        
        # Compute source hash
        import hashlib
        import os
        
        def compute_source_hash(directory: str) -> str:
            """Compute hash of directory based on file modification times"""
            hash_md5 = hashlib.md5()
            for root, _, files in os.walk(directory):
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
        
        # Custom Resource Provider for CodeBuild trigger
        trigger_build_lambda = lambda_.Function(
            self,
            "TriggerBuildLambdaV3",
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
        
        physical_id = f"build-v3-{source_hash}"
        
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
            "TriggerCodeBuildV3",
            service_token=trigger_build_lambda.function_arn,
            resource_type="Custom::CodeBuildTrigger",
            properties={
                "ProjectName": codebuild_project_name,
                "SourceHash": source_hash,
            },
        )
        
        trigger_build.node.add_dependency(agent_deployment)

        # ========================================
        # DynamoDB Table (Shared with V1/V2)
        # ========================================
        
        self.faq_table = dynamodb.Table.from_table_name(
            self, "FAQTableV3", table_name="quinstreet_FAQ"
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
            vpc = ec2.Vpc.from_lookup(self, "VPCV3", vpc_id=vpc_id)
            subnets = [
                ec2.Subnet.from_subnet_id(self, f"SubnetV3{i}", subnet_id)
                for i, subnet_id in enumerate(subnet_ids)
            ]
            
            if vpc_config.get("security_group_ids"):
                lambda_security_group = ec2.SecurityGroup.from_security_group_id(
                    self, "LambdaSecurityGroupV3", vpc_config["security_group_ids"][0]
                )

        # ========================================
        # FAQ Lambda Function (Shared with V1/V2)
        # ========================================
        
        # Import existing FAQ Lambda from V1 stack (shared resource)
        faq_lambda = lambda_.Function.from_function_attributes(
            self,
            "FAQLambdaV3",
            function_arn=Fn.import_value("FAQLambdaArn"),
            same_environment=True
        )

        # ========================================
        # IAM Role for AgentCore Runtime V3
        # ========================================
        
        agentcore_role = iam.Role(
            self,
            "SupervisorAgentCoreRoleV3",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("bedrock.amazonaws.com"),
                iam.ServicePrincipal("bedrock-agentcore.amazonaws.com")
            ),
            description="Execution role for Supervisor AgentCore Runtime V3",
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
        
        # Grant AWS Marketplace permissions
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

        # Grant CloudWatch Logs permissions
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
        # Create Bedrock AgentCore Runtime V3
        # ========================================
        
        image_tag = source_hash
        
        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntimeV3",
            agent_runtime_name="quinstreet_supervisor_v3",
            role_arn=agentcore_role.role_arn,
            agent_runtime_artifact=bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    container_uri=f"{ecr_repository.repository_uri}:{image_tag}"
                )
            ),
            network_configuration=bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'
            ),
            protocol_configuration='HTTP',
            environment_variables={
                "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
                "LOG_LEVEL": "INFO",
                "IMAGE_VERSION": f"v{source_hash}",
                "PROMPT_VERSION": "v3",  # KEY: Use v3 fast enterprise prompts
                # Redshift configuration for QueryExec Agent
                "REDSHIFT_HOST": redshift_config.get("host", ""),
                "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
                "REDSHIFT_USER": redshift_config.get("user", ""),
                "REDSHIFT_PASSWORD": redshift_password,  # Decoded password
                "REDSHIFT_DATABASE": redshift_config.get("database", ""),
            },
            description="Supervisor Agent Runtime V3 for Quinstreet data analytics (Fast Enterprise Prompts - Speed + Quality)"
        )
        
        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        supervisor_runtime.node.add_dependency(trigger_build)
        
        # ========================================
        # Outputs
        # ========================================
        
        CfnOutput(
            self,
            "AgentCoreRoleArnV3",
            value=agentcore_role.role_arn,
            description="IAM role for AgentCore Runtime V3",
            export_name="SupervisorAgentCoreRoleArnV3",
        )

        CfnOutput(
            self,
            "ECRImageUriV3",
            value=f"{ecr_repository.repository_uri}:latest",
            description="Docker image URI for AgentCore V3",
            export_name="SupervisorAgentECRImageUriV3",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeArnV3",
            value=supervisor_runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN V3",
            export_name="SupervisorAgentRuntimeArnV3",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeIdV3",
            value=supervisor_runtime.attr_agent_runtime_id,
            description="AgentCore Runtime ID V3",
            export_name="SupervisorAgentRuntimeIdV3",
        )

        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtimes/{supervisor_runtime.attr_agent_runtime_arn}/invocations?qualifier=DEFAULT"
        
        CfnOutput(
            self,
            "SupervisorEndpointV3",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent V3 using DEFAULT qualifier (POST requests here)",
            export_name="SupervisorAgentEndpointV3",
        )
