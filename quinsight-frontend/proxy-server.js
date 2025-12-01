/**
 * Simple Backend Proxy Server for Bedrock AgentCore
 * 
 * This proxy handles AWS SigV4 signing on the server side,
 * allowing the frontend to make requests without handling SigV4 complexity.
 * 
 * Later, this can be easily replaced with bearer token authentication.
 * 
 * Usage:
 *   1. Install dependencies: npm install express cors dotenv
 *   2. Set environment variables in .env file (AWS credentials)
 *   3. Run: node proxy-server.js
 *   4. Frontend will call http://localhost:3001/api/bedrock/invoke
 */

import 'dotenv/config';
import express from 'express';
import cors from 'cors';
import https from 'https';
import { SignatureV4 } from '@aws-sdk/signature-v4';
import { HttpRequest } from '@aws-sdk/protocol-http';
import { Sha256 } from '@aws-crypto/sha256-js';

const app = express();
const PORT = process.env.PROXY_PORT || 3001;

// Middleware
app.use(cors({
  origin: ['http://localhost:3000', 'http://localhost:5173', 'http://localhost:5174'],
  credentials: true
}));
app.use(express.json());

// AWS Configuration
const AWS_REGION = process.env.AWS_REGION || 'us-west-2';
const BEDROCK_AGENTCORE_ENDPOINT = process.env.BEDROCK_AGENTCORE_ENDPOINT || 
  'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT';

// Get AWS credentials from environment
// Checks multiple sources: environment variables, .env file, or AWS credentials file
function getAwsCredentials() {
  // Try multiple sources in order:
  // 1. Direct environment variables (no VITE_ prefix - these are for proxy server, not frontend)
  // 2. VITE_ prefixed (in case they're in .env and loaded by dotenv)
  // 3. AWS credentials file location (via AWS SDK's default credential chain)
  const accessKeyId = process.env.AWS_ACCESS_KEY_ID || process.env.VITE_AWS_ACCESS_KEY_ID;
  const secretAccessKey = process.env.AWS_SECRET_ACCESS_KEY || process.env.VITE_AWS_SECRET_ACCESS_KEY;
  const sessionToken = process.env.AWS_SESSION_TOKEN || process.env.VITE_AWS_SESSION_TOKEN;

  if (!accessKeyId || !secretAccessKey) {
    console.error('\n❌ AWS Credentials Error:');
    console.error('   AWS_ACCESS_KEY_ID:', accessKeyId ? 'Found' : 'Missing');
    console.error('   AWS_SECRET_ACCESS_KEY:', secretAccessKey ? 'Found' : 'Missing');
    console.error('\n   Please set in .env file (or environment):');
    console.error('   AWS_ACCESS_KEY_ID=your-access-key-id');
    console.error('   AWS_SECRET_ACCESS_KEY=your-secret-access-key');
    console.error('   AWS_SESSION_TOKEN=your-session-token  (optional, for temporary credentials)\n');
    throw new Error('AWS credentials not found. Please set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY in .env file or environment variables.');
  }

  console.log('✅ AWS Credentials found (Access Key ID:', accessKeyId.substring(0, 8) + '...)');
  return {
    accessKeyId,
    secretAccessKey,
    sessionToken,
  };
}

