"""
ELK Stack Integration for Log Analysis (Checkpoint 6.3)
Phase 6 Infrastructure - Claude #4

Elasticsearch, Logstash, and Kibana integration for comprehensive log analysis
and real-time log monitoring across all Auriel AI systems.
"""

import asyncio
import json
import logging
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from collections import deque, defaultdict
import sqlite3
import gzip
import os

logger = logging.getLogger(__name__)


@dataclass
class LogEntry:
    """Structured log entry"""
    timestamp: float
    level: str
    source: str  # Which Claude instance/system
    component: str  # Which component (model, api, gui, etc.)
    message: str
    metadata: Dict[str, Any]
    trace_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    def to_elasticsearch(self) -> Dict:
        """Convert to Elasticsearch document format"""
        return {
            "@timestamp": datetime.fromtimestamp(self.timestamp).isoformat(),
            "level": self.level,
            "source": self.source,
            "component": self.component, 
            "message": self.message,
            "metadata": self.metadata,
            "trace_id": self.trace_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "raw_timestamp": self.timestamp
        }


class LogProcessor:
    """Process and parse logs from various sources"""
    
    def __init__(self):
        self.processors = {}
        self.setup_default_processors()
        
    def setup_default_processors(self):
        """Setup default log processors for different sources"""
        
        # Python application logs
        self.processors['python'] = self._process_python_log
        
        # Model inference logs  
        self.processors['model'] = self._process_model_log
        
        # GUI interaction logs
        self.processors['gui'] = self._process_gui_log
        
        # System/infrastructure logs
        self.processors['system'] = self._process_system_log
        
        # API request logs
        self.processors['api'] = self._process_api_log
        
    def _process_python_log(self, raw_log: str, source: str) -> Optional[LogEntry]:
        """Process Python application log"""
        try:
            # Example format: "2024-01-15 10:30:15 [INFO] component: message"
            parts = raw_log.strip().split(' ', 4)
            if len(parts) < 5:
                return None
                
            timestamp_str = f"{parts[0]} {parts[1]}"
            level = parts[2].strip('[]')
            component = parts[3].rstrip(':')
            message = parts[4]
            
            timestamp = datetime.fromisoformat(timestamp_str.replace(' ', 'T')).timestamp()
            
            return LogEntry(
                timestamp=timestamp,
                level=level,
                source=source,
                component=component,
                message=message,
                metadata={"log_type": "python_app"}
            )
            
        except Exception as e:
            logger.error(f"Error processing Python log: {e}")
            return None
            
    def _process_model_log(self, raw_log: str, source: str) -> Optional[LogEntry]:
        """Process model inference log"""
        try:
            # Try to parse as JSON first
            if raw_log.strip().startswith('{'):
                data = json.loads(raw_log)
                return LogEntry(
                    timestamp=data.get('timestamp', time.time()),
                    level=data.get('level', 'INFO'),
                    source=source,
                    component=data.get('model_id', 'unknown_model'),
                    message=data.get('message', ''),
                    metadata={
                        "inference_latency": data.get('latency_ms'),
                        "accuracy": data.get('accuracy'),
                        "input_size": data.get('input_size'),
                        "log_type": "model_inference"
                    },
                    trace_id=data.get('trace_id')
                )
            else:
                # Fallback to text processing
                return LogEntry(
                    timestamp=time.time(),
                    level='INFO',
                    source=source,
                    component='model',
                    message=raw_log,
                    metadata={"log_type": "model_text"}
                )
                
        except Exception as e:
            logger.error(f"Error processing model log: {e}")
            return None
            
    def _process_gui_log(self, raw_log: str, source: str) -> Optional[LogEntry]:
        """Process GUI interaction log"""
        try:
            # GUI logs often contain user interactions
            if raw_log.strip().startswith('{'):
                data = json.loads(raw_log)
                return LogEntry(
                    timestamp=data.get('timestamp', time.time()),
                    level=data.get('level', 'INFO'),
                    source=source,
                    component=data.get('component', 'gui'),
                    message=data.get('action', ''),
                    metadata={
                        "user_action": data.get('action'),
                        "element": data.get('element'),
                        "screen": data.get('screen'),
                        "log_type": "gui_interaction"
                    },
                    user_id=data.get('user_id'),
                    session_id=data.get('session_id')
                )
            else:
                return LogEntry(
                    timestamp=time.time(),
                    level='INFO',
                    source=source,
                    component='gui',
                    message=raw_log,
                    metadata={"log_type": "gui_text"}
                )
                
        except Exception as e:
            logger.error(f"Error processing GUI log: {e}")
            return None
            
    def _process_system_log(self, raw_log: str, source: str) -> Optional[LogEntry]:
        """Process system/infrastructure log"""
        try:
            # System logs are often in syslog format
            parts = raw_log.split(' ', 5)
            if len(parts) >= 6:
                timestamp_str = f"{parts[0]} {parts[1]} {parts[2]}"
                host = parts[3]
                process = parts[4]
                message = parts[5]
                
                return LogEntry(
                    timestamp=time.time(),  # Would need proper timestamp parsing
                    level='INFO',
                    source=source,
                    component='system',
                    message=message,
                    metadata={
                        "host": host,
                        "process": process,
                        "log_type": "system"
                    }
                )
            else:
                return LogEntry(
                    timestamp=time.time(),
                    level='INFO', 
                    source=source,
                    component='system',
                    message=raw_log,
                    metadata={"log_type": "system_raw"}
                )
                
        except Exception as e:
            logger.error(f"Error processing system log: {e}")
            return None
            
    def _process_api_log(self, raw_log: str, source: str) -> Optional[LogEntry]:
        """Process API request log"""
        try:
            # API logs often in access log format or JSON
            if raw_log.strip().startswith('{'):
                data = json.loads(raw_log)
                return LogEntry(
                    timestamp=data.get('timestamp', time.time()),
                    level=data.get('level', 'INFO'),
                    source=source,
                    component='api',
                    message=f"{data.get('method', 'GET')} {data.get('path', '/')}",
                    metadata={
                        "method": data.get('method'),
                        "path": data.get('path'),
                        "status_code": data.get('status_code'),
                        "response_time": data.get('response_time'),
                        "user_agent": data.get('user_agent'),
                        "log_type": "api_request"
                    },
                    trace_id=data.get('trace_id'),
                    user_id=data.get('user_id')
                )
            else:
                # Parse common log format: IP - - [timestamp] "method path protocol" status size
                import re
                match = re.match(r'(\S+) \S+ \S+ \[(.*?)\] "(\S+) (\S+) \S+" (\d+) (\d+)', raw_log)
                if match:
                    ip, timestamp_str, method, path, status, size = match.groups()
                    return LogEntry(
                        timestamp=time.time(),
                        level='INFO',
                        source=source,
                        component='api',
                        message=f"{method} {path}",
                        metadata={
                            "ip": ip,
                            "method": method,
                            "path": path,
                            "status_code": int(status),
                            "response_size": int(size),
                            "log_type": "api_access"
                        }
                    )
                    
        except Exception as e:
            logger.error(f"Error processing API log: {e}")
            return None
            
    def process_log(self, raw_log: str, source: str, log_type: str = 'python') -> Optional[LogEntry]:
        """Process a raw log entry"""
        processor = self.processors.get(log_type, self._process_python_log)
        return processor(raw_log, source)


class ElasticsearchClient:
    """Simplified Elasticsearch client (mock implementation for development)"""
    
    def __init__(self, host: str = "localhost", port: int = 9200):
        self.host = host
        self.port = port
        self.connected = False
        self.documents = defaultdict(list)  # Mock storage
        
    async def connect(self):
        """Connect to Elasticsearch"""
        try:
            # In real implementation, would connect to actual Elasticsearch
            self.connected = True
            logger.info(f"Connected to Elasticsearch at {self.host}:{self.port}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            return False
            
    async def create_index(self, index_name: str, mapping: Dict = None):
        """Create an index with optional mapping"""
        if mapping is None:
            mapping = {
                "mappings": {
                    "properties": {
                        "@timestamp": {"type": "date"},
                        "level": {"type": "keyword"},
                        "source": {"type": "keyword"},
                        "component": {"type": "keyword"},
                        "message": {"type": "text"},
                        "metadata": {"type": "object"},
                        "trace_id": {"type": "keyword"},
                        "user_id": {"type": "keyword"},
                        "session_id": {"type": "keyword"}
                    }
                }
            }
            
        logger.info(f"Created index: {index_name}")
        return True
        
    async def index_document(self, index_name: str, document: Dict, doc_id: str = None):
        """Index a document"""
        if not self.connected:
            await self.connect()
            
        # Mock implementation - store in memory
        self.documents[index_name].append(document)
        logger.debug(f"Indexed document to {index_name}: {doc_id}")
        return True
        
    async def bulk_index(self, index_name: str, documents: List[Dict]):
        """Bulk index documents"""
        if not self.connected:
            await self.connect()
            
        self.documents[index_name].extend(documents)
        logger.info(f"Bulk indexed {len(documents)} documents to {index_name}")
        return True
        
    async def search(self, index_name: str, query: Dict, size: int = 10) -> Dict:
        """Search documents"""
        # Mock implementation
        docs = self.documents.get(index_name, [])
        return {
            "hits": {
                "total": {"value": len(docs)},
                "hits": [{"_source": doc} for doc in docs[-size:]]
            }
        }


class LogstashProcessor:
    """Logstash-style log processing pipeline"""
    
    def __init__(self):
        self.filters = []
        self.outputs = []
        
    def add_filter(self, filter_func: callable):
        """Add a processing filter"""
        self.filters.append(filter_func)
        
    def add_output(self, output_func: callable):
        """Add an output destination"""
        self.outputs.append(output_func)
        
    async def process_pipeline(self, log_entry: LogEntry) -> LogEntry:
        """Process log through all filters"""
        processed = log_entry
        
        for filter_func in self.filters:
            try:
                processed = await filter_func(processed)
                if processed is None:
                    return None  # Filter dropped the log
            except Exception as e:
                logger.error(f"Error in filter: {e}")
                
        return processed
        
    async def send_to_outputs(self, log_entry: LogEntry):
        """Send processed log to all outputs"""
        for output_func in self.outputs:
            try:
                await output_func(log_entry)
            except Exception as e:
                logger.error(f"Error in output: {e}")


class KibanaIntegration:
    """Kibana dashboard and visualization integration"""
    
    @staticmethod
    def generate_system_logs_dashboard() -> Dict:
        """Generate dashboard for system logs"""
        return {
            "version": "8.0.0",
            "objects": [
                {
                    "id": "auriel-system-logs",
                    "type": "dashboard",
                    "attributes": {
                        "title": "Auriel AI System Logs",
                        "hits": 0,
                        "description": "System-wide log analysis for Auriel AI",
                        "panelsJSON": json.dumps([
                            {
                                "id": "log-levels-pie",
                                "type": "visualization",
                                "gridData": {"x": 0, "y": 0, "w": 24, "h": 15}
                            },
                            {
                                "id": "logs-timeline", 
                                "type": "visualization",
                                "gridData": {"x": 24, "y": 0, "w": 24, "h": 15}
                            },
                            {
                                "id": "error-logs-table",
                                "type": "search",
                                "gridData": {"x": 0, "y": 15, "w": 48, "h": 20}
                            }
                        ]),
                        "timeRestore": False,
                        "kibanaSavedObjectMeta": {
                            "searchSourceJSON": json.dumps({
                                "query": {"query": "", "language": "kuery"},
                                "filter": []
                            })
                        }
                    }
                }
            ]
        }
        
    @staticmethod
    def generate_model_performance_dashboard() -> Dict:
        """Generate dashboard for model performance logs"""
        return {
            "version": "8.0.0",
            "objects": [
                {
                    "id": "auriel-model-performance",
                    "type": "dashboard", 
                    "attributes": {
                        "title": "Auriel AI Model Performance",
                        "description": "Model inference and performance logs",
                        "panelsJSON": json.dumps([
                            {
                                "id": "model-latency-chart",
                                "type": "visualization",
                                "gridData": {"x": 0, "y": 0, "w": 24, "h": 15}
                            },
                            {
                                "id": "model-accuracy-trend",
                                "type": "visualization", 
                                "gridData": {"x": 24, "y": 0, "w": 24, "h": 15}
                            },
                            {
                                "id": "model-errors-table",
                                "type": "search",
                                "gridData": {"x": 0, "y": 15, "w": 48, "h": 20}
                            }
                        ])
                    }
                }
            ]
        }
        
    @staticmethod
    def generate_user_activity_dashboard() -> Dict:
        """Generate dashboard for user activity logs"""
        return {
            "version": "8.0.0",
            "objects": [
                {
                    "id": "auriel-user-activity",
                    "type": "dashboard",
                    "attributes": {
                        "title": "Auriel AI User Activity",
                        "description": "User interactions and API usage",
                        "panelsJSON": json.dumps([
                            {
                                "id": "user-sessions-timeline",
                                "type": "visualization",
                                "gridData": {"x": 0, "y": 0, "w": 48, "h": 15}
                            },
                            {
                                "id": "api-endpoints-usage",
                                "type": "visualization",
                                "gridData": {"x": 0, "y": 15, "w": 24, "h": 15}
                            },
                            {
                                "id": "gui-interactions-heatmap",
                                "type": "visualization",
                                "gridData": {"x": 24, "y": 15, "w": 24, "h": 15}
                            }
                        ])
                    }
                }
            ]
        }


class LogAnalyzer:
    """Advanced log analysis and anomaly detection"""
    
    def __init__(self):
        self.log_buffer = deque(maxlen=10000)
        self.patterns = {}
        self.anomaly_thresholds = {
            'error_rate': 0.05,  # 5% error rate threshold
            'latency_spike': 2.0,  # 2x normal latency
            'volume_spike': 3.0   # 3x normal volume
        }
        
    def add_log(self, log_entry: LogEntry):
        """Add log entry for analysis"""
        self.log_buffer.append(log_entry)
        
    def detect_anomalies(self, time_window_minutes: int = 5) -> List[Dict]:
        """Detect anomalies in recent logs"""
        anomalies = []
        current_time = time.time()
        cutoff_time = current_time - (time_window_minutes * 60)
        
        # Get recent logs
        recent_logs = [log for log in self.log_buffer if log.timestamp >= cutoff_time]
        
        if not recent_logs:
            return anomalies
            
        # Analyze error rate
        error_count = sum(1 for log in recent_logs if log.level in ['ERROR', 'CRITICAL'])
        error_rate = error_count / len(recent_logs)
        
        if error_rate > self.anomaly_thresholds['error_rate']:
            anomalies.append({
                'type': 'high_error_rate',
                'severity': 'critical' if error_rate > 0.1 else 'warning',
                'value': error_rate,
                'threshold': self.anomaly_thresholds['error_rate'],
                'description': f'Error rate of {error_rate:.2%} exceeds threshold'
            })
            
        # Analyze latency spikes (for model logs)
        model_logs = [log for log in recent_logs if log.component.startswith('model')]
        if model_logs:
            latencies = []
            for log in model_logs:
                if 'inference_latency' in log.metadata:
                    latencies.append(log.metadata['inference_latency'])
                    
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
                baseline_latency = 100  # ms - would be calculated from historical data
                
                if avg_latency > baseline_latency * self.anomaly_thresholds['latency_spike']:
                    anomalies.append({
                        'type': 'latency_spike',
                        'severity': 'warning',
                        'value': avg_latency,
                        'baseline': baseline_latency,
                        'description': f'Average latency {avg_latency:.1f}ms is {avg_latency/baseline_latency:.1f}x baseline'
                    })
                    
        # Analyze volume spikes
        log_volume = len(recent_logs)
        baseline_volume = 100  # logs per window - would be calculated from historical data
        
        if log_volume > baseline_volume * self.anomaly_thresholds['volume_spike']:
            anomalies.append({
                'type': 'volume_spike',
                'severity': 'warning',
                'value': log_volume,
                'baseline': baseline_volume,
                'description': f'Log volume {log_volume} is {log_volume/baseline_volume:.1f}x baseline'
            })
            
        return anomalies
        
    def get_log_patterns(self) -> Dict[str, Any]:
        """Analyze log patterns and trends"""
        if not self.log_buffer:
            return {}
            
        # Analyze by source
        source_counts = defaultdict(int)
        level_counts = defaultdict(int)
        component_counts = defaultdict(int)
        
        for log in self.log_buffer:
            source_counts[log.source] += 1
            level_counts[log.level] += 1
            component_counts[log.component] += 1
            
        return {
            'total_logs': len(self.log_buffer),
            'sources': dict(source_counts),
            'levels': dict(level_counts),
            'components': dict(component_counts),
            'time_range': {
                'start': min(log.timestamp for log in self.log_buffer),
                'end': max(log.timestamp for log in self.log_buffer)
            }
        }


class ELKStack:
    """
    Complete ELK Stack integration for Auriel AI log analysis.
    Provides centralized logging, processing, and analysis.
    """
    
    def __init__(self, elasticsearch_host: str = "localhost", elasticsearch_port: int = 9200):
        self.elasticsearch = ElasticsearchClient(elasticsearch_host, elasticsearch_port)
        self.logstash = LogstashProcessor()
        self.log_processor = LogProcessor()
        self.log_analyzer = LogAnalyzer()
        self.kibana = KibanaIntegration()
        
        self.running = False
        self.log_queue = asyncio.Queue()
        self.index_name = "auriel-ai-logs"
        
        # Setup processing pipeline
        self._setup_processing_pipeline()
        
    def _setup_processing_pipeline(self):
        """Setup Logstash processing pipeline"""
        
        # Add enrichment filter
        async def enrich_filter(log_entry: LogEntry) -> LogEntry:
            """Enrich log entry with additional context"""
            if not log_entry.trace_id and log_entry.source.startswith('claude'):
                # Generate trace ID for Claude instances
                log_entry.trace_id = f"{log_entry.source}_{int(log_entry.timestamp)}"
                
            # Add geographic context if available
            if 'ip' in log_entry.metadata:
                log_entry.metadata['geo_location'] = 'US'  # Simplified
                
            return log_entry
            
        # Add anomaly detection filter
        async def anomaly_filter(log_entry: LogEntry) -> LogEntry:
            """Flag potential anomalies"""
            if log_entry.level in ['ERROR', 'CRITICAL']:
                log_entry.metadata['anomaly_candidate'] = True
                
            return log_entry
            
        self.logstash.add_filter(enrich_filter)
        self.logstash.add_filter(anomaly_filter)
        
        # Add Elasticsearch output
        async def elasticsearch_output(log_entry: LogEntry):
            """Send to Elasticsearch"""
            await self.elasticsearch.index_document(
                self.index_name,
                log_entry.to_elasticsearch()
            )
            
        # Add analyzer output
        async def analyzer_output(log_entry: LogEntry):
            """Send to analyzer"""
            self.log_analyzer.add_log(log_entry)
            
        self.logstash.add_output(elasticsearch_output)
        self.logstash.add_output(analyzer_output)
        
    async def initialize(self):
        """Initialize ELK stack"""
        try:
            # Connect to Elasticsearch
            await self.elasticsearch.connect()
            
            # Create indices
            await self.elasticsearch.create_index(self.index_name)
            
            # Start log processing
            self.running = True
            asyncio.create_task(self._log_processing_loop())
            
            logger.info("ELK Stack initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize ELK stack: {e}")
            raise
            
    async def _log_processing_loop(self):
        """Main log processing loop"""
        while self.running:
            try:
                # Get log from queue (with timeout)
                try:
                    raw_log_data = await asyncio.wait_for(self.log_queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                    
                # Process the log
                log_entry = self.log_processor.process_log(
                    raw_log_data['log'],
                    raw_log_data['source'],
                    raw_log_data.get('type', 'python')
                )
                
                if log_entry:
                    # Send through Logstash pipeline
                    processed = await self.logstash.process_pipeline(log_entry)
                    if processed:
                        await self.logstash.send_to_outputs(processed)
                        
            except Exception as e:
                logger.error(f"Error in log processing loop: {e}")
                await asyncio.sleep(1)
                
    async def ingest_log(self, raw_log: str, source: str, log_type: str = 'python'):
        """Ingest a raw log entry"""
        await self.log_queue.put({
            'log': raw_log,
            'source': source,
            'type': log_type
        })
        
    async def bulk_ingest_logs(self, logs: List[Dict]):
        """Bulk ingest multiple logs"""
        for log_data in logs:
            await self.log_queue.put(log_data)
            
    async def search_logs(self, query: str, time_range: Dict = None, 
                         source: str = None, level: str = None) -> Dict:
        """Search logs with filters"""
        es_query = {
            "query": {
                "bool": {
                    "must": [],
                    "filter": []
                }
            }
        }
        
        # Add text search
        if query:
            es_query["query"]["bool"]["must"].append({
                "multi_match": {
                    "query": query,
                    "fields": ["message", "component"]
                }
            })
            
        # Add filters
        if source:
            es_query["query"]["bool"]["filter"].append({
                "term": {"source": source}
            })
            
        if level:
            es_query["query"]["bool"]["filter"].append({
                "term": {"level": level}
            })
            
        if time_range:
            es_query["query"]["bool"]["filter"].append({
                "range": {
                    "@timestamp": time_range
                }
            })
            
        return await self.elasticsearch.search(self.index_name, es_query)
        
    def get_anomalies(self, time_window_minutes: int = 5) -> List[Dict]:
        """Get detected anomalies"""
        return self.log_analyzer.detect_anomalies(time_window_minutes)
        
    def get_log_patterns(self) -> Dict[str, Any]:
        """Get log analysis patterns"""
        return self.log_analyzer.get_log_patterns()
        
    def get_kibana_dashboards(self) -> Dict[str, Dict]:
        """Get Kibana dashboard configurations"""
        return {
            'system_logs': self.kibana.generate_system_logs_dashboard(),
            'model_performance': self.kibana.generate_model_performance_dashboard(),
            'user_activity': self.kibana.generate_user_activity_dashboard()
        }
        
    async def cleanup(self):
        """Cleanup ELK stack"""
        self.running = False
        logger.info("ELK Stack cleaned up")


# Integration APIs for other Claude instances
class LoggingAPI:
    """Simplified logging API for other Claude instances"""
    
    def __init__(self, elk_stack: ELKStack):
        self.elk_stack = elk_stack
        
    async def log_for_claude(self, claude_instance: str, level: str, component: str,
                           message: str, metadata: Dict = None):
        """Log entry for Claude instances"""
        log_entry = LogEntry(
            timestamp=time.time(),
            level=level.upper(),
            source=claude_instance,
            component=component,
            message=message,
            metadata=metadata or {}
        )
        
        # Send directly to pipeline (bypass raw log processing)
        processed = await self.elk_stack.logstash.process_pipeline(log_entry)
        if processed:
            await self.elk_stack.logstash.send_to_outputs(processed)
            
    async def log_model_performance_for_claude(self, claude_instance: str, model_id: str,
                                             latency_ms: float, accuracy: float = None,
                                             error: str = None):
        """Log model performance for Claude instances"""
        level = 'ERROR' if error else 'INFO'
        message = f"Model inference: {model_id}"
        if error:
            message += f" - Error: {error}"
            
        metadata = {
            'model_id': model_id,
            'inference_latency': latency_ms,
            'log_type': 'model_inference'
        }
        
        if accuracy is not None:
            metadata['accuracy'] = accuracy
            
        await self.log_for_claude(claude_instance, level, f"model_{model_id}", 
                                message, metadata)
        
    async def log_gui_interaction_for_claude(self, claude_instance: str, user_action: str,
                                           screen: str, element: str = None, 
                                           user_id: str = None):
        """Log GUI interactions for Claude instances"""
        log_entry = LogEntry(
            timestamp=time.time(),
            level='INFO',
            source=claude_instance,
            component='gui',
            message=f"User action: {user_action}",
            metadata={
                'user_action': user_action,
                'screen': screen,
                'element': element,
                'log_type': 'gui_interaction'
            },
            user_id=user_id
        )
        
        processed = await self.elk_stack.logstash.process_pipeline(log_entry)
        if processed:
            await self.elk_stack.logstash.send_to_outputs(processed)
            
    async def search_logs_for_claude(self, claude_instance: str, query: str = None,
                                   level: str = None, time_window_hours: int = 24) -> Dict:
        """Search logs for specific Claude instance"""
        time_range = {
            "gte": f"now-{time_window_hours}h",
            "lte": "now"
        }
        
        return await self.elk_stack.search_logs(
            query=query,
            time_range=time_range,
            source=claude_instance,
            level=level
        )


# Global ELK stack instance
_elk_stack = None
_logging_api = None

async def get_elk_stack() -> ELKStack:
    """Get global ELK stack instance"""
    global _elk_stack
    if _elk_stack is None:
        _elk_stack = ELKStack()
        await _elk_stack.initialize()
    return _elk_stack

async def get_logging_api() -> LoggingAPI:
    """Get logging API for Claude instances"""
    global _logging_api
    if _logging_api is None:
        elk = await get_elk_stack()
        _logging_api = LoggingAPI(elk)
    return _logging_api