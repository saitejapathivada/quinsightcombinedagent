# Quinsight Frontend - Complete API Documentation v2.0

## Table of Contents
1. [Overview](#overview)
2. [Base URLs and Configuration](#base-urls-and-configuration)
3. [Authentication](#authentication)
4. [CORS Configuration](#cors-configuration)
5. [API Endpoints](#api-endpoints)
   - [Query Execution](#1-query-execution)
   - [FAQ Management](#2-faq-management)
   - [Session Management](#3-session-management)
   - [System Health](#4-system-health)
   - [System Metrics](#5-system-metrics)
   - [Infrastructure Spend](#6-infrastructure-spend)
   - [Query Management](#7-query-management)
   - [Pipeline Status (Optional)](#8-pipeline-status-optional)
6. [Dashboard Mode Usage](#dashboard-mode-usage)
7. [Conversation Mode Usage](#conversation-mode-usage)
8. [Data Models](#data-models)
9. [Error Handling](#error-handling)
10. [Implementation Hints](#implementation-hints)
11. [AWS Cloud Deployment](#aws-cloud-deployment)
12. [Examples](#examples)

---

## Overview

Quinsight Frontend communicates with the backend through REST APIs. The application has two modes:
- **Dashboard Mode**: Tabbed results interface with charts, KPIs, and insights
- **Conversation Mode**: Chat-style interface with sequential messages

Both modes use the same API endpoints but display results differently.

**Environment:** AWS Cloud (Production)

---

## Base URLs and Configuration

### Environment Variables
The frontend uses two base URLs:

1. **Main API Base URL** (`VITE_API_BASE_URL`)
   - Production: AWS API Gateway URL (to be configured)
   - Format: `https://{api-gateway-id}.execute-api.{region}.amazonaws.com/{stage}`
   - Example: `https://abc123xyz.execute-api.us-west-2.amazonaws.com/prod`
   - Used for: Most API endpoints

2. **FAQ Execution Base URL** (`VITE_FAQ_EXECUTION_BASE_URL`)
   - Production: AWS API Gateway URL (can be same as main API or separate)
   - Current: `https://486shrrn02.execute-api.us-west-2.amazonaws.com/dev`
   - Used for: FAQ query execution
   - Note: Can be same as main API base URL if all endpoints are on one Gateway

### API Timeouts
- Standard endpoints: **30 seconds**
- Health checks: **5 seconds**

### Headers
All requests include:
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

---

## Authentication

### Identity Provider: Active Directory (AD)

The application uses **Active Directory (AD)** as the Identity Provider (IDP) for authentication.

### Authentication Flow

**Note:** Specific AD integration details to be confirmed with backend team. Common approaches:

1. **OAuth 2.0 / OpenID Connect (OIDC)** with AD
2. **SAML 2.0** with AD
3. **AD FS** (Active Directory Federation Services)

### Expected Implementation

#### Option A: OAuth 2.0 / OIDC (Recommended)
```
1. User accesses frontend
2. Frontend redirects to AD login page
3. User authenticates with AD credentials
4. AD returns authorization code
5. Frontend exchanges code for access token
6. Frontend sends access token in API requests
```

**Request Headers:**
```
Authorization: Bearer <access-token>
```

**Token Format:**
- JWT (JSON Web Token)
- Contains user information (username, email, groups, etc.)
- Expires after set duration (e.g., 1 hour)

#### Option B: SAML 2.0
```
1. User accesses frontend
2. Frontend redirects to AD SAML endpoint
3. User authenticates with AD credentials
4. AD returns SAML assertion
5. Frontend sends SAML assertion to backend
6. Backend validates assertion and returns session token
```

**Request Headers:**
```
Authorization: Bearer <session-token>
X-SAML-Assertion: <saml-assertion>  // Optional
```

### Authentication Endpoints (To Be Confirmed)

#### 1. Login
**Endpoint:** `POST /api/auth/login`

**Request:**
```json
{
  "username": "user@domain.com",
  "password": "password"
}
```

**Response:**
```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refreshToken": "refresh-token-here",
  "expiresIn": 3600,
  "user": {
    "username": "user@domain.com",
    "email": "user@domain.com",
    "groups": ["group1", "group2"],
    "displayName": "User Name"
  }
}
```

#### 2. Refresh Token
**Endpoint:** `POST /api/auth/refresh`

**Request:**
```json
{
  "refreshToken": "refresh-token-here"
}
```

**Response:**
```json
{
  "success": true,
  "token": "new-access-token",
  "expiresIn": 3600
}
```

#### 3. Logout
**Endpoint:** `POST /api/auth/logout`

**Request:**
```json
{
  "token": "access-token"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

#### 4. Validate Token
**Endpoint:** `GET /api/auth/validate`

**Request Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "valid": true,
  "user": {
    "username": "user@domain.com",
    "email": "user@domain.com",
    "groups": ["group1", "group2"]
  }
}
```

### Authentication Implementation Hints

1. **Backend:**
   - Validate JWT tokens on each API request
   - Extract user information from token claims
   - Check user permissions/groups for authorization
   - Handle token expiration (return 401)
   - Support token refresh

2. **Frontend:**
   - Store access token in memory or secure storage
   - Send token in `Authorization` header
   - Handle 401 responses (redirect to login)
   - Refresh token before expiration
   - Clear token on logout

3. **AD Integration:**
   - Configure AD as identity provider
   - Set up OAuth 2.0 / OIDC application in AD
   - Configure redirect URIs
   - Set token expiration times
   - Map AD groups to application roles

4. **Security:**
   - Use HTTPS for all requests
   - Store tokens securely (not in localStorage if possible)
   - Implement token rotation
   - Validate token signature
   - Check token expiration

### Current Status
- **Authentication:** AD (details to be confirmed)
- **Implementation:** To be determined by backend team
- **Frontend:** Ready to accept tokens in `Authorization` header

---

## CORS Configuration

### CORS Requirements

**Note:** Specific CORS configuration to be confirmed with backend team.

### Expected CORS Headers

The backend should return the following CORS headers:

```
Access-Control-Allow-Origin: <frontend-url>
Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization
Access-Control-Allow-Credentials: true
Access-Control-Max-Age: 3600
```

### Frontend Origin
- **Production:** Frontend URL (to be configured)
- **Development:** `http://localhost:5173` (Vite default)
- **Format:** `https://{frontend-domain}.com`

### CORS Implementation Hints

1. **Backend (AWS API Gateway):**
   - Configure CORS in API Gateway
   - Set allowed origins (frontend URLs)
   - Set allowed methods (GET, POST, OPTIONS)
   - Set allowed headers (Content-Type, Authorization)
   - Enable credentials if using cookies
   - Handle preflight OPTIONS requests

2. **Example API Gateway CORS Configuration:**
   ```json
   {
     "Access-Control-Allow-Origin": "https://frontend-domain.com",
     "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
     "Access-Control-Allow-Headers": "Content-Type,Authorization",
     "Access-Control-Allow-Credentials": "true"
   }
   ```

3. **Lambda Function CORS:**
   ```python
   # Example Lambda response with CORS
   return {
       "statusCode": 200,
       "headers": {
           "Access-Control-Allow-Origin": "https://frontend-domain.com",
           "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
           "Access-Control-Allow-Headers": "Content-Type,Authorization",
           "Access-Control-Allow-Credentials": "true"
       },
       "body": json.dumps(response_data)
   }
   ```

4. **Testing:**
   - Test CORS in browser console
   - Verify preflight OPTIONS requests
   - Check for CORS errors in browser
   - Test with different origins

### Current Status
- **CORS:** Configuration to be determined
- **Implementation:** Backend team to configure
- **Frontend:** Ready to work with CORS-enabled backend

---

## Rate Limiting

**Status:** **No rate limiting implemented**

- No rate limits on API requests
- Backend can handle unlimited requests
- Consider implementing rate limiting in future if needed

---

## API Endpoints

### 1. Query Execution

#### 1.1 Execute Natural Language Query
Execute a natural language query and return SQL, results, visualizations, and insights.

**Endpoint:** `POST /api/query/execute`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:**
```json
{
  "query": "What are the top 5 clients by revenue?",
  "sessionId": "optional-session-id"
}
```

**Request Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| query | string | Yes | Natural language query |
| sessionId | string | No | Session ID for tracking |

**Response:**
```json
{
  "success": true,
  "data": {
    "sqlQuery": "SELECT client, SUM(revenue) as total_revenue FROM sales GROUP BY client ORDER BY total_revenue DESC LIMIT 5",
    "tableData": [
      { "client": "Client A", "total_revenue": 1250000 },
      { "client": "Client B", "total_revenue": 980000 }
    ],
    "summary": {},
    "visualization": {
      "status": "complete",
      "kpis": [
        {
          "label": "Total Revenue",
          "value": "$2.23M",
          "icon": "dollar-sign",
          "trend": "+5.2%"
        }
      ],
      "data": {
        "columns": ["client", "total_revenue"],
        "rows": [
          ["Client A", 1250000],
          ["Client B", 980000]
        ]
      },
      "visualization": {
        "type": "bar",
        "title": "Top 5 Clients by Revenue",
        "chart_data": {
          "labels": ["Client A", "Client B", "Client C", "Client D", "Client E"],
          "datasets": [
            {
              "label": "Revenue",
              "data": [1250000, 980000, 750000, 620000, 450000],
              "backgroundColor": "#3B82F6",
              "borderColor": "#2563EB"
            }
          ]
        },
        "config": {},
        "alternative_views": [
          {
            "type": "pie",
            "description": "View as pie chart"
          }
        ]
      },
      "insights": {
        "key_findings": [
          "Client A represents 28% of total revenue",
          "Top 3 clients account for 65% of revenue"
        ],
        "recommendations": [
          {
            "category": "Revenue",
            "text": "Focus on expanding relationships with top 3 clients",
            "color": "green"
          }
        ]
      },
      "metadata": {
        "row_count": 5,
        "column_count": 2,
        "columns": ["client", "total_revenue"],
        "chart_reasoning": "Bar chart chosen to compare revenue across clients",
        "source": "redshift"
      }
    },
    "insights": [
      "Client A represents 28% of total revenue",
      "Top 3 clients account for 65% of revenue"
    ]
  },
  "metadata": {
    "executionTime": 2.3,
    "tokensUsed": 1250,
    "cost": 0.025
  }
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Request success status |
| data.sqlQuery | string | Generated SQL query |
| data.tableData | array | Raw query results |
| data.visualization | object | Visualization data (optional) |
| data.visualization.kpis | array | Key performance indicators |
| data.visualization.visualization | object | Chart configuration |
| data.visualization.insights | object | Key findings and recommendations |
| data.insights | array | Array of insight strings |
| metadata.executionTime | number | Query execution time in seconds |
| metadata.tokensUsed | number | Tokens used for AI processing |
| metadata.cost | number | Estimated cost |

**HTTP Status Codes:**
- `200`: Success
- `400`: Bad Request (invalid query)
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Dashboard Mode: Used when user types a query in the input bar
- Conversation Mode: Used when user sends a message in conversation view

**Implementation Hints:**
1. Use AWS Bedrock to convert natural language to SQL
2. Execute SQL against Amazon Redshift
3. Generate visualizations using result data
4. Use LLM to generate insights and recommendations
5. Return formatted response matching the structure above
6. Validate user permissions (if authentication is enabled)
7. Log queries for audit purposes

---

### 2. FAQ Management

#### 2.1 Get FAQ Questions
Retrieve list of FAQ questions from DynamoDB.

**Endpoint:** `GET /api/queries/faq`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**Response:**
```json
{
  "queries": [
    {
      "id": "1",
      "question": "What are the top 5 clients by revenue?"
    },
    {
      "id": "2",
      "question": "Show me revenue trends for the last 3 months"
    }
  ]
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| queries | array | Array of FAQ questions |
| queries[].id | string | Unique question ID (used for execution) |
| queries[].question | string | Question text |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called on app load
- Populates FAQ sidebar section
- Questions are sorted by ID (numeric if possible)

**Implementation Hints:**
1. Store FAQ questions in DynamoDB
2. Return all questions sorted by ID
3. IDs should be sequential for proper sorting
4. Cache results for performance (TTL: 5 minutes)
5. Validate user permissions if needed

---

#### 2.2 Execute FAQ Query by ID
Execute a pre-defined FAQ question by ID.

**Endpoint:** `GET /faq/:questionId`

**Note:** This endpoint uses a different base URL (`FAQ_EXECUTION_BASE_URL`)

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**URL Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| questionId | string | Yes | FAQ question ID (e.g., "1", "2", "8") |

**Response:**
```json
{
  "query": "SELECT client, SUM(revenue) as total_revenue FROM sales GROUP BY client ORDER BY total_revenue DESC LIMIT 5",
  "result": [
    { "client": "Client A", "total_revenue": 1250000 },
    { "client": "Client B", "total_revenue": 980000 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      {
        "label": "Total Revenue",
        "value": "$2.23M",
        "icon": "dollar-sign",
        "trend": "+5.2%"
      }
    ],
    "data": {
      "columns": ["client", "total_revenue"],
      "rows": [
        ["Client A", 1250000],
        ["Client B", 980000]
      ]
    },
    "visualization": {
      "type": "bar",
      "title": "Top 5 Clients by Revenue",
      "chart_data": {
        "labels": ["Client A", "Client B"],
        "datasets": [
          {
            "label": "Revenue",
            "data": [1250000, 980000],
            "backgroundColor": "#3B82F6"
          }
        ]
      }
    },
    "insights": {
      "key_findings": [
        "Client A represents 28% of total revenue"
      ],
      "recommendations": [
        {
          "category": "Revenue",
          "text": "Focus on top clients",
          "color": "green"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["client", "total_revenue"],
      "chart_reasoning": "Bar chart for comparison",
      "question_id": "1",
      "source": "redshift"
    }
  }
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| query | string | SQL query executed |
| result | array | Query results |
| visualization | object | Visualization data (same structure as query execution) |

**HTTP Status Codes:**
- `200`: Success
- `400`: Bad Request (invalid questionId)
- `401`: Unauthorized (authentication required)
- `404`: Not Found (questionId not found)
- `500`: Internal Server Error

**Usage:**
- Called when user clicks FAQ question in sidebar
- Used in both Dashboard and Conversation modes
- Frontend shows pipeline animation (optional - can be skipped)

**Implementation Hints:**
1. Look up FAQ question by ID in DynamoDB
2. Execute the associated SQL query
3. Return results in same format as query execution endpoint
4. Cache results if possible for performance
5. Validate user permissions if needed

---

### 3. Session Management

#### 3.1 Create Session
Create a new user session for tracking queries and metrics.

**Endpoint:** `POST /api/session/create`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body (optional: can include user info if authentication is added)

**Response:**
```json
{
  "sessionId": "session-1234567890"
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| sessionId | string | Unique session identifier |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called before executing first query
- Session ID is used for tracking metrics and pipeline status
- Optional: Frontend continues with temp session ID if this fails

**Implementation Hints:**
1. Generate unique session ID (UUID recommended)
2. Store session in database/cache (DynamoDB or ElastiCache)
3. Associate session with user (if authentication is enabled)
4. Session can track: queries, tokens, costs, timestamps
5. Sessions can expire after inactivity (e.g., 30 minutes)
6. Return session ID immediately

---

#### 3.2 Get Session Metrics
Retrieve metrics for a specific session.

**Endpoint:** `GET /api/session/metrics/:sessionId`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**URL Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| sessionId | string | Yes | Session ID |

**Response:**
```json
{
  "questionsAsked": 5,
  "inputTokens": 1250,
  "outputTokens": 3200,
  "cost": {
    "bedrock": 0.015,
    "llm": 0.008,
    "redshift": 0.002,
    "infrastructure": 0.001,
    "total": 0.026
  }
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| questionsAsked | number | Number of queries in session |
| inputTokens | number | Total input tokens used |
| outputTokens | number | Total output tokens used |
| cost.bedrock | number | AWS Bedrock cost |
| cost.llm | number | LLM processing cost |
| cost.redshift | number | Redshift query cost |
| cost.infrastructure | number | Infrastructure cost |
| cost.total | number | Total cost |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `404`: Not Found (sessionId not found)
- `500`: Internal Server Error

**Usage:**
- Called when session ID is available
- Updates right sidebar with session statistics
- Refreshed when new queries are executed

**Implementation Hints:**
1. Track all queries for a session
2. Aggregate token usage and costs
3. Calculate costs based on AWS pricing
4. Return real-time metrics
5. Validate user has access to session (if authentication is enabled)
6. Cache metrics for performance (TTL: 30 seconds)

---

### 4. System Health

#### 4.1 Get System Health
Check health status of backend services.

**Endpoint:** `GET /api/health`

**Request Headers:**
```
Content-Type: application/json
```

**Note:** Health check endpoint typically does not require authentication

**Request:** No body

**Response:**
```json
{
  "status": "healthy",
  "services": {
    "bedrock": true,
    "redshift": true,
    "llm": true
  },
  "message": "All services operational"
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| status | string | Overall status: "healthy", "degraded", "down" |
| services.bedrock | boolean | AWS Bedrock availability |
| services.redshift | boolean | Amazon Redshift availability |
| services.llm | boolean | LLM service availability |
| message | string | Optional status message |

**Status Values:**
- `healthy`: All services operational
- `degraded`: Some services have issues
- `down`: Critical services unavailable

**HTTP Status Codes:**
- `200`: Success (healthy or degraded)
- `503`: Service Unavailable (down)
- `500`: Internal Server Error

**Usage:**
- Called on app load (optional)
- Can be used for health checks
- Frontend handles errors gracefully if this fails

**Implementation Hints:**
1. Check AWS Bedrock service status
2. Check Redshift cluster connectivity
3. Check LLM service availability
4. Return aggregated status
5. Use CloudWatch for service status
6. Cache health status (TTL: 1 minute)

---

### 5. System Metrics

#### 5.1 Get System Metrics
Retrieve detailed system and database metrics.

**Endpoint:** `GET /api/system/metrics`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**Response:**
```json
{
  "system": [
    {
      "id": "bedrock_api_availability",
      "label": "Bedrock API availability",
      "value": "99.8%",
      "status": "healthy",
      "description": "AWS Bedrock API uptime percentage"
    },
    {
      "id": "active_users",
      "label": "Active Users",
      "value": "127 users",
      "status": "healthy",
      "description": "Number of active users"
    },
    {
      "id": "model_invocations",
      "label": "Model Invocations",
      "value": "2.4K/hr",
      "status": "healthy",
      "description": "Model invocations per hour"
    },
    {
      "id": "inference_latency",
      "label": "Inference Latency",
      "value": "1.8s",
      "status": "healthy",
      "description": "Average inference latency"
    },
    {
      "id": "token_usage",
      "label": "Token Usage",
      "value": "45K/100K per hour",
      "status": "healthy",
      "description": "Token usage per hour"
    },
    {
      "id": "guardrails_status",
      "label": "Guardrails Status",
      "value": "Active",
      "status": "healthy",
      "description": "Content guardrails status"
    },
    {
      "id": "foundation_models",
      "label": "Foundation Models Available",
      "value": "3/3: Claude 3, Titan, Jurassic",
      "status": "healthy",
      "description": "Available foundation models"
    }
  ],
  "database": [
    {
      "id": "cluster_health",
      "label": "Cluster Health",
      "value": "Available",
      "status": "healthy",
      "description": "Cluster availability status"
    },
    {
      "id": "active_queries",
      "label": "Active Queries",
      "value": "7 executing",
      "status": "healthy",
      "description": "Number of queries currently executing"
    },
    {
      "id": "long_running_queries",
      "label": "Long-Running Queries",
      "value": "1 query >5min",
      "status": "warning",
      "description": "Number of queries running longer than 5 minutes"
    },
    {
      "id": "query_queue",
      "label": "Query Queue",
      "value": "2 queued, Auto WLM",
      "status": "healthy",
      "description": "Number of queued queries and WLM configuration"
    },
    {
      "id": "storage_usage",
      "label": "Storage Usage",
      "value": "847GB/2TB, 42%",
      "status": "healthy",
      "description": "Current storage usage and percentage"
    },
    {
      "id": "compute_utilization",
      "label": "Compute Utilization",
      "value": "34% average CPU",
      "status": "healthy",
      "description": "Average CPU utilization across cluster nodes"
    },
    {
      "id": "connections",
      "label": "Connections",
      "value": "23/500 active",
      "status": "healthy",
      "description": "Active database connections vs maximum"
    },
    {
      "id": "query_performance",
      "label": "Query Performance",
      "value": "3.2s average",
      "status": "healthy",
      "description": "Average query execution time"
    }
  ]
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| system | array | AWS Bedrock metrics |
| system[].id | string | Metric identifier |
| system[].label | string | Display label |
| system[].value | string | Metric value (formatted) |
| system[].status | string | Status: "healthy", "degraded", "down" |
| system[].description | string | Metric description |
| database | array | Amazon Redshift metrics (same structure) |

**Status Values:**
- `healthy`: Normal operation
- `degraded`: Performance issues
- `down`: Critical issues

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called on app load
- Populates System Health Dashboard in sidebar
- Refreshed periodically (optional)

**Implementation Hints:**
1. **AWS Bedrock Metrics:**
   - Use CloudWatch metrics for API availability
   - Track active users from session data
   - Monitor model invocations from logs
   - Calculate inference latency from request times
   - Track token usage from API responses
   - Check guardrails configuration
   - List available foundation models

2. **Amazon Redshift Metrics:**
   - Query `stl_query` for active queries
   - Query `stv_recents` for recent queries
   - Check `stv_partitions` for storage usage
   - Query `stv_sessions` for connections
   - Use `stl_wlm_query` for queue information
   - Use CloudWatch for compute utilization
   - Calculate average query performance

3. **Formatting:**
   - Percentages: "99.8%"
   - Sizes: "847GB/2TB"
   - Counts: "7 executing", "23/500 active"
   - Time: "3.2s average"

4. **Performance:**
   - Cache metrics (TTL: 30-60 seconds)
   - Use CloudWatch for AWS metrics
   - Query Redshift system tables efficiently
   - Aggregate metrics in background

---

### 6. Infrastructure Spend

#### 6.1 Get Infrastructure Spend
Retrieve infrastructure spending data.

**Endpoint:** `GET /api/infrastructure/spend`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**Response:**
```json
{
  "last30Days": {
    "total": 1250.50,
    "dailyAvg": 41.68,
    "changePercent": 5.2,
    "breakdown": {
      "compute": 800.00,
      "storage": 300.50,
      "network": 150.00
    }
  },
  "sinceInception": {
    "total": 15000.00,
    "avgPerQuery": 0.25,
    "memberSince": "2024-01-15",
    "totalQueries": 60000,
    "mostExpensiveQuery": {
      "query": "SELECT * FROM large_table JOIN ...",
      "cost": 2.50
    }
  }
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| last30Days.total | number | Total spend in last 30 days |
| last30Days.dailyAvg | number | Average daily spend |
| last30Days.changePercent | number | Percentage change from previous period |
| last30Days.breakdown | object | Breakdown by category |
| sinceInception.total | number | Total spend since inception |
| sinceInception.avgPerQuery | number | Average cost per query |
| sinceInception.memberSince | string | Account creation date |
| sinceInception.totalQueries | number | Total queries executed |
| sinceInception.mostExpensiveQuery | object | Most expensive query (optional) |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called on app load
- Populates right sidebar with spending information
- Used for cost tracking and optimization

**Implementation Hints:**
1. Aggregate costs from AWS Cost Explorer API
2. Calculate daily averages and trends
3. Break down by service (compute, storage, network)
4. Track query costs from session metrics
5. Identify most expensive queries for optimization
6. Cache cost data (TTL: 1 hour)
7. Use AWS Cost Explorer for historical data

---

### 7. Query Management

#### 7.1 Save Query
Save a query for future use.

**Endpoint:** `POST /api/queries/save`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:**
```json
{
  "query": "What are the top 5 clients by revenue?"
}
```

**Request Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| query | string | Yes | Query text to save |

**Response:**
```json
{
  "success": true,
  "id": "query-1234567890"
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| success | boolean | Save operation success |
| id | string | Saved query ID (optional) |

**HTTP Status Codes:**
- `200`: Success
- `400`: Bad Request (invalid query)
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called when user clicks "Save" button in results
- Query is saved to backend and localStorage
- Appears in "Saved Queries" sidebar section

**Implementation Hints:**
1. Store queries in database (DynamoDB recommended)
2. Associate with user (if authentication is enabled)
3. Prevent duplicates
4. Return success status and optional ID
5. Validate query before saving
6. Limit number of saved queries per user

---

#### 7.2 Get Saved Queries
Retrieve list of saved queries.

**Endpoint:** `GET /api/queries/saved`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**Response:**
```json
{
  "queries": [
    "What are the top 5 clients by revenue?",
    "Show me revenue trends for the last 3 months",
    "Top 5 publishers by Media Margin$"
  ]
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| queries | array | Array of saved query strings |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called on app load
- Populates "Saved Queries" sidebar section
- User can click to re-execute saved queries

**Implementation Hints:**
1. Retrieve saved queries from database
2. Filter by user (if authentication is enabled)
3. Return array of query strings
4. Limit number of queries (e.g., 50 most recent)
5. Cache results (TTL: 5 minutes)
6. Sort by date (most recent first)

---

#### 7.3 Get Recent Queries
Retrieve list of recently executed queries.

**Endpoint:** `GET /api/queries/recent`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**Response:**
```json
{
  "queries": [
    "What are the top 5 clients by revenue?",
    "Show me revenue trends for the last 3 months",
    "Top 5 publishers by Media Margin$"
  ]
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| queries | array | Array of recent query strings |

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `500`: Internal Server Error

**Usage:**
- Called on app load
- Populates "Recent Queries" sidebar section
- User can click to re-execute recent queries

**Implementation Hints:**
1. Track all executed queries in database
2. Return most recent queries (e.g., last 20)
3. Filter by user (if authentication is enabled)
4. Exclude saved queries if needed (or include both)
5. Cache results (TTL: 5 minutes)
6. Sort by timestamp (most recent first)

---

### 8. Pipeline Status (Optional)

#### 8.1 Get Pipeline Status
Get execution pipeline status for a session (optional - currently not used).

**Endpoint:** `GET /api/query/pipeline/:sessionId`

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer <token>  // If authentication is enabled
```

**Request:** No body

**URL Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| sessionId | string | Yes | Session ID |

**Response:**
```json
{
  "steps": [
    {
      "id": "router",
      "label": "Router",
      "status": "completed",
      "message": "Question understood"
    },
    {
      "id": "guardrails",
      "label": "Guardrails",
      "status": "completed",
      "message": "Guardrails passed"
    },
    {
      "id": "metadata",
      "label": "Metadata",
      "status": "running",
      "message": "Finding schemas..."
    },
    {
      "id": "sql",
      "label": "SQL",
      "status": "pending"
    },
    {
      "id": "execution",
      "label": "Execution",
      "status": "pending"
    },
    {
      "id": "results",
      "label": "Results",
      "status": "pending"
    }
  ],
  "query": "What are the top 5 clients by revenue?",
  "sessionId": "session-1234567890"
}
```

**Response Fields:**
| Field | Type | Description |
|-------|------|-------------|
| steps | array | Pipeline execution steps |
| steps[].id | string | Step identifier |
| steps[].label | string | Step display label |
| steps[].status | string | Status: "pending", "running", "completed", "error" |
| steps[].message | string | Optional status message |
| query | string | Query being processed |
| sessionId | string | Session ID |

**Pipeline Steps:**
1. **Router**: Understand question intent
2. **Guardrails**: Apply data governance and security
3. **Metadata**: Find relevant data sources and schemas
4. **SQL**: Generate optimized SQL query
5. **Execution**: Execute query against data warehouse
6. **Results**: Process results and generate insights

**HTTP Status Codes:**
- `200`: Success
- `401`: Unauthorized (authentication required)
- `404`: Not Found (sessionId not found)
- `500`: Internal Server Error

**Usage:**
- Currently: Not used (frontend shows animation only)
- Optional: Can be implemented for real-time pipeline tracking
- Would require polling this endpoint during query execution

**Implementation Hints:**
1. Track pipeline steps in database/cache
2. Update step status as query progresses
3. Return current pipeline state
4. Frontend can poll this endpoint for updates
5. Steps should transition: pending → running → completed
6. Handle errors in pipeline steps
7. Store pipeline state in DynamoDB or ElastiCache

---

## Dashboard Mode Usage

### Overview
Dashboard mode displays results in a tabbed interface with:
- **Query Tab**: SQL query display
- **Data Tab**: Table view of results
- **Charts Tab**: Visualizations (bar, line, pie, etc.)
- **Insights Tab**: KPIs, key findings, and recommendations

### API Call Flow
1. **App Load:**
   - `GET /api/queries/faq`
   - `GET /api/queries/saved`
   - `GET /api/queries/recent`
   - `GET /api/system/metrics`
   - `GET /api/infrastructure/spend`

2. **User Types Query:**
   - `POST /api/session/create` (if no session)
   - `POST /api/query/execute`

3. **User Clicks FAQ:**
   - `GET /faq/:questionId`

4. **User Saves Query:**
   - `POST /api/queries/save`

5. **Session Metrics:**
   - `GET /api/session/metrics/:sessionId` (when session ID is available)

### Data Display
- **KPIs**: Displayed as cards in Insights tab
- **Charts**: Rendered using Recharts library
- **Table**: Displayed in Data tab with sorting/filtering
- **Insights**: Displayed as cards with recommendations

---

## Conversation Mode Usage

### Overview
Conversation mode displays results as chat messages:
- **User Message**: Query text
- **Pipeline Message**: Execution pipeline progress
- **Query Message**: SQL query display
- **Data Message**: Table view of results
- **Visualization Message**: Chart display
- **Insights Message**: Key findings and recommendations

### API Call Flow
1. **User Sends Message:**
   - `POST /api/session/create` (if no session)
   - `POST /api/query/execute`

2. **Results Displayed:**
   - Sequential messages in chat interface
   - Same API endpoints as Dashboard mode
   - Different UI presentation (chat-style)

### Data Display
- **Messages**: Displayed in chronological order
- **Charts**: Embedded in visualization messages
- **Table**: Embedded in data messages
- **Insights**: Displayed as cards in insights messages

---

## Data Models

### QueryRequest
```typescript
{
  query: string;
  sessionId?: string;
}
```

### QueryResponse
```typescript
{
  success: boolean;
  data: {
    sqlQuery: string;
    tableData: any[];
    summary: any;
    visualization?: VisualizationData;
    insights?: string[];
  };
  metadata?: {
    executionTime: number;
    tokensUsed: number;
    cost: number;
  };
  error?: string;
}
```

### VisualizationData
```typescript
{
  status: string;
  kpis?: Array<{
    label: string;
    value: string;
    icon: string;
    trend: string | null;
  }>;
  data?: {
    columns: string[];
    rows: any[];
  };
  visualization?: {
    type: string;
    title: string;
    chart_data: {
      labels: string[];
      datasets: Array<{
        label: string;
        data: number[];
        borderColor?: string;
        backgroundColor?: string;
        fill?: boolean;
        tension?: number;
        pointRadius?: number;
        pointHoverRadius?: number;
        pointBackgroundColor?: string;
        pointBorderColor?: string;
        pointBorderWidth?: number;
      }>;
    };
    config?: any;
    alternative_views?: Array<{
      type: string;
      description: string;
    }>;
  };
  insights?: {
    key_findings?: string[];
    recommendations?: Array<{
      category: string;
      text: string;
      color: string;
    }>;
  };
  metadata?: {
    row_count?: number;
    column_count?: number;
    columns?: string[];
    chart_reasoning?: string;
    question_id?: string;
    source?: string;
  };
}
```

### SessionMetrics
```typescript
{
  questionsAsked: number;
  inputTokens: number;
  outputTokens: number;
  cost: {
    bedrock: number;
    llm: number;
    redshift: number;
    infrastructure: number;
    total: number;
  };
}
```

### SystemMetrics
```typescript
{
  system: Array<{
    id: string;
    label: string;
    value: string;
    status: 'healthy' | 'degraded' | 'down';
    description: string;
  }>;
  database: Array<{
    id: string;
    label: string;
    value: string;
    status: 'healthy' | 'degraded' | 'down';
    description: string;
  }>;
}
```

### InfrastructureSpend
```typescript
{
  last30Days: {
    total: number;
    dailyAvg: number;
    changePercent: number;
    breakdown: {
      compute: number;
      storage: number;
      network: number;
    };
  };
  sinceInception: {
    total: number;
    avgPerQuery: number;
    memberSince: string;
    totalQueries: number;
    mostExpensiveQuery?: {
      query: string;
      cost: number;
    };
  };
}
```

---

## Error Handling

### Error Response Format
```json
{
  "error": "Error message describing what went wrong",
  "statusCode": 500
}
```

### HTTP Status Codes
| Code | Description |
|------|-------------|
| 200 | Success |
| 400 | Bad Request (invalid parameters) |
| 401 | Unauthorized (authentication required) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found (resource not found) |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

### Frontend Error Handling
- Frontend handles errors gracefully
- Shows error messages to users
- Continues operation when non-critical endpoints fail
- Returns empty arrays/null for optional endpoints
- Logs errors to console for debugging
- Handles 401 responses (redirect to login if authentication is enabled)

### Implementation Hints
1. Return appropriate HTTP status codes
2. Include descriptive error messages
3. Log errors server-side for debugging
4. Handle timeout errors (30 seconds)
5. Validate request parameters
6. Handle database connection errors
7. Handle AWS service errors gracefully
8. Return error details in development, generic messages in production
9. Implement retry logic for transient errors
10. Use CloudWatch for error tracking

---

## Implementation Hints

### 1. Query Execution
- Use AWS Bedrock for natural language to SQL conversion
- Validate SQL before execution
- Use parameterized queries to prevent SQL injection
- Cache frequent queries if possible
- Monitor query performance
- Set query timeouts
- Handle large result sets (pagination if needed)
- Use Redshift query optimization
- Implement query result caching

### 2. FAQ Management
- Store FAQ questions in DynamoDB
- Pre-generate SQL for FAQ questions
- Cache FAQ results for performance
- Update FAQs through admin interface
- Version FAQ questions if needed
- Use DynamoDB TTL for cache expiration

### 3. Session Management
- Generate unique session IDs (UUID)
- Store sessions in DynamoDB or ElastiCache
- Track session metrics in real-time
- Expire inactive sessions (TTL: 30 minutes)
- Clean up old session data
- Associate sessions with users (if authentication is enabled)

### 4. System Metrics
- Use CloudWatch for AWS metrics
- Query Redshift system tables for database metrics
- Cache metrics for performance (TTL: 30-60 seconds)
- Aggregate metrics in background
- Use CloudWatch dashboards for monitoring
- Set up CloudWatch alarms for critical metrics

### 5. Infrastructure Spend
- Use AWS Cost Explorer API
- Calculate costs from session metrics
- Cache cost data (TTL: 1 hour)
- Track costs by service
- Identify cost optimization opportunities
- Use AWS Budgets for cost alerts

### 6. Performance Optimization
- Cache frequently accessed data (ElastiCache)
- Use connection pooling for database
- Implement rate limiting (if needed in future)
- Monitor API performance (CloudWatch)
- Optimize database queries
- Use CDN for static assets
- Implement pagination for large result sets
- Use compression for API responses

### 7. Security
- Validate all input parameters
- Use parameterized queries
- Implement AD authentication
- Use HTTPS for all requests
- Sanitize user input
- Implement CORS properly
- Use IAM roles for AWS services
- Encrypt data at rest and in transit
- Implement audit logging
- Use AWS WAF for API protection (optional)

### 8. AWS Services Integration
- **API Gateway**: REST API endpoints
- **Lambda**: Serverless functions
- **DynamoDB**: NoSQL database
- **Redshift**: Data warehouse
- **Bedrock**: AI/ML services
- **CloudWatch**: Monitoring and logging
- **ElastiCache**: Caching (optional)
- **Cost Explorer**: Cost tracking
- **IAM**: Authentication and authorization
- **VPC**: Network security

---

## AWS Cloud Deployment

### Infrastructure Components

1. **API Gateway:**
   - REST API Gateway for HTTP endpoints
   - Configure CORS
   - Set up authentication (if using API Gateway authorizers)
   - Configure rate limiting (if needed in future)
   - Set up custom domain (optional)

2. **Lambda Functions:**
   - Serverless functions for API logic
   - Handle query execution
   - Process FAQ queries
   - Manage sessions
   - Retrieve metrics

3. **Amazon Redshift:**
   - Data warehouse for queries
   - Cluster: ra3.xlplus, 3 nodes
   - Store query results
   - System tables for metrics

4. **DynamoDB:**
   - Store FAQ questions
   - Store saved queries
   - Store session data
   - Store recent queries

5. **AWS Bedrock:**
   - Natural language to SQL conversion
   - Generate insights
   - Generate visualizations

6. **CloudWatch:**
   - Monitor API performance
   - Track metrics
   - Log errors
   - Set up alarms

7. **ElastiCache (Optional):**
   - Cache FAQ results
   - Cache session data
   - Cache metrics

8. **AWS Cost Explorer:**
   - Track infrastructure spend
   - Calculate costs
   - Generate reports

### Deployment Configuration

1. **API Gateway:**
   - Stage: `prod` (production)
   - Region: `us-west-2` (or as configured)
   - Custom domain: (optional)
   - CORS: Configured for frontend origin

2. **Lambda Functions:**
   - Runtime: Python 3.11 or Node.js 18.x
   - Memory: 512 MB (adjust based on needs)
   - Timeout: 30 seconds
   - Environment variables: Database connection strings, API keys

3. **DynamoDB:**
   - Table: `faq-questions`, `saved-queries`, `sessions`, `recent-queries`
   - Billing mode: On-demand or provisioned
   - Region: Same as API Gateway

4. **Amazon Redshift:**
   - Cluster: ra3.xlplus, 3 nodes
   - Region: Same as API Gateway
   - VPC: Configure security groups
   - IAM: Set up roles for Lambda access

### Security Configuration

1. **Authentication:**
   - AD integration (OAuth 2.0 / OIDC or SAML)
   - JWT token validation
   - Token expiration handling
   - Refresh token support

2. **Authorization:**
   - IAM roles for Lambda functions
   - Security groups for Redshift
   - DynamoDB access policies
   - API Gateway authorizers (if using)

3. **Network Security:**
   - VPC for Lambda and Redshift
   - Security groups
   - NAT Gateway (if needed)
   - Private subnets for database

4. **Data Security:**
   - Encrypt data at rest (DynamoDB, Redshift)
   - Encrypt data in transit (HTTPS)
   - Use AWS KMS for key management
   - Implement data masking if needed

### Monitoring and Logging

1. **CloudWatch:**
   - API Gateway logs
   - Lambda function logs
   - Redshift query logs
   - Custom metrics

2. **Alarms:**
   - API error rate
   - Lambda function errors
   - Redshift cluster health
   - Cost thresholds

3. **Dashboards:**
   - API performance
   - Query execution times
   - System metrics
   - Cost tracking

---

## Examples

### Example 1: Execute Query
```bash
curl -X POST https://api.example.com/api/query/execute \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "query": "What are the top 5 clients by revenue?",
    "sessionId": "session-1234567890"
  }'
```

### Example 2: Get FAQ Questions
```bash
curl -X GET https://api.example.com/api/queries/faq \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>"
```

### Example 3: Execute FAQ Query
```bash
curl -X GET https://api.example.com/faq/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>"
```

### Example 4: Get System Metrics
```bash
curl -X GET https://api.example.com/api/system/metrics \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>"
```

### Example 5: Save Query
```bash
curl -X POST https://api.example.com/api/queries/save \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "query": "What are the top 5 clients by revenue?"
  }'
```

---

## Summary

This document covers all API endpoints used by the Quinsight Frontend application. The backend team should implement these endpoints according to the specifications provided.

### Key Points:
1. **Authentication**: AD (Active Directory) - implementation details to be confirmed
2. **CORS**: Configuration to be determined
3. **Rate Limiting**: Not implemented
4. **Environment**: AWS Cloud (Production)
5. **Base URLs**: AWS API Gateway URLs
6. **Timeouts**: 30 seconds (standard), 5 seconds (health checks)
7. **Error Handling**: Graceful error handling with appropriate HTTP status codes
8. **Data Models**: Consistent data structures across all endpoints
9. **Implementation**: Use AWS services (Lambda, DynamoDB, Redshift, Bedrock, CloudWatch)
10. **Security**: Implement AD authentication, CORS, input validation, and encryption

### Next Steps:
1. Confirm AD authentication implementation details
2. Configure CORS settings
3. Set up AWS infrastructure (API Gateway, Lambda, DynamoDB, Redshift)
4. Implement API endpoints according to specifications
5. Test API endpoints with frontend
6. Deploy to production environment

---

**Document Version:** 2.0  
**Last Updated:** 2024-12-15  
**Status:** Ready for Backend Implementation

---

