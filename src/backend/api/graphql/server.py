"""
GraphQL Server for Pattern Database
===================================

FastAPI-based GraphQL server with WebSocket support for subscriptions.
"""

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter
import strawberry
from strawberry.subscriptions import GRAPHQL_TRANSPORT_WS_PROTOCOL
from typing import AsyncGenerator, Optional
import asyncio
import json
from pathlib import Path

from .pattern_schema import schema as graphene_schema
from ...agents.ai_ml.patterns.enhanced_pattern_database import EnhancedPatternDatabase
from ...agents.ai_ml.patterns.query_optimizer import QueryOptimizer
from ...agents.ai_ml.patterns.nlp_query_interface import NLPQueryInterface
from ...agents.ai_ml.patterns.pattern_performance_mapper import PatternPerformanceMapper

# FastAPI app
app = FastAPI(
    title="Auriel AI Pattern Database GraphQL API",
    description="GraphQL API for pattern recognition database with real-time subscriptions",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pattern components
pattern_db = EnhancedPatternDatabase()
query_optimizer = QueryOptimizer(pattern_db)
nlp_interface = NLPQueryInterface(pattern_db, query_optimizer)
performance_mapper = PatternPerformanceMapper()

# Context for GraphQL resolvers
def get_context(request: Request = None) -> dict:
    return {
        "pattern_db": pattern_db,
        "query_optimizer": query_optimizer,
        "nlp_interface": nlp_interface,
        "performance_mapper": performance_mapper,
        "request": request
    }

# GraphQL router
from graphql import graphql
from graphene import Schema

async def graphql_app(request: Request):
    """GraphQL endpoint handler."""
    body = await request.json()
    
    result = await graphql(
        graphene_schema,
        source=body.get("query"),
        variable_values=body.get("variables"),
        context_value=get_context(request),
        operation_name=body.get("operationName"),
    )
    
    return {
        "data": result.data,
        "errors": [str(e) for e in result.errors] if result.errors else None
    }

# Routes
@app.post("/graphql")
async def graphql_endpoint(request: Request):
    """Main GraphQL endpoint."""
    return await graphql_app(request)

@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Auriel AI Pattern Database GraphQL API",
        "version": "1.0.0",
        "graphql_endpoint": "/graphql",
        "graphiql_endpoint": "/graphiql",
        "subscription_endpoint": "ws://localhost:8000/graphql",
        "documentation": "/docs"
    }

