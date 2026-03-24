# Luke's Record Collection

A serverless chatbot that lets you explore a vinyl record collection using natural language. Built with **FastMCP**, **Amazon Bedrock (Nova Lite)**, and **Terraform** on AWS.

![Architecture](https://img.shields.io/badge/FastMCP-Tools-a6e22e) ![Bedrock](https://img.shields.io/badge/Bedrock-Nova_Lite-66d9ef) ![Terraform](https://img.shields.io/badge/IaC-Terraform-844fba)

## What is this?

A demo app that showcases:

- **FastMCP** as the MCP tool definition + execution layer
- **Amazon Nova Lite** on Bedrock for conversational AI with tool use
- **Deterministic analytics** computed in Python, not hallucinated by the model
- **Serverless AWS architecture**: S3 + CloudFront + API Gateway + Lambda
- **Terraform** for repeatable infrastructure

Ask questions like:
- "Which artists show up the most?"
- "What decades does Luke collect from?"
- "Summarize Luke's taste in music"
- "What record should I buy Luke as a gift?"

## Architecture

```
Browser  -->  CloudFront  -->  S3 (React app)
Browser  -->  API Gateway -->  Lambda (Python)
                                  |-> FastMCP tools (deterministic analytics)
                                  |-> Bedrock Nova Lite (conversational responses)
                                  |-> S3 (discogs.csv data)
```

See [architecture/diagram.md](architecture/diagram.md) for the full Mermaid diagram.

## Project Structure

```
.
├── backend/              # Python Lambda + FastMCP + Bedrock orchestration
│   ├── handler.py        # Lambda entry point + local Flask dev server
│   ├── data_loader.py    # CSV ingestion and normalization
│   ├── mcp_server.py     # FastMCP tool definitions
│   ├── orchestrator.py   # Bedrock Nova Lite chat orchestration
│   └── tests/            # pytest tests (no AWS required)
├── frontend/             # React + Vite + TypeScript + Tailwind CSS
│   └── src/
├── infra/                # Terraform infrastructure
├── data/                 # Discogs CSV export
│   └── discogs.csv
└── architecture/         # Architecture diagrams
```

## Local Development

### Prerequisites

- Python 3.11+ (via asdf or your preferred version manager)
- Node.js 18+ (via asdf or your preferred version manager)
- AWS CLI configured (for deployment)

### Backend (local)

```bash
# Create a virtual environment
cd backend
python -m venv ../.venv
source ../.venv/bin/activate  # or ../.venv/bin/activate.fish

# Install dependencies
pip install -r requirements-dev.txt

# Run tests (no AWS required)
pytest tests/ -v

# Run local dev server (requires AWS credentials for Bedrock)
python handler.py
# API available at http://localhost:8000
```

The local server reads `data/discogs.csv` directly (no S3 needed).

### Frontend (local)

```bash
cd frontend
npm install
npm run dev
# App available at http://localhost:3000
# Proxies /api to http://localhost:8000
```

### Running both together

1. Start the backend: `cd backend && python handler.py`
2. Start the frontend: `cd frontend && npm run dev`
3. Open http://localhost:3000

## AWS Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- Terraform >= 1.5
- Amazon Bedrock access enabled for Nova Lite in your region

### Deploy

```bash
# Copy and edit the tfvars
cd infra
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars as needed

# Initialize and deploy
terraform init
terraform plan
terraform apply

# Outputs will show:
# - cloudfront_url: Your app URL
# - api_url: Backend API endpoint
```

### What Terraform creates

| Resource | Purpose |
|----------|---------|
| S3 (data) | Stores discogs.csv |
| S3 (frontend) | Hosts the React build |
| CloudFront | CDN + HTTPS for the frontend |
| API Gateway (HTTP API) | Routes /chat, /health, /tools |
| Lambda (Python 3.11) | Runs FastMCP + Bedrock orchestration |
| IAM Role | Least-privilege: S3 read + Bedrock invoke |
| CloudWatch Logs | Lambda + API Gateway logs |

### Updating the CSV

Upload a new Discogs export:

```bash
aws s3 cp data/discogs.csv s3://$(terraform -chdir=infra output -raw data_bucket)/discogs.csv
```

### Tear down

```bash
cd infra
terraform destroy
```

## FastMCP Tools

All tools are defined in `backend/mcp_server.py` and registered via `@mcp.tool()`:

| Tool | Description |
|------|-------------|
| `get_collection_stats` | High-level stats (total, unique artists, year range, etc.) |
| `get_top_artists` | Most frequent artists |
| `get_top_labels` | Most frequent labels |
| `get_top_genres` | Genre breakdown (if data available) |
| `get_top_styles` | Style/sub-genre breakdown |
| `get_records_by_artist` | Records by a specific artist |
| `get_records_by_label` | Records on a specific label |
| `get_records_by_genre` | Records matching a genre |
| `search_records` | Full-text search across all fields |
| `get_oldest_records` | Oldest by release year |
| `get_newest_records` | Newest by release year |
| `get_most_expensive_records` | By estimated value (if data available) |
| `get_recently_added` | Most recently added to collection |
| `get_decade_breakdown` | Records per decade with samples |
| `get_format_breakdown` | Format distribution (LP, 12", 2xLP, etc.) |
| `get_condition_report` | Media and sleeve condition summary |
| `compare_decades` | Compare two decades side by side |
| `summarize_collection` | Comprehensive collection profile |
| `recommend_gift_record` | Gift recommendation based on patterns |

## How It Works

1. **User asks a question** in the chat UI
2. **Backend sends it to Nova Lite** along with all FastMCP tool definitions
3. **Nova Lite decides** which tool to call (if any) and with what arguments
4. **FastMCP executes the tool** deterministically over the parsed CSV data
5. **Nova Lite gets the result** and writes a conversational, grounded response
6. **Frontend shows** the answer with expandable tool call details

Key principle: **All numbers and facts come from tools. The LLM only writes prose.**

## Tech Stack

- **Frontend**: React 19, Vite, TypeScript, Tailwind CSS
- **Backend**: Python 3.11, FastMCP v3, boto3
- **AI**: Amazon Bedrock, Nova Lite
- **Infra**: Terraform, AWS (S3, CloudFront, API Gateway, Lambda)
- **Design**: Inspired by [lukelittle.com](https://lukelittle.com) — dark theme, code-editor vibes

## License

MIT
