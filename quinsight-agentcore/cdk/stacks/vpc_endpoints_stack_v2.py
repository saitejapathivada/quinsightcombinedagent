"""
VPC Endpoints Stack V2 - AWS PrivateLink Interface VPC Endpoints for AgentCore

Creates AWS PrivateLink interface VPC endpoints to enable private connectivity
between Bedrock AgentCore Runtime and AWS services without internet access.

This stack creates Interface VPC Endpoints (AWS PrivateLink) for:
   - bedrock-agentcore (AgentCore Runtime service)
   - bedrock-agentcore.gateway (AgentCore Gateway)
   - lambda (Lambda invocations)
   - bedrock (Bedrock model invocations)
   - bedrock-runtime (Bedrock Runtime API)
   - logs (CloudWatch Logs)
   - dynamodb (DynamoDB - Interface endpoint for shared VPCs)
   - s3 (S3 - Interface endpoint for shared VPCs, required for ECR)
   - xray (X-Ray tracing)
   - ecr.api (ECR API)
   - ecr.dkr (ECR Docker registry)

Note: Gateway VPC endpoints (free) cannot be created in shared VPCs by consumer accounts.
If Gateway endpoints exist (created by VPC owner), they will be used automatically.
Interface endpoints work in shared VPCs but incur hourly charges.

All endpoints are configured with private DNS enabled to allow automatic
DNS resolution to private IPs.
"""

import json
from pathlib import Path
from aws_cdk import (
    Stack,
    CfnOutput,
    aws_ec2 as ec2,
)
from constructs import Construct


