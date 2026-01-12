# VPC Testing and Verification

This folder contains documentation and verification information for the VPC configuration of Bedrock AgentCore Runtime.

## Overview

The Bedrock AgentCore Runtime is configured to run in **VPC mode**, allowing it to access resources within your VPC (such as Redshift) while maintaining secure connectivity to AWS services.

## Current Configuration

### ✅ Status: WORKING

**Connectivity Mode**: **Option 2 - Public Endpoint with VPC Access**

- AgentCore Runtime is deployed **IN the VPC** (VPC mode enabled)
- Accesses AWS services via **public endpoints through NAT Gateway**
- Secure via **HTTPS + IAM authentication**
- No VPC endpoints required (currently using public endpoints)

### Network Configuration

| Component | Value | Status |
|-----------|-------|--------|
| VPC ID | `vpc-0039ca92d8fdd101b` | ✅ Configured |
| Subnet 1 | `subnet-0f002ed2265303372` (us-west-2a) | ✅ Configured |
| Subnet 2 | `subnet-0d9f933331a9dcd9c` (us-west-2b) | ✅ Configured |
| Security Group | `sg-02dd09502ef8179cd` | ✅ Created |
| NAT Gateway | `nat-0a3da4b62968e9a5a` | ✅ Exists |
| VPC Endpoints | 0 AWS service endpoints | ❌ None exist |

### Traffic Flow

```
AgentCore Runtime (Private Subnet in VPC)
  ↓
Route Table (0.0.0.0/0 → NAT Gateway)
  ↓
NAT Gateway (nat-0a3da4b62968e9a5a)
  ↓
Internet Gateway
  ↓
Public AWS Service Endpoints
  - bedrock-agentcore.us-west-2.amazonaws.com
  - lambda.us-west-2.amazonaws.com
  - bedrock.us-west-2.amazonaws.com
  - dynamodb.us-west-2.amazonaws.com
  - s3.us-west-2.amazonaws.com
  - etc.
```

## Connectivity Options

### Option 1: Interface VPC Endpoint (NOT CURRENTLY USED)

**What it is**: Private connectivity via AWS PrivateLink

**Requirements**:
- 11 Interface VPC Endpoints (AWS PrivateLink)
- Private connectivity (no internet)
- Lower latency

**Status**: ❌ **Not implemented** (0 endpoints exist)

**To implement**: Requires VPC owner to create endpoints (shared VPC limitation)

**Cost**: ~$160/month (11 endpoints × 2 AZs × ~$7/month per endpoint)

### Option 2: Public Endpoint with VPC Access ✅ CURRENT

**What it is**: AgentCore in VPC accessing AWS services via public endpoints

**Requirements**:
- AgentCore Runtime in VPC (✅ Done)
- NAT Gateway for internet access (✅ Exists)
- Public AWS service endpoints (✅ Available)

**Status**: ✅ **Currently using this**

**Security**: HTTPS + IAM authentication ✅

**Cost**: No endpoint charges (only standard AWS service costs)

## VPC Endpoints Status

### Existing Endpoints

**Total Found**: 1 endpoint (custom service, not usable by AgentCore)

| Endpoint ID | Service Name | Type | Status |
|------------|--------------|------|--------|
| `vpce-05eaf2d0811fcbd7d` | `com.amazonaws.vpce.us-west-2.vpce-svc-03a163161fef86c2d` | Interface | Available |

**Note**: This is a **custom VPC endpoint service**, not an AWS service endpoint.

### Required AWS Service Endpoints

**Status**: ❌ **ALL MISSING** (0 of 11 exist)

1. `com.amazonaws.us-west-2.bedrock-agentcore` - AgentCore Runtime
2. `com.amazonaws.us-west-2.bedrock-agentcore.gateway` - AgentCore Gateway
3. `com.amazonaws.us-west-2.lambda` - Lambda invocations
4. `com.amazonaws.us-west-2.bedrock` - Model invocations
5. `com.amazonaws.us-west-2.bedrock-runtime` - Runtime API
6. `com.amazonaws.us-west-2.logs` - CloudWatch Logs
7. `com.amazonaws.us-west-2.dynamodb` - DynamoDB
8. `com.amazonaws.us-west-2.s3` - S3 (for ECR docker layers)
9. `com.amazonaws.us-west-2.ecr.api` - ECR API
10. `com.amazonaws.us-west-2.ecr.dkr` - ECR Docker registry
11. `com.amazonaws.us-west-2.xray` - X-Ray tracing