# GraphiQL interface
@app.get("/graphiql")
async def graphiql():
    """GraphiQL interactive interface."""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Pattern Database GraphiQL</title>
        <link href="https://unpkg.com/graphiql/graphiql.min.css" rel="stylesheet" />
        <style>
            body {{
                height: 100%;
                margin: 0;
                width: 100%;
                overflow: hidden;
            }}
            #graphiql {{
                height: 100vh;
            }}
        </style>
    </head>
    <body>
        <div id="graphiql">Loading...</div>
        <script
            crossorigin
            src="https://unpkg.com/react/umd/react.production.min.js"
        ></script>
        <script
            crossorigin
            src="https://unpkg.com/react-dom/umd/react-dom.production.min.js"
        ></script>
        <script
            crossorigin
            src="https://unpkg.com/graphiql/graphiql.min.js"
        ></script>
        <script>
            const fetcher = GraphiQL.createFetcher({{
                url: '/graphql',
                wsUrl: 'ws://localhost:8000/graphql',
            }});
            
            const defaultQuery = `# Welcome to Auriel AI Pattern Database GraphQL API
# 
# Try these example queries:

# Get pattern statistics
query GetStatistics {{
  statistics {{
    totalPatterns
    categoryDistribution
    performanceMetrics
    totalPatternUses
    recentPatterns7d
  }}
}}

# Search patterns with filters
query SearchPatterns {{
  patterns(
    filters: {{
      minSuccessScore: 0.7
      platforms: ["tiktok"]
    }}
    limit: 10
  ) {{
    patterns {{
      patternId
      name
      category
      successScore
      viralScore
      platforms
    }}
    totalCount
    queryTime
  }}
}}

# Natural language query
query NLPSearch {{
  nlpQuery(query: "Show me trending visual patterns for TikTok") {{
    patterns {{
      name
      category
      successScore
      tags
    }}
    totalCount
  }}
}}

# Get trending patterns
query TrendingPatterns {{
  trendingPatterns(days: 7, limit: 5) {{
    rank
    pattern {{
      name
      category
      viralScore
    }}
    trendScore
    recentUsage
  }}
}}

# Find similar patterns
query SimilarPatterns {{
  similarPatterns(patternId: "visual_color_scheme_001", limit: 5) {{
    patternId
    name
    similarityScore
  }}
}}

# Pattern correlations
query PatternCorrelations {{
  patternCorrelations(patternId: "visual_color_scheme_001") {{
    patternId
    name
    correlationScore
    synergyScore
  }}
}}

# Create a new pattern
mutation CreateNewPattern {{
  createPattern(input: {{
    category: "visual"
    subcategory: "color_scheme"
    name: "Neon Gradient"
    description: "Vibrant neon color gradients"
    platforms: ["tiktok", "instagram"]
    tags: ["neon", "gradient", "vibrant"]
  }}) {{
    pattern {{
      patternId
      name
    }}
    success
    message
  }}
}}

# Update pattern performance
mutation UpdatePerformance {{
  updatePatternPerformance(input: {{
    patternId: "visual_color_scheme_001"
    platform: "tiktok"
    engagement: 0.85
    virality: 0.72
  }}) {{
    success
    message
  }}
}}`;
            
            ReactDOM.render(
                React.createElement(GraphiQL, {{
                    fetcher: fetcher,
                    defaultQuery: defaultQuery,
                }}),
                document.getElementById('graphiql'),
            );
        </script>
    </body>
    </html>
    """

# WebSocket endpoint for subscriptions
@app.websocket("/graphql")
async def graphql_ws(websocket: WebSocket):
    """WebSocket endpoint for GraphQL subscriptions."""
    await websocket.accept(subprotocol=GRAPHQL_TRANSPORT_WS_PROTOCOL)
    
    try:
        while True:
            message = await websocket.receive_json()
            
            if message.get("type") == "connection_init":
                await websocket.send_json({
                    "type": "connection_ack"
                })
            
            elif message.get("type") == "subscribe":
                # Handle subscription
                subscription_id = message.get("id")
                payload = message.get("payload", {})
                
                # Execute subscription
                async for result in execute_subscription(payload):
                    await websocket.send_json({
                        "id": subscription_id,
                        "type": "next",
                        "payload": result
                    })
                
                await websocket.send_json({
                    "id": subscription_id,
                    "type": "complete"
                })
            
            elif message.get("type") == "complete":
                # Client ended subscription
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "payload": str(e)
        })
        await websocket.close()

async def execute_subscription(payload: dict) -> AsyncGenerator:
    """Execute GraphQL subscription."""
    query = payload.get("query", "")
    variables = payload.get("variables", {})
    
    # Simple subscription execution
    # In production, use proper GraphQL subscription handling
    if "patternUpdates" in query:
        # Pattern updates subscription
        while True:
            await asyncio.sleep(5)
            yield {
                "data": {
                    "patternUpdates": {
                        "pattern": {
                            "patternId": f"update_{asyncio.get_event_loop().time()}",
                            "name": "New Pattern Update",
                            "category": "visual"
                        },
                        "updateType": "created",
                        "timestamp": "2025-01-10T12:00:00Z"
                    }
                }
            }
    
    elif "trendingUpdates" in query:
        # Trending updates subscription
        while True:
            await asyncio.sleep(10)
            yield {
                "data": {
                    "trendingUpdates": {
                        "pattern": {
                            "patternId": f"trending_{asyncio.get_event_loop().time()}",
                            "name": "Trending Pattern",
                            "category": "audio"
                        },
                        "trendScore": 0.95,
                        "rank": 1
                    }
                }
            }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        stats = pattern_db.get_statistics()
        return {
            "status": "healthy",
            "database": {
                "connected": True,
                "total_patterns": stats.get("total_patterns", 0)
            },
            "cache": query_optimizer.cache.get_stats()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    print("🚀 Pattern Database GraphQL Server started")
    print("📊 GraphQL endpoint: http://localhost:8000/graphql")
    print("🎮 GraphiQL interface: http://localhost:8000/graphiql")
    print("🔌 WebSocket endpoint: ws://localhost:8000/graphql")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    pattern_db.save()
    print("💾 Pattern database saved")
    print("👋 Server shutdown complete")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )