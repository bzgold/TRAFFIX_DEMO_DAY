# TRAFFIX Architecture Documentation

## System Overview

TRAFFIX is a multi-agent RAG (Retrieval-Augmented Generation) system that combines:
- **Structured Data**: PostgreSQL database (events, weather, trips)
- **Unstructured Data**: Tavily API (news, web context)
- **Vector Storage**: Qdrant (embeddings and retrieval)
- **Agentic Reasoning**: LangGraph multi-agent orchestration
- **LLM Intelligence**: OpenAI GPT-4o

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                          │
│  ┌──────────────────┐              ┌─────────────────────────┐  │
│  │  Streamlit POC   │              │  Next.js Frontend (V0)  │  │
│  └──────────────────┘              └─────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    LangGraph Workflow                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Supervisor Agent (Router)                   │   │
│  └───────────────────┬──────────────────────────────────────┘   │
│                      │                                          │
│         ┌────────────┼────────────┬──────────────┐              │
│         ▼            ▼            ▼              ▼              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐  ┌──────────────┐     │
│  │ Research │ │  Writer  │ │  Editor  │  │  Evaluator   │     │
│  │  Agent   │ │  Agent   │ │  Agent   │  │    Agent     │     │
│  └──────────┘ └──────────┘ └──────────┘  └──────────────┘     │
└────────┬─────────────────────────────────────────┬─────────────┘
         │                                         │
         │  ┌──────────────────────────────────┐  │
         └──┤    Data & Retrieval Layer        │──┘
            └──────────────────────────────────┘
                        │
         ┌──────────────┼──────────────┬──────────────┐
         ▼              ▼              ▼              ▼
    ┌────────┐    ┌────────┐    ┌─────────┐    ┌─────────┐
    │ Postgres│    │ Qdrant │    │ Tavily  │    │ OpenAI  │
    │   DB    │    │Vector  │    │   API   │    │   API   │
    └─────────┘    └────────┘    └─────────┘    └─────────┘