// Sign and forward request to Bedrock AgentCore
async function signAndForward(req, res) {
  try {
    const credentials = getAwsCredentials();
    const { question_id, question, session_id } = req.body;

    // Validate request
    if (!session_id) {
      return res.status(400).json({ error: 'session_id is required' });
    }

    if (!question_id && !question) {
      return res.status(400).json({ error: 'Either question_id or question is required' });
    }

    // Prepare request body (match Python's json.dumps format)
    // CRITICAL: Body should NOT include session_id - it goes in headers only
    // Bedrock expects only question_id and question in the body
    const requestBody = JSON.stringify({
      question_id: question_id || null,
      question: question || null,
    }, null, 0);
    
    console.log('Request body being sent to Bedrock:', requestBody);

    // Create signer
    const signer = new SignatureV4({
      credentials,
      region: AWS_REGION,
      service: 'bedrock-agentcore',
      sha256: Sha256,
    });

    // Parse endpoint URL
    // CRITICAL: Preserve original path encoding (e.g., %3A for : in ARN)
    // urlObj.pathname is URL-decoded, but AWS SigV4 requires the original encoded path
    const url = new URL(BEDROCK_AGENTCORE_ENDPOINT);
    // Extract path+query from original URL string to preserve % encoding
    const urlAfterHost = BEDROCK_AGENTCORE_ENDPOINT.substring(BEDROCK_AGENTCORE_ENDPOINT.indexOf(url.hostname) + url.hostname.length);
    const path = urlAfterHost.split('#')[0]; // Remove fragment if any

    // Create HTTP request for signing
    // IMPORTANT: Match Python's requests_aws4auth behavior
    // Python's requests_aws4auth automatically handles Content-Type when using json=payload
    // We need to ensure headers match exactly what Python sends
    const httpRequest = new HttpRequest({
      method: 'POST',
      protocol: 'https',
      hostname: url.hostname,
      path: path,
      headers: {
        'host': url.hostname,
        'content-type': 'application/json',
        'x-amzn-bedrock-agentcore-runtime-session-id': session_id,
      },
      body: requestBody,
    });
    
    console.log('HTTP Request for signing:', {
      method: httpRequest.method,
      protocol: httpRequest.protocol,
      hostname: httpRequest.hostname,
      path: httpRequest.path.substring(0, 100) + '...',
      headers: httpRequest.headers,
      bodyLength: requestBody.length,
    });

    // Sign the request
    const signedRequest = await signer.sign(httpRequest);

    // Log signing details for debugging
    console.log(`[${new Date().toISOString()}] Proxying request: ${question_id || question?.substring(0, 50)}...`);
    console.log('Request details:', {
      method: 'POST',
      hostname: url.hostname,
      path: path.substring(0, 100) + '...',
      headersCount: Object.keys(signedRequest.headers).length,
      hasAuthorization: !!signedRequest.headers.authorization || !!signedRequest.headers.Authorization,
      bodyLength: requestBody.length,
      sessionId: session_id,
    });
    
    // Log all headers (mask sensitive values)
    const headersToLog = {};
    Object.keys(signedRequest.headers).forEach(key => {
      const value = signedRequest.headers[key];
      if (key.toLowerCase() === 'authorization') {
        headersToLog[key] = value.substring(0, 50) + '...';
      } else if (key.toLowerCase().includes('token') || key.toLowerCase().includes('secret')) {
        headersToLog[key] = '***masked***';
      } else {
        headersToLog[key] = value;
      }
    });
    console.log('Headers being sent:', headersToLog);

    // Make request to Bedrock AgentCore
    // CRITICAL: Node.js https.request() automatically sets 'Host' header based on hostname option
    // We must NOT manually include 'host' header, even though it's in the signature
    // The signature was calculated WITH 'host', but Node.js will add it automatically
    // If we include both, it can cause header duplication or signature mismatch
    const headersToSend = { ...signedRequest.headers };
    
    // Remove 'host' header - Node.js will set it automatically from hostname option
    // This is safe because:
    // 1. Signature includes 'host' in SignedHeaders
    // 2. Node.js automatically sets 'Host' header from hostname
    // 3. AWS validates that the Host header matches what was signed
    delete headersToSend.host;
    delete headersToSend.Host;
    
    const options = {
      hostname: url.hostname,
      port: 443,
      path: path,
      method: 'POST',
      headers: headersToSend,
    };
    
    console.log('Request options:', {
      hostname: options.hostname,
      path: options.path.substring(0, 100) + '...',
      headersCount: Object.keys(options.headers).length,
      headerKeys: Object.keys(options.headers),
    });

    return new Promise((resolve, reject) => {
      const bedrockReq = https.request(options, (bedrockRes) => {
        // Handle error responses (4xx, 5xx)
        if (bedrockRes.statusCode >= 400) {
          let errorData = '';
          bedrockRes.setEncoding('utf8');
          
          bedrockRes.on('data', (chunk) => {
            errorData += chunk;
          });
          
          bedrockRes.on('end', () => {
            console.error(`[${new Date().toISOString()}] Bedrock error: ${bedrockRes.statusCode}`);
            console.error('Error response (first 500 chars):', errorData.substring(0, 500));
            console.error('Error response headers:', bedrockRes.headers);
            console.error('Full error response:', errorData);
            
            // Try to parse as JSON, otherwise return as text
            let errorBody;
            try {
              errorBody = JSON.parse(errorData);
              console.error('Parsed error body:', errorBody);
            } catch (e) {
              console.error('Could not parse error as JSON:', e.message);
              errorBody = { error: 'Bedrock request failed', message: errorData || `HTTP ${bedrockRes.statusCode}`, rawResponse: errorData };
            }
            
            res.status(bedrockRes.statusCode).json({
              error: 'Bedrock AgentCore error',
              status: bedrockRes.statusCode,
              ...errorBody
            });
            resolve();
          });
          
          bedrockRes.on('error', (error) => {
            console.error('Error reading Bedrock error response:', error);
            if (!res.headersSent) {
              res.status(bedrockRes.statusCode).json({ 
                error: 'Bedrock AgentCore error',
                status: bedrockRes.statusCode,
                message: error.message 
              });
            }
            reject(error);
          });
          return;
        }

        // Forward success responses
        res.status(bedrockRes.statusCode);

        // Forward headers (CORS already handled by middleware)
        Object.keys(bedrockRes.headers).forEach(key => {
          const lowerKey = key.toLowerCase();
          // Skip headers that Node.js handles automatically
          if (!['transfer-encoding', 'connection', 'keep-alive'].includes(lowerKey)) {
            // Preserve Content-Type for SSE responses
            if (lowerKey === 'content-type') {
              res.setHeader('Content-Type', bedrockRes.headers[key]);
            } else {
              res.setHeader(key, bedrockRes.headers[key]);
            }
          }
        });

        // Stream the response (SSE format)
        bedrockRes.setEncoding('utf8');
        
        let responseData = '';
        
        bedrockRes.on('data', (chunk) => {
          responseData += chunk;
          // Stream chunks as they arrive
          res.write(chunk);
        });

        bedrockRes.on('end', () => {
          res.end();
          console.log(`[${new Date().toISOString()}] Response received: ${bedrockRes.statusCode}`);
          resolve();
        });

        bedrockRes.on('error', (error) => {
          console.error('Bedrock response error:', error);
          if (!res.headersSent) {
            res.status(500).json({ error: 'Error receiving response from Bedrock' });
          }
          reject(error);
        });
      });

      bedrockReq.on('error', (error) => {
        console.error('Bedrock request error:', error);
        if (!res.headersSent) {
          res.status(500).json({ 
            error: 'Failed to connect to Bedrock AgentCore', 
            message: error.message 
          });
        }
        reject(error);
      });

      // Send request body
      bedrockReq.write(requestBody);
      bedrockReq.end();
    });

  } catch (error) {
    console.error('Proxy error:', error);
    if (!res.headersSent) {
      res.status(500).json({ 
        error: 'Proxy error', 
        message: error.message,
        stack: process.env.NODE_ENV === 'development' ? error.stack : undefined
      });
    }
  }
}

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'bedrock-proxy' });
});

// Bedrock AgentCore proxy endpoint
app.post('/api/bedrock/invoke', signAndForward);

// Start server
app.listen(PORT, () => {
  console.log(`\n🚀 Bedrock Proxy Server running on http://localhost:${PORT}`);
  console.log(`📡 Forwarding to: ${BEDROCK_AGENTCORE_ENDPOINT}`);
  console.log(`🌍 Region: ${AWS_REGION}`);
  console.log(`\nEndpoints:`);
  console.log(`  - Health: GET http://localhost:${PORT}/health`);
  console.log(`  - Bedrock: POST http://localhost:${PORT}/api/bedrock/invoke`);
  console.log(`\n⚠️  Make sure AWS credentials are set in environment variables`);
  console.log(`   AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN\n`);
});
