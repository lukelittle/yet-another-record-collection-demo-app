# Architecture Diagram

```mermaid
graph TB
    subgraph "User"
        Browser["Browser"]
    end

    subgraph "AWS - Frontend"
        CF["CloudFront<br/>CDN + HTTPS"]
        S3Web["S3 Bucket<br/>React App"]
    end

    subgraph "AWS - Backend"
        APIGW["API Gateway<br/>HTTP API v2"]
        Lambda["Lambda<br/>Python 3.11"]
    end

    subgraph "AWS - Data & AI"
        S3Data["S3 Bucket<br/>discogs.csv"]
        Bedrock["Amazon Bedrock<br/>Nova Lite"]
    end

    subgraph "Lambda Internals"
        Handler["handler.py<br/>Route dispatch"]
        MCP["mcp_server.py<br/>FastMCP Tools"]
        Loader["data_loader.py<br/>CSV Parser"]
        Orch["orchestrator.py<br/>Bedrock Chat"]
    end

    Browser -->|"HTTPS"| CF
    CF -->|"OAC"| S3Web
    Browser -->|"POST /chat"| APIGW
    APIGW -->|"Proxy"| Lambda

    Lambda --> Handler
    Handler --> MCP
    Handler --> Orch
    MCP --> Loader
    Loader -->|"GetObject"| S3Data
    Orch -->|"Converse API"| Bedrock
    Orch -->|"call_tool()"| MCP

    style CF fill:#f9a825,color:#000
    style Bedrock fill:#66d9ef,color:#000
    style MCP fill:#a6e22e,color:#000
```

## Data Flow

1. **User** types a question in the React frontend
2. **Frontend** sends `POST /chat` to API Gateway
3. **API Gateway** proxies to **Lambda**
4. **Lambda handler** initializes data (CSV from S3) on cold start
5. **Orchestrator** sends the question to **Bedrock Nova Lite** with tool definitions
6. **Nova Lite** decides which **FastMCP tool** to call (if any)
7. **FastMCP tool** computes the answer deterministically from the parsed CSV
8. **Nova Lite** takes the tool result and generates a conversational response
9. **Response** flows back through Lambda -> API Gateway -> Frontend
10. **Frontend** renders the answer with expandable tool details