```

## Component Architecture

### 1. Multi-Agent System

#### Supervisor Agent
**Role**: Task router and orchestrator

**Responsibilities**:
- Analyze incoming queries
- Determine report mode (quick/deep/pdf_reader)
- Identify region (DC/Virginia)
- Route to appropriate agent sequence

**Decision Criteria**:
- Query complexity
- Time sensitivity
- Required depth of analysis

#### Research Agent
**Role**: Data analyst and information gatherer

**Data Sources**:
1. **PostgreSQL Queries**:
   - `events` table: Traffic incidents by region
   - `weather` table: Environmental conditions
   - `trips` table: Hourly traffic metrics

2. **Tavily API**:
   - Recent news articles
   - Traffic reports
   - Weather updates
   - Special events

3. **Vector Store**:
   - Historical analysis context
   - Previous reports
   - Domain knowledge

**Process**:
1. Parse query and time range
2. Execute parallel data fetches
3. Retrieve relevant vector embeddings
4. Synthesize findings using LLM
5. Structure data for Writer Agent

#### Writer Agent
**Role**: Storyteller and report generator

**Output Formats**:
- **Quick Mode**: 300-500 words, daily digest
- **Deep Mode**: 1500-3000 words, multi-section analysis
- **PDF Reader**: Q&A format with citations

**Writing Guidelines**:
- Lead with insights, not data
- Explain WHY, not just WHAT
- Use clear, accessible language
- Ground claims in evidence
- Provide actionable context

**Report Structure** (Deep Mode):
1. Executive Summary
2. Traffic Patterns Analysis
3. Incident Analysis
4. Weather Impact
5. Contributing Factors
6. Recommendations

#### Editor Agent
**Role**: Quality checker and refiner

**Review Checklist**:
- ✓ Factual accuracy
- ✓ Clarity and readability
- ✓ Tone consistency
- ✓ Proper citations
- ✓ Grammar and style

**Process**:
1. Verify claims against research data
2. Improve clarity and flow
3. Remove redundancy
4. Strengthen weak arguments
5. Flag unsupported statements

#### Evaluator Agent
**Role**: QA and metrics scorer

**Metrics** (RAGAS Framework):
- **Context Precision** (0-1): Relevance of retrieved data
- **Context Recall** (0-1): Completeness of context
- **Faithfulness** (0-1): Grounding in source data
- **Answer Relevancy** (0-1): Alignment with query
- **Clarity** (0-1): Writing quality

**Output**:
- Numerical scores
- Strengths/weaknesses
- Improvement suggestions

### 2. Retrieval Layer

#### Vector Store (Qdrant)
**Configuration**:
- Model: `text-embedding-3-small`
- Dimensions: 1536
- Distance: Cosine similarity
- Chunk size: 600 characters
- Overlap: 100 characters

**Collections**:
- `traffix_context`: Main document store

#### Retrieval Strategies

##### Naive Retriever
- Simple vector similarity search
- Baseline approach
- Fast and straightforward

##### BM25 Retriever
- Keyword-based ranking
- Good for exact term matches
- Complements semantic search

##### Multi-Query Retriever
- Generates query variations using LLM
- Retrieves for each variation
- Aggregates and re-ranks results
- Improves recall

##### Ensemble Retriever
- Combines multiple strategies
- Weighted voting: `naive (0.3) + bm25 (0.3) + multi_query (0.4)`
- Boosts documents found by multiple retrievers
- Best overall performance

### 3. Data Layer

#### PostgreSQL Schema

**events table**:
```sql
- office_event_id_tag: TEXT (PK)
- system: TEXT (VDOT, WAZE, etc.)
- event_details_level_1/2/3: TEXT
- granular_incident_place: TEXT
- road: TEXT
- direction: TEXT
- county: TEXT
- state: TEXT (region filter)
- start_time: TIMESTAMP
- end_time: TIMESTAMP
- roadway_clearance_time: NUMERIC
- overall_event_time: NUMERIC
- latitude: FLOAT
- longitude: FLOAT
```

**weather table**:
```sql
- datetime: TIMESTAMP (PK)
- temp, feelslike, dew: FLOAT
- humidity, precipprob: FLOAT
- precip, preciptype: TEXT
- windgust, windspeed: FLOAT
- cloudcover, visibility: FLOAT
- conditions: TEXT
```

**trips table**:
```sql
- date: DATE (PK)
- hour: INTEGER (PK)
- region: TEXT (PK)
- total_car_travel_forecast: FLOAT
- total_car_travel_actual: FLOAT
- unique_drivers: INTEGER
- network_reliability: FLOAT
- network_efficiency: FLOAT
- events_in_hour: INTEGER
```

#### Query Patterns

**Region-Aware Joins**:
```sql
SELECT e.*, w.*, t.*
FROM events e
JOIN weather w ON DATE_TRUNC('hour', e.start_time) = w.datetime
JOIN trips t ON DATE(e.start_time) = t.date 
              AND EXTRACT(hour FROM e.start_time) = t.hour
              AND e.state = t.region
WHERE e.state = 'Virginia'
  AND e.start_time BETWEEN $1 AND $2
```

### 4. Frontend Layer

#### Streamlit POC
**Features**:
- Interactive query interface
- Region selector
- Time range picker
- Dashboard with charts
- Map visualization
- Report display
- Export functionality

**Pages**:
1. Ask TRAFFIX (chat interface)
2. Dashboard (metrics & charts)
3. Map View (geographic visualization)

#### Next.js Frontend (V0)
**Tech Stack**:
- Next.js 14 (App Router)
- React 18
- Tailwind CSS
- Radix UI
- Recharts
- Leaflet

**Features**:
- Modern responsive design
- Dark/light mode
- Real-time updates
- Interactive maps
- Chart visualizations
- Report export

### 5. Evaluation System

#### RAGAS Integration

**Metrics Computation**:
```python
# Create evaluation dataset
dataset = Dataset.from_dict({
    "question": [query],
    "answer": [report_content],
    "contexts": [retrieved_chunks],
    "ground_truth": [expected_answer]  # optional
})

# Evaluate
result = evaluate(
    dataset=dataset,
    metrics=[
        context_precision,
        context_recall,
        faithfulness,
        answer_relevancy
    ],
    llm=ChatOpenAI(model="gpt-4o"),
    embeddings=OpenAIEmbeddings()
)
```

**Quality Thresholds**:
- Excellent: > 0.8
- Good: 0.6 - 0.8
- Needs Improvement: < 0.6

## Workflow Execution

### Quick Mode Flow
```
1. User Query → Supervisor
2. Supervisor → Research Agent
3. Research:
   - Query Postgres (events, trips, weather)
   - Synthesize findings