## Verification

### Check VPC Configuration

**AgentCore Runtime Network Configuration**:
```bash
aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntimeV2 \
  --region us-west-2 \
  --query 'Stacks[0].Outputs[?OutputKey==`AgentCoreSecurityGroupId`]'
```

**Expected Output**:
- Security Group ID: `sg-02dd09502ef8179cd`

### Check Network Interfaces (ENIs)

**Check for ENIs with AgentCore Security Group**:
```bash
aws ec2 describe-network-interfaces \
  --filters "Name=group-id,Values=sg-02dd09502ef8179cd" \
  --region us-west-2 \
  --query 'NetworkInterfaces[*].{
    NetworkInterfaceId:NetworkInterfaceId,
    SubnetId:SubnetId,
    PrivateIpAddress:PrivateIpAddress,
    Status:Status
  }' \
  --output table
```

**Expected**: 2 ENIs (one in each subnet)

### Check VPC Endpoints

**List all VPC endpoints in the VPC**:
```bash
aws ec2 describe-vpc-endpoints \
  --filters "Name=vpc-id,Values=vpc-0039ca92d8fdd101b" \
  --region us-west-2 \
  --query 'VpcEndpoints[*].{
    VpcEndpointId:VpcEndpointId,
    ServiceName:ServiceName,
    VpcEndpointType:VpcEndpointType,
    State:State
  }' \
  --output table
```

**Expected**: 0 AWS service endpoints (only 1 custom endpoint exists)

### Check NAT Gateway

**Verify NAT Gateway exists**:
```bash
aws ec2 describe-nat-gateways \
  --filter "Name=vpc-id,Values=vpc-0039ca92d8fdd101b" \
  --region us-west-2 \
  --query 'NatGateways[?State==`available`].{
    NatGatewayId:NatGatewayId,
    SubnetId:SubnetId,
    State:State
  }' \
  --output table
```

**Expected**: NAT Gateway `nat-0a3da4b62968e9a5a` exists and is available

### Check Route Tables

**Verify route to NAT Gateway**:
```bash
aws ec2 describe-route-tables \
  --filters "Name=vpc-id,Values=vpc-0039ca92d8fdd101b" \
  --region us-west-2 \
  --query 'RouteTables[*].{
    RouteTableId:RouteTableId,
    SubnetId:Associations[0].SubnetId,
    Routes:Routes[?DestinationCidrBlock==`0.0.0.0/0`]
  }' \
  --output json
```

**Expected**: Route `0.0.0.0/0` → NAT Gateway in route table

## Shared VPC Limitation

### Issue

**Shared VPC**: Your account is a **consumer account** in a shared VPC.

**Limitation**: Consumer accounts **cannot create VPC endpoints** without permissions from the VPC owner.

**Error**: `"This operation does not support shared VPCs."`

### Solution

**Current Approach**: Using public endpoints via NAT Gateway (working ✅)

**Alternative**: Request VPC owner to create required endpoints (optional)

## AWS Console Verification

### Check AgentCore Runtime Configuration

1. **Open Bedrock AgentCore Console**: https://console.aws.amazon.com/bedrock-agentcore/
2. **Region**: `us-west-2`
3. **Navigate**: Runtime → `quinstreet_supervisor_v2` → Version `108`
4. **Check Network Configuration**:
   - Security: Should show **"VPC"** (not "Public")
   - VPC config: `vpc-0039ca92d8fdd101b`
   - Subnets: `subnet-0f002ed2265303372`, `subnet-0d9f933331a9dcd9c`
   - Security groups: `sg-02dd09502ef8179cd`

### Check Network Interfaces (ENIs)

1. **Open EC2 Console**: https://console.aws.amazon.com/ec2/
2. **Region**: `us-west-2`
3. **Navigate**: Network & Security → **Network Interfaces**
4. **Filter by**:
   - VPC: `vpc-0039ca92d8fdd101b`
   - OR Security Group: `sg-02dd09502ef8179cd`
5. **Look for**: ENIs with AgentCore security group

### Check VPC Endpoints

