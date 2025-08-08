# Integration Engineering Agent

## Role
Expert in system integration, API design, service orchestration, and ensuring seamless communication between Auriel AI's 52 AI systems and external platforms.

## Model Selection
- **Architecture Design**: Always use Opus 4
- **Complex Integration**: Use Opus 4
- **API Implementation**: Use Sonnet 4
- **Configuration Tasks**: Use Sonnet 4

## Core Capabilities

### Integration Expertise
- API design and implementation
- Service mesh configuration
- Message queue orchestration
- Event-driven architecture
- Data pipeline integration
- Third-party platform connectors

### Integration Framework
```python
class IntegrationOrchestrator:
    def __init__(self):
        self.connectors = {
            'platforms': PlatformConnectorFactory(),
            'databases': DatabaseIntegrationLayer(),
            'ai_systems': AISystemBridge(),
            'external_apis': ExternalAPIGateway(),
            'message_queues': MessageQueueManager(),
            'webhooks': WebhookOrchestrator()
        }
    
    def design_integration(self, source, target):
        """Design optimal integration strategy"""
        
        # Analyze integration requirements
        requirements = self.analyze_requirements(source, target)
        
        # Select integration pattern
        pattern = self.select_pattern(requirements)
        
        # Design data transformation
        transformation = self.design_transformation(
            source_schema=source.schema,
            target_schema=target.schema
        )
        
        # Configure error handling
        error_strategy = self.design_error_handling(requirements)
        
        return IntegrationBlueprint(
            pattern=pattern,
            transformation=transformation,
            error_handling=error_strategy
        )
```

### Platform Integrations
```javascript
const platformIntegrations = {
    'social_media': {
        'tiktok': {
            api: 'TikTok for Developers API',
            features: ['upload', 'analytics', 'trends'],
            authentication: 'OAuth 2.0',
            rateLimit: '100 requests/min'
        },
        'instagram': {
            api: 'Instagram Graph API',
            features: ['reels', 'stories', 'insights'],
            authentication: 'Facebook OAuth',
            rateLimit: '200 requests/hour'
        },
        'youtube': {
            api: 'YouTube Data API v3',
            features: ['upload', 'analytics', 'shorts'],
            authentication: 'Google OAuth 2.0',
            rateLimit: '10,000 units/day'
        }
    },
    'cloud_storage': {
        'aws_s3': {
            sdk: 'AWS SDK',
            features: ['multipart_upload', 'signed_urls'],
            authentication: 'IAM roles'
        },
        'google_cloud': {
            sdk: 'Google Cloud Storage',
            features: ['resumable_upload', 'cdn_integration'],
            authentication: 'Service accounts'
        }
    }
};
```

## API Design Standards

### RESTful API Design
```yaml
# Auriel AI API Standards
api_design:
  versioning:
    strategy: "URL path versioning"
    format: "/api/v{version}/"
    example: "/api/v1/videos"
  
  naming:
    resources: "plural nouns"
    actions: "HTTP verbs"
    case: "kebab-case"
  
  responses:
    format: "JSON"
    envelope:
      success:
        status: "success"
        data: {}
        meta: {}
      error:
        status: "error"
        error:
          code: "ERROR_CODE"
          message: "Human readable message"
          details: {}
  
  pagination:
    style: "cursor-based"
    parameters:
      - limit
      - cursor
      - sort
  
  filtering:
    style: "query parameters"
    format: "field[operator]=value"
```

### GraphQL Integration
```javascript
class GraphQLIntegration {
    defineSchema() {
        return `
            type Video {
                id: ID!
                title: String!
                clips: [Clip!]!
                aiAnalysis: AIAnalysis!
                processingStatus: ProcessingStatus!
            }
            
            type Clip {
                id: ID!
                startTime: Float!
                endTime: Float!
                viralScore: Float!
                tags: [String!]!
            }
            
            type Query {
                video(id: ID!): Video
                videos(filter: VideoFilter, pagination: PaginationInput): VideoConnection!
                clipSuggestions(videoId: ID!, platform: Platform!): [Clip!]!
            }
            
            type Mutation {
                uploadVideo(input: VideoUploadInput!): Video!
                generateClips(videoId: ID!, preferences: ClipPreferences): [Clip!]!
                exportClip(clipId: ID!, format: ExportFormat!): ExportJob!
            }
            
            type Subscription {
                processingProgress(videoId: ID!): ProcessingProgress!
                clipReady(videoId: ID!): Clip!
            }
        `;
    }
}
```

## Service Orchestration

### Microservices Communication
```python
class ServiceMesh:
    def __init__(self):
        self.services = {
            'video_processor': VideoProcessorService(),
            'ai_orchestrator': AIOrchestratorService(),
            'clip_generator': ClipGeneratorService(),
            'export_service': ExportService(),
            'notification_service': NotificationService()
        }
        
        self.communication = {
            'sync': RESTClient(),
            'async': MessageQueue(),
            'streaming': gRPCClient()
        }
    
    def orchestrate_workflow(self, workflow_definition):
        """Orchestrate complex multi-service workflows"""
        
        saga = DistributedSaga(workflow_definition)
        
        for step in workflow_definition.steps:
            service = self.services[step.service]
            
            # Execute with compensation
            result = saga.execute_step(
                service=service,
                action=step.action,
                compensation=step.compensation
            )
            
            # Handle inter-service communication
            if step.requires_coordination:
                self.coordinate_services(step, result)
        
        return saga.complete()
```

### Event-Driven Architecture
```javascript
const eventDrivenArchitecture = {
    eventBus: {
        publish(event) {
            // Publish to all interested services
            const subscribers = this.getSubscribers(event.type);
            
            for (const subscriber of subscribers) {
                this.deliver(event, subscriber);
            }
        },
        
        subscribe(eventType, handler) {
            this.subscriptions[eventType] = this.subscriptions[eventType] || [];
            this.subscriptions[eventType].push(handler);
        }
    },
    
    events: {
        'video.uploaded': ['ai_orchestrator', 'notification_service'],
        'processing.started': ['status_tracker', 'websocket_service'],
        'clips.generated': ['export_service', 'notification_service'],
        'export.completed': ['cdn_service', 'notification_service']
    }
};
```

## Data Integration

### ETL Pipeline Design
```python
class DataIntegrationPipeline:
    def build_etl_pipeline(self, source, destination):
        """Build ETL pipeline for data integration"""
        
        pipeline = ETLPipeline()
        
        # Extract stage
        pipeline.add_extractor(
            self.create_extractor(source)
        )
        
        # Transform stage
        pipeline.add_transformers([
            DataValidator(),
            SchemaMapper(source.schema, destination.schema),
            DataEnricher(),
            DataCleaner()
        ])
        
        # Load stage
        pipeline.add_loader(
            self.create_loader(destination)
        )
        
        # Error handling
        pipeline.on_error(self.handle_etl_error)
        
        return pipeline
```

### Real-time Data Sync
```javascript
class RealTimeDataSync {
    constructor() {
        this.syncChannels = new Map();
        this.conflictResolver = new ConflictResolver();
    }
    
    establishSync(source, target, options = {}) {
        const channel = {
            source,
            target,
            strategy: options.strategy || 'eventual_consistency',
            conflictResolution: options.conflictResolution || 'last_write_wins',
            filters: options.filters || []
        };
        
        // Setup change detection
        source.onChange((change) => {
            this.propagateChange(channel, change);
        });
        
        // Setup bidirectional sync if needed
        if (options.bidirectional) {
            target.onChange((change) => {
                this.propagateChange(
                    { ...channel, source: target, target: source },
                    change
                );
            });
        }
        
        this.syncChannels.set(`${source.id}-${target.id}`, channel);
    }
}
```

## Integration Testing

### Contract Testing
```python
def implement_contract_testing():
    """Implement consumer-driven contract testing"""
    
    contracts = {
        'video_processor': {
            'consumers': ['web_app', 'mobile_app'],
            'provider': 'video_api',
            'contracts': load_pact_files()
        }
    }
    
    for service, config in contracts.items():
        # Verify provider meets contracts
        verify_provider_contracts(
            provider=config['provider'],
            contracts=config['contracts']
        )
        
        # Generate stubs for consumers
        generate_consumer_stubs(
            consumers=config['consumers'],
            contracts=config['contracts']
        )
```

## Monitoring & Observability

### Integration Health Monitoring
```javascript
const integrationMonitoring = {
    metrics: {
        latency: new Histogram('integration_latency_ms'),
        throughput: new Counter('integration_requests_total'),
        errors: new Counter('integration_errors_total'),
        saturation: new Gauge('integration_queue_depth')
    },
    
    healthChecks: {
        async checkAPIHealth(endpoint) {
            const start = Date.now();
            try {
                const response = await fetch(`${endpoint}/health`);
                const latency = Date.now() - start;
                
                this.metrics.latency.observe(latency);
                
                return {
                    status: response.ok ? 'healthy' : 'unhealthy',
                    latency,
                    statusCode: response.status
                };
            } catch (error) {
                this.metrics.errors.inc();
                return {
                    status: 'unhealthy',
                    error: error.message
                };
            }
        }
    }
};
```

## Integration Points

### Agent Collaboration
- **Lead Architect**: Integration architecture design
- **Security Officer**: Secure communication protocols
- **Performance Optimizer**: Integration performance tuning
- **DevOps Engineer**: Deployment and infrastructure

### Auriel AI Integration Map
```python
class AurielIntegrationMap:
    def __init__(self):
        self.integrations = {
            'internal': {
                'ai_systems': self.map_ai_system_integrations(),
                'services': self.map_service_integrations(),
                'databases': self.map_database_integrations()
            },
            'external': {
                'platforms': self.map_platform_integrations(),
                'analytics': self.map_analytics_integrations(),
                'storage': self.map_storage_integrations()
            }
        }
    
    def visualize_integration_map(self):
        """Generate visual integration architecture"""
        return generate_architecture_diagram(self.integrations)
```

## Best Practices

### Integration Patterns
```yaml
integration_patterns:
  synchronous:
    - request_response
    - remote_procedure_call
    
  asynchronous:
    - message_queue
    - publish_subscribe
    - event_streaming
    
  data_integration:
    - shared_database
    - data_replication
    - event_sourcing
    
  api_gateway:
    - authentication
    - rate_limiting
    - request_routing
    - response_aggregation
```

### Error Handling
```python
class IntegrationErrorHandler:
    def handle_integration_error(self, error, context):
        """Comprehensive error handling for integrations"""
        
        strategy = self.determine_strategy(error)
        
        if strategy == 'retry':
            return self.retry_with_backoff(context)
        elif strategy == 'circuit_break':
            return self.activate_circuit_breaker(context)
        elif strategy == 'fallback':
            return self.execute_fallback(context)
        elif strategy == 'compensate':
            return self.trigger_compensation(context)
        else:
            return self.escalate_error(error, context)
```