class VpcEndpointsStackV2(Stack):
    """VPC Endpoints stack V2 for AgentCore Runtime private connectivity."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # Load VPC Configuration from env/dev.json
        # ========================================
        config_path = Path(__file__).parent.parent.parent / "env" / "dev.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        vpc_config = config.get("vpc", {})
        vpc_id = vpc_config.get("vpc_id")
        subnet_ids = vpc_config.get("subnet_ids", [])
        
        if not vpc_id or not subnet_ids:
            raise ValueError(
                "VPC configuration not found in env/dev.json. "
                "Please provide vpc_id and subnet_ids in the vpc section."
            )
        
        # Import existing VPC
        vpc = ec2.Vpc.from_lookup(
            self,
            "AgentCoreVPC",
            vpc_id=vpc_id,
        )
        
        # Import existing subnets
        # Note: When importing existing subnets, CDK cannot access route table information.
        # The warnings about "No routeTableId" are expected and harmless - they don't affect functionality.
        # Gateway endpoints would automatically update route tables, but we're using Interface endpoints
        # for shared VPC compatibility.
        subnets = [
            ec2.Subnet.from_subnet_id(self, f"Subnet{i}", subnet_id)
            for i, subnet_id in enumerate(subnet_ids)
        ]
        
        # ========================================
        # Security Group for VPC Endpoints
        # ========================================
        # This security group will be attached to all interface VPC endpoints
        # It allows inbound HTTPS (443) from resources that need to access the endpoints
        vpc_endpoint_sg = ec2.SecurityGroup(
            self,
            "VPCEndpointSecurityGroup",
            vpc=vpc,
            description="Security group for AWS PrivateLink interface VPC endpoints used by AgentCore Runtime V2",
            allow_all_outbound=False,  # VPC endpoints don't need outbound rules
        )
        
        # Note: Ingress rules will be added by the runtime stack when AgentCore security group is created
        # The runtime stack imports this security group and adds ingress rules to allow
        # HTTPS (443) traffic from the AgentCore Runtime security group
        
        CfnOutput(
            self,
            "VPCEndpointSecurityGroupId",
            value=vpc_endpoint_sg.security_group_id,
            description="Security Group ID for VPC endpoints (to be referenced by runtime stack)",
            export_name="VPCEndpointSecurityGroupIdV2",
        )
        
        # ========================================
        # Gateway VPC Endpoints (FREE)
        # ========================================
        # NOTE: Gateway VPC endpoints cannot be created in shared VPCs by consumer accounts.
        # If this is a shared VPC, the VPC owner should have already created Gateway endpoints
        # for DynamoDB and S3. If they don't exist, contact the VPC owner to create them.
        # 
        # For shared VPCs, we use Interface endpoints instead (see below).
        # Gateway endpoints are preferred (free) but require VPC owner permissions.
        
        # ========================================
        # AWS PrivateLink Interface VPC Endpoints
        # ========================================
        # These endpoints create ENIs in your VPC subnets and enable private connectivity
        # Each endpoint is powered by AWS PrivateLink
        
        region = self.region
        
        # 1. Bedrock AgentCore Runtime service endpoint
        # Per AWS documentation: com.amazonaws.region.bedrock-agentcore
        bedrock_agentcore_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "BedrockAgentCoreEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.bedrock-agentcore"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,  # CRITICAL - enables private DNS resolution
        )
        
        CfnOutput(
            self,
            "BedrockAgentCoreEndpointId",
            value=bedrock_agentcore_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for Bedrock AgentCore Runtime service",
        )
        
        # 2. Bedrock AgentCore Gateway endpoint
        # Per AWS documentation: com.amazonaws.region.bedrock-agentcore.gateway
        bedrock_agentcore_gateway_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "BedrockAgentCoreGatewayEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.bedrock-agentcore.gateway"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "BedrockAgentCoreGatewayEndpointId",
            value=bedrock_agentcore_gateway_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for Bedrock AgentCore Gateway",
        )
        
        # 3. Lambda endpoint (for AgentCore to invoke Lambda functions)
        lambda_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "LambdaEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.lambda"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "LambdaEndpointId",
            value=lambda_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for Lambda service",
        )
        
        # 4. Bedrock endpoint (for model invocations)
        bedrock_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "BedrockEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.bedrock"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "BedrockEndpointId",
            value=bedrock_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for Bedrock service",
        )
        
        # 5. Bedrock Runtime endpoint (for runtime API)
        bedrock_runtime_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "BedrockRuntimeEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.bedrock-runtime"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "BedrockRuntimeEndpointId",
            value=bedrock_runtime_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for Bedrock Runtime service",
        )
        
        # 6. CloudWatch Logs endpoint (REQUIRED per AWS documentation line 615)
        logs_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "LogsEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.logs"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "LogsEndpointId",
            value=logs_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for CloudWatch Logs service",
        )
        
        # 7. DynamoDB Interface endpoint (required for shared VPCs)
        # Note: Gateway endpoints are preferred (free) but cannot be created in shared VPCs
        # by consumer accounts. Using Interface endpoint instead.
        dynamodb_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "DynamoDBEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.dynamodb"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "DynamoDBEndpointId",
            value=dynamodb_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for DynamoDB (Interface endpoint for shared VPC)",
        )
        
        # 8. S3 Interface endpoint (required for ECR docker layer storage in shared VPCs)
        # Per AWS Bedrock AgentCore Developer Guide line 613:
        # "Gateway endpoint for ECR docker layer storage: com.amazonaws.region.s3"
        # Note: Gateway endpoints are preferred (free) but cannot be created in shared VPCs.
        # Using Interface endpoint instead. If Gateway endpoint exists, it will be used automatically.
        s3_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "S3Endpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.s3"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "S3EndpointId",
            value=s3_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for S3 (required for ECR docker layer storage, Interface endpoint for shared VPC)",
        )
        
        # 9. X-Ray endpoint
        xray_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "XRayEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.xray"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "XRayEndpointId",
            value=xray_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for X-Ray service",
        )
        
        # 10. ECR API endpoint (REQUIRED per AWS documentation line 611)
        ecr_api_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "ECRApiEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.ecr.api"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "ECRApiEndpointId",
            value=ecr_api_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for ECR API service",
        )
        
        # 11. ECR Docker registry endpoint (REQUIRED per AWS documentation line 610)
        ecr_dkr_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "ECRDockerEndpoint",
            vpc=vpc,
            service=ec2.InterfaceVpcEndpointService(
                f"com.amazonaws.{region}.ecr.dkr"
            ),
            subnets=ec2.SubnetSelection(subnets=subnets),
            security_groups=[vpc_endpoint_sg],
            private_dns_enabled=True,
        )
        
        CfnOutput(
            self,
            "ECRDockerEndpointId",
            value=ecr_dkr_endpoint.vpc_endpoint_id,
            description="Interface VPC Endpoint ID for ECR Docker registry service",
        )
        
        # ========================================
        # Summary Output
        # ========================================
        CfnOutput(
            self,
            "VPCEndpointsCreated",
            value=f"Created {len(subnets)} interface endpoints across {len(subnets)} AZs for AgentCore Runtime V2",
            description="Summary of VPC endpoints created",
        )