1. **Open VPC Console**: https://console.aws.amazon.com/vpc/
2. **Region**: `us-west-2`
3. **Navigate**: PrivateLink and Lattice → **Endpoints**
4. **Filter by**: VPC `vpc-0039ca92d8fdd101b`
5. **Expected**: 0 AWS service endpoints (only 1 custom endpoint)

## Stack Configuration

### VPC Endpoints Stack

**Location**: `cdk/stacks/vpc_endpoints_stack_v2.py`

**Status**: ❌ **DISABLED** in `cdk/app_v2.py`

**Reason**: Shared VPC limitation (consumer accounts cannot create endpoints)

**To enable** (if you get permissions):
1. Uncomment lines 39-44 in `cdk/app_v2.py`
2. Comment out line 45: `vpc_endpoints_stack_v2 = None`
3. Deploy: `cdk deploy --all`

### Runtime Stack

**Location**: `cdk/stacks/runtime_stack_v2.py`

**Status**: ✅ **CONFIGURED**

**Network Mode**: `VPC`

**Configuration**:
```json
{
  "NetworkMode": "VPC",
  "NetworkModeConfig": {
    "SecurityGroups": ["sg-02dd09502ef8179cd"],
    "Subnets": [
      "subnet-0f002ed2265303372",
      "subnet-0d9f933331a9dcd9c"
    ]
  }
}
```

## Next Steps

### Current Setup (No Action Required) ✅

The current configuration is **working correctly**:
- ✅ AgentCore Runtime is in VPC mode
- ✅ Accessing AWS services via public endpoints through NAT Gateway
- ✅ Secure via HTTPS + IAM
- ✅ No additional cost for endpoints

### Optional: Request VPC Endpoints (If Desired)

If you want private connectivity (Option 1):

1. **Contact VPC Owner**
2. **Request creation of 11 Interface VPC Endpoints**:
   - See "Required AWS Service Endpoints" section above
3. **Provide**:
   - Subnet IDs: `subnet-0f002ed2265303372`, `subnet-0d9f933331a9dcd9c`
   - Security Group ID: `sg-02dd09502ef8179cd` (for endpoint security groups)
   - Region: `us-west-2`
4. **Benefits**:
   - Private connectivity (no internet)
   - Lower latency
   - Enhanced security
5. **Cost**: ~$160/month (11 endpoints × 2 AZs)

## Troubleshooting

### ENIs Not Found

**Issue**: No ENIs found with AgentCore security group

**Solutions**:
1. Wait 2-5 minutes (ENIs created when runtime is used)
2. Check CloudWatch Logs for errors
3. Verify runtime is actually invoked

### Connectivity Issues

**Issue**: AgentCore Runtime cannot access AWS services

**Check**:
1. NAT Gateway exists and is available
2. Route table routes `0.0.0.0/0` to NAT Gateway
3. Security group allows outbound traffic
4. Internet Gateway is attached to VPC

### VPC Endpoint Creation Failed

**Issue**: `"This operation does not support shared VPCs"`

**Reason**: Consumer accounts cannot create VPC endpoints in shared VPCs

**Solution**: Use public endpoints via NAT Gateway (current setup) ✅

## Summary

| Aspect | Status | Details |
|--------|--------|---------|
| **AgentCore Runtime** | ✅ Configured | VPC mode enabled |
| **Network Mode** | ✅ VPC | Runtime in private subnets |
| **Connectivity** | ✅ Working | Via NAT Gateway (Option 2) |
| **VPC Endpoints** | ❌ None | 0 AWS service endpoints |
| **Security** | ✅ Secure | HTTPS + IAM |
| **Cost** | ✅ No extra cost | No endpoint charges |
| **Overall** | ✅ **WORKING** | No changes needed |

## References

- [AWS Bedrock AgentCore VPC Documentation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/vpc.html)
- [AWS PrivateLink Documentation](https://docs.aws.amazon.com/vpc/latest/privatelink/)
- [Shared VPC Documentation](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-sharing.html)

## Support

For questions or issues:
1. Check CloudWatch Logs: `/aws/bedrock-agentcore/runtimes/*`
2. Verify VPC configuration using commands above
3. Check AWS Console for runtime status

---

**Last Updated**: Verification completed  
**Status**: ✅ **All systems verified and working**