4. Research → Writer Agent
5. Writer:
   - Generate 300-500 word report
   - Extract key insights
6. Writer → User
```

### Deep Mode Flow
```
1. User Query → Supervisor
2. Supervisor → Research Agent
3. Research:
   - Query Postgres
   - Search Tavily
   - Retrieve vector embeddings
   - Comprehensive synthesis
4. Research → Writer Agent
5. Writer:
   - Generate multi-section report (1500-3000 words)
   - Create executive summary
6. Writer → Editor Agent
7. Editor:
   - Verify factual accuracy
   - Improve clarity
   - Refine recommendations
8. Editor → Evaluator Agent
9. Evaluator:
   - Compute RAGAS metrics
   - Assess quality
10. Evaluator → User (with metrics)
```

## Configuration Management

### settings.yaml
- Region mappings
- Database connection params
- LLM configuration
- RAG settings (chunk size, top_k, etc.)
- Agent parameters
- Visualization settings

### Environment Variables
- API keys (OpenAI, Tavily, Cohere, LangSmith)
- Database credentials
- Qdrant connection
- Application settings

## Scalability Considerations

### Current Design
- **Horizontal**: Multiple Streamlit instances
- **Vertical**: Connection pooling, async operations
- **Caching**: Query results, vector embeddings

### Production Enhancements
- FastAPI backend for REST endpoints
- Redis for distributed caching
- Celery for async task queue
- Load balancer for multiple workers
- Qdrant cluster for vector storage
- Read replicas for PostgreSQL

## Monitoring & Observability

### LangSmith Integration
- Trace all LLM calls
- Monitor agent execution
- Track latency and costs
- Debug workflow issues

### Metrics to Track
- Query response time
- Agent execution time
- Retrieval quality
- Report quality scores
- User satisfaction
- API costs

## Security Considerations

1. **API Key Management**: Environment variables, never committed
2. **Database Access**: Parameterized queries, read-only user
3. **Input Validation**: Query sanitization, length limits
4. **Rate Limiting**: API call throttling
5. **Data Privacy**: No PII storage, anonymized analytics

## Extension Points

### Adding New Data Sources
1. Create connector in `data/`
2. Add to Research Agent
3. Update synthesis logic

### Adding New Agents
1. Extend `BaseAgent`
2. Implement `process()` method
3. Add to workflow graph

### Custom Retrieval Strategies
1. Implement in `retrievers/`
2. Add to Ensemble with weight
3. Tune for use case

### UI Customization
1. Streamlit: Edit `ui/streamlit_app.py`
2. Next.js: Edit components in `ui/frontend_v0/`

## Deployment

### Local Development
```bash
python main.py -q "Your query" -r Virginia
streamlit run ui/streamlit_app.py
```

### Production (Streamlit Cloud)
```bash
# Deploy to Streamlit Cloud
# Connect GitHub repo
# Set secrets in dashboard
```

### Production (Vercel - Next.js)
```bash
cd ui/frontend_v0
vercel deploy --prod
```

### Docker Deployment
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "ui/streamlit_app.py"]
```

## Performance Benchmarks

### Target Metrics
- Quick Mode: < 10 seconds
- Deep Mode: < 30 seconds
- Database Query: < 2 seconds
- Vector Retrieval: < 1 second
- LLM Generation: < 5 seconds

### Optimization Strategies
- Parallel data fetching
- Connection pooling
- Response caching
- Streaming responses
- Batch processing

## Future Enhancements

1. **Real-time Analysis**: WebSocket updates, live traffic feed
2. **Predictive Analytics**: ML models for congestion forecasting
3. **Multi-Modal**: Image analysis from traffic cameras
4. **Voice Interface**: Audio query input/output
5. **Mobile App**: Native iOS/Android apps
6. **Email Digests**: Scheduled automated reports
7. **Slack/Teams Integration**: Chatbot interface
8. **Custom Alerts**: Threshold-based notifications

---

**Version**: 1.0  
**Last Updated**: 2024  
**Maintainers**: TRAFFIX Team

