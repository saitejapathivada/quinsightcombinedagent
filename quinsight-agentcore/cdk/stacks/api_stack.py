"""
API Stack - Standalone REST APIs for Frontend

Creates:
1. API Gateway REST API for public endpoints
2. List Questions Lambda (GET /questions)
3. Azure AD JWT Authorizer Lambda (validates Azure AD tokens)
4. Future: More standalone APIs as needed

This stack is separate from Runtime stack to allow independent deployment.
"""

import json
from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    RemovalPolicy,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_logs as logs,
    aws_iam as iam,
)
from constructs import Construct


class QuinstreetAPIStack(Stack):
    """API Stack for standalone REST APIs (separate from AgentCore Runtime)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        faq_table_name: str,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # Load Azure AD Configuration
        # ========================================
        config_path = Path(__file__).parent.parent.parent / "env" / "dev.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        azure_ad_config = config.get("azure_ad", {})
        azure_ad_enabled = azure_ad_config.get("enabled", False)
        azure_tenant_id = azure_ad_config.get("tenant_id", "")
        azure_client_id = azure_ad_config.get("client_id", "")

        # Import DynamoDB table from Runtime stack by name
        faq_table = dynamodb.Table.from_table_name(
            self,
            "ImportedFAQTable",
            table_name=faq_table_name
        )

        # ========================================
        # Role Mapping DynamoDB Table
        # ========================================
        # Table to store mappings between Business Unit roles and Azure AD groups
        role_mapping_table = dynamodb.Table(
            self,
            "RoleMappingTable",
            table_name="quinstreet_role_mappings",
            partition_key=dynamodb.Attribute(
                name="role_name",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.RETAIN,  # Keep data on stack deletion
            point_in_time_recovery=True,
        )

        # Use version-specific names if construct_id contains "V2" or "V4"
        is_v2 = "V2" in construct_id
        is_v4 = "V4" in construct_id
        if is_v2:
            api_name = "Quinstreet Analytics API V2"
            lambda_name = "quinstreet-list-questions-v2"
            api_endpoint_export = "QuinstreetAPIEndpointV2"
            questions_endpoint_export = "QuestionsEndpointV2"
        elif is_v4:
            api_name = "Quinstreet Analytics API V4"
            lambda_name = "quinstreet-list-questions-v4"
            api_endpoint_export = "QuinstreetAPIEndpointV4"
            questions_endpoint_export = "QuestionsEndpointV4"
        else:
            api_name = "Quinstreet Analytics API"
            lambda_name = "quinstreet-list-questions"
            api_endpoint_export = "QuinstreetAPIEndpoint"
            questions_endpoint_export = "QuestionsEndpoint"

        # ========================================
        # API Gateway REST API
        # ========================================
        api = apigw.RestApi(
            self,
            "QuinstreetAPI",
            rest_api_name=api_name,
            description="REST API for Quinstreet Analytics Platform frontend",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                tracing_enabled=True,
                metrics_enabled=True,
                throttling_rate_limit=100,
                throttling_burst_limit=200,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key"],
                max_age=Duration.days(1),
            ),
        )

        # ========================================
        # List Questions Lambda
        # ========================================
        # No JWT validation needed here - API Gateway authorizer handles it
        list_questions_lambda = lambda_.Function(
            self,
            "ListQuestionsLambda",
            function_name=lambda_name,
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md", "faq_redshift_handler.py", "azure_ad_authorizer.py"]
            ),
            handler="list_questions_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "FAQ_TABLE_NAME": faq_table.table_name,
                "ROLE_MAPPING_TABLE_NAME": role_mapping_table.table_name,
                "ROLE_MAPPING_CACHE_TTL": "300",  # 5 minutes cache TTL
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant DynamoDB read permissions
        faq_table.grant_read_data(list_questions_lambda)
        role_mapping_table.grant_read_data(list_questions_lambda)

        # ========================================
        # Azure AD JWT Authorizer Lambda (if enabled)
        # ========================================
        authorizer = None
        
        if azure_ad_enabled and azure_tenant_id and azure_client_id:
            # Build Azure AD discovery URL
            azure_discovery_url = f"https://login.microsoftonline.com/{azure_tenant_id}/.well-known/openid-configuration"
            azure_api_audience = f"api://{azure_client_id}"
            
            # Import required modules for bundling
            import shutil
            import subprocess
            import sys
            
            # ========================================
            # Lambda Layer for PyJWT (shared dependency)
            # ========================================
            authorizer_layer = None
            layer_bundle_dir = Path(__file__).parent / "cdk.out" / "authorizer-layer-bundle"
            
            try:
                layer_python_dir = layer_bundle_dir / "python"
                
                # Clean and create layer directory
                if layer_bundle_dir.exists():
                    shutil.rmtree(layer_bundle_dir)
                layer_bundle_dir.mkdir(parents=True, exist_ok=True)
                layer_python_dir.mkdir(parents=True, exist_ok=True)
                
                # Use Docker to install PyJWT with correct architecture (Linux ARM64)
                docker_image = "public.ecr.aws/lambda/python:3.12-arm64"
                
                print(f"[PyJWT Layer] Installing PyJWT using Docker image: {docker_image}")
                
                # Create temporary requirements file
                temp_requirements = layer_bundle_dir / "requirements_temp.txt"
                with open(temp_requirements, 'w') as f:
                    f.write("PyJWT[crypto]>=2.8.0\n")
                
                # Install using Docker to get Linux ARM64 binaries
                result = subprocess.run(
                    [
                        "docker", "run", "--rm",
                        "--entrypoint", "/bin/sh",  # Override Lambda entrypoint
                        "-v", f"{layer_bundle_dir.absolute()}:/var/task",
                        "-w", "/var/task",
                        docker_image,
                        "-c", "pip install -r requirements_temp.txt -t python --no-cache-dir"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                # Clean up temp file
                if temp_requirements.exists():
                    temp_requirements.unlink()
                
                if result.returncode == 0:
                    # Verify PyJWT was installed
                    jwt_path = layer_python_dir / "jwt"
                    if jwt_path.exists():
                        authorizer_layer = lambda_.LayerVersion(
                            self,
                            "PyJWTLayer",
                            code=lambda_.Code.from_asset(str(layer_bundle_dir)),
                            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
                            compatible_architectures=[lambda_.Architecture.ARM_64],
                            description="PyJWT library for Azure AD JWT validation"
                        )
                        print("[PyJWT Layer] ✓ Layer created successfully")
                    else:
                        raise Exception("PyJWT not found in layer after installation")
                else:
                    raise Exception(f"Docker install failed: {result.stderr}")
                    
            except FileNotFoundError:
                print("[PyJWT Layer] ⚠️  WARNING: Docker not found. Lambda Layer will not be created.")
                print("[PyJWT Layer] Please install Docker or the authorizer Lambda may fail at runtime.")
                authorizer_layer = None
            except subprocess.TimeoutExpired:
                print("[PyJWT Layer] ⚠️  WARNING: Docker install timed out. Lambda Layer will not be created.")
                authorizer_layer = None
            except Exception as e:
                print(f"[PyJWT Layer] ⚠️  WARNING: Failed to create Lambda layer: {e}")
                authorizer_layer = None
            
            # ========================================
            # Authorizer Lambda Function
            # ========================================
            authorizer_lambda_dir = Path(__file__).parent.parent.parent / "lambda"
            authorizer_source = authorizer_lambda_dir / "azure_ad_authorizer.py"
            
            # Create bundle directory for authorizer (just the code, no dependencies)
            authorizer_bundle_dir = Path(__file__).parent / "cdk.out" / "authorizer-lambda-bundle"
            
            # Clean and create bundle directory
            if authorizer_bundle_dir.exists():
                shutil.rmtree(authorizer_bundle_dir)
            authorizer_bundle_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy only the authorizer Lambda file (dependencies come from layer)
            shutil.copy2(authorizer_source, authorizer_bundle_dir / "azure_ad_authorizer.py")
            
            # Create Lambda function with layer
            layer_list = [authorizer_layer] if authorizer_layer else []
            
            authorizer_lambda = lambda_.Function(
                self,
                "AzureADAuthorizer",
                function_name=f"{lambda_name}-authorizer",
                runtime=lambda_.Runtime.PYTHON_3_12,
                architecture=lambda_.Architecture.ARM_64,
                handler="azure_ad_authorizer.lambda_handler",
                code=lambda_.Code.from_asset(str(authorizer_bundle_dir)),
                layers=layer_list,  # Use Lambda layer for PyJWT
                timeout=Duration.seconds(10),
                memory_size=256,
                environment={
                    "AZURE_DISCOVERY_URL": azure_discovery_url,
                    "AZURE_ALLOWED_AUDIENCES": json.dumps([azure_client_id, azure_api_audience])
                },
                log_retention=logs.RetentionDays.ONE_WEEK,
            )
            
            # Create API Gateway Token authorizer
            # This validates the token BEFORE the request reaches list_questions_lambda
            authorizer = apigw.TokenAuthorizer(
                self,
                "AzureADTokenAuthorizer",
                handler=authorizer_lambda,
                identity_source="method.request.header.Authorization",
                results_cache_ttl=Duration.minutes(5),
            )

        # ========================================
        # API Gateway Integration
        # ========================================
        # GET /questions endpoint
        questions_resource = api.root.add_resource("questions")
        
        # Lambda integration with proxy mode (handles all responses automatically)
        questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True,  # Proxy mode - no integration_responses needed
        )

        # Method options - only add authorizer if enabled
        method_options = {}
        if authorizer:
            method_options["authorizer"] = authorizer
        
        questions_resource.add_method(
            "GET",
            questions_integration,
            **method_options
        )

        # OPTIONS for CORS preflight is automatically handled by default_cors_preflight_options above
        # No need to manually add OPTIONS method

        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "APIEndpoint",
            value=api.url,
            description="API Gateway endpoint URL",
            export_name=api_endpoint_export,
        )

        CfnOutput(
            self,
            "QuestionsEndpoint",
            value=f"{api.url}questions",
            description="Questions list endpoint: GET /questions",
            export_name=questions_endpoint_export,
        )

