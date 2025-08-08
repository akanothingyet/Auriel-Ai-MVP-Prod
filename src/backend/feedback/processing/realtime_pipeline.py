"""
Real-time feedback processing pipeline.
"""

from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import asyncio
import logging
from queue import Queue, Empty
from threading import Thread, Event
from collections import defaultdict
import time

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, FeedbackEntry, VideoClip
from ..processing.normalization import MetricNormalizer
from ..processing.platform_mapping import PlatformMetricMapper
from ..analytics.outlier_detection import OutlierDetector
from ..analytics.trend_analysis import TrendAnalyzer
from ..triggers.learning_triggers import LearningTriggerManager, TriggerType

logger = logging.getLogger(__name__)


class FeedbackProcessor:
    """Processes feedback in real-time."""
    
    def __init__(
        self,
        batch_size: int = 100,
        batch_timeout: float = 5.0,
        max_workers: int = 4
    ):
        """Initialize feedback processor.
        
        Args:
            batch_size: Maximum batch size
            batch_timeout: Maximum time to wait for batch (seconds)
            max_workers: Number of worker threads
        """
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        self.max_workers = max_workers
        
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Processing components
        self.normalizer = MetricNormalizer()
        self.platform_mapper = PlatformMetricMapper()
        self.outlier_detector = OutlierDetector()
        self.trend_analyzer = TrendAnalyzer()
        self.trigger_manager = LearningTriggerManager()
        
        # Processing queue
        self.processing_queue = Queue()
        self.workers = []
        self.shutdown_event = Event()
        
        # Metrics
        self.metrics = {
            'processed': 0,
            'failed': 0,
            'outliers_detected': 0,
            'triggers_fired': 0
        }
        
        # Callbacks
        self.callbacks = defaultdict(list)
    
    def start(self):
        """Start the processing pipeline."""
        self.shutdown_event.clear()
        
        # Start worker threads
        for i in range(self.max_workers):
            worker = Thread(
                target=self._worker,
                name=f"FeedbackWorker-{i}",
                daemon=True
            )
            worker.start()
            self.workers.append(worker)
        
        # Start batch processor
        self.batch_processor = Thread(
            target=self._batch_processor,
            name="BatchProcessor",
            daemon=True
        )
        self.batch_processor.start()
        
        self.logger.info(f"Started feedback processor with {self.max_workers} workers")
    
    def stop(self):
        """Stop the processing pipeline."""
        self.logger.info("Stopping feedback processor...")
        self.shutdown_event.set()
        
        # Wait for workers to finish
        for worker in self.workers:
            worker.join(timeout=5.0)
        
        self.logger.info("Feedback processor stopped")
    
    def process_feedback(self, feedback_data: Dict[str, Any]) -> None:
        """Add feedback to processing queue.
        
        Args:
            feedback_data: Feedback data to process
        """
        self.processing_queue.put({
            'type': 'feedback',
            'data': feedback_data,
            'timestamp': datetime.utcnow()
        })
    
    def process_metric(self, metric_data: Dict[str, Any]) -> None:
        """Add metric to processing queue.
        
        Args:
            metric_data: Metric data to process
        """
        self.processing_queue.put({
            'type': 'metric',
            'data': metric_data,
            'timestamp': datetime.utcnow()
        })
    
    def register_callback(
        self,
        event_type: str,
        callback: Callable[[Dict[str, Any]], None]
    ) -> None:
        """Register a callback for events.
        
        Args:
            event_type: Type of event ('outlier', 'trigger', 'trend', etc.)
            callback: Callback function
        """
        self.callbacks[event_type].append(callback)
    
    def _worker(self):
        """Worker thread for processing items."""
        batch = []
        last_batch_time = time.time()
        
        while not self.shutdown_event.is_set():
            try:
                # Get item from queue
                item = self.processing_queue.get(timeout=0.1)
                batch.append(item)
                
                # Process batch if full or timeout
                if len(batch) >= self.batch_size or \
                   time.time() - last_batch_time > self.batch_timeout:
                    if batch:
                        self._process_batch(batch)
                        batch = []
                        last_batch_time = time.time()
                        
            except Empty:
                # Process any remaining items
                if batch and time.time() - last_batch_time > self.batch_timeout:
                    self._process_batch(batch)
                    batch = []
                    last_batch_time = time.time()
            except Exception as e:
                self.logger.error(f"Worker error: {e}")
                self.metrics['failed'] += len(batch)
                batch = []
    
    def _batch_processor(self):
        """Batch processor for periodic tasks."""
        while not self.shutdown_event.is_set():
            try:
                # Check triggers every minute
                self._check_triggers()
                
                # Analyze trends every 5 minutes
                if int(time.time()) % 300 == 0:
                    self._analyze_trends()
                
                # Sleep
                self.shutdown_event.wait(60)
                
            except Exception as e:
                self.logger.error(f"Batch processor error: {e}")
    
    def _process_batch(self, batch: List[Dict[str, Any]]) -> None:
        """Process a batch of items."""
        metrics_to_process = []
        feedback_to_process = []
        
        # Separate by type
        for item in batch:
            if item['type'] == 'metric':
                metrics_to_process.append(item['data'])
            elif item['type'] == 'feedback':
                feedback_to_process.append(item['data'])
        
        # Process metrics
        if metrics_to_process:
            self._process_metrics_batch(metrics_to_process)
        
        # Process feedback
        if feedback_to_process:
            self._process_feedback_batch(feedback_to_process)
        
        self.metrics['processed'] += len(batch)
    
    def _process_metrics_batch(self, metrics: List[Dict[str, Any]]) -> None:
        """Process a batch of metrics."""
        try:
            with get_session() as session:
                for metric_data in metrics:
                    try:
                        # Normalize metric
                        platform = metric_data['platform']
                        metric_type = metric_data['metric_type']
                        value = metric_data['value']
                        
                        normalized_value = self.normalizer.normalize_metric(
                            value, metric_type, platform
                        )
                        
                        # Check for outliers
                        is_outlier = self.outlier_detector.real_time_outlier_check(
                            metric_data['video_clip_id'],
                            platform,
                            metric_type,
                            value
                        )
                        
                        if is_outlier['is_outlier']:
                            self.metrics['outliers_detected'] += 1
                            self._fire_callbacks('outlier', {
                                'metric_data': metric_data,
                                'outlier_info': is_outlier
                            })
                        
                        # Store normalized value
                        if 'metric_id' in metric_data:
                            metric = session.query(PerformanceMetric).filter_by(
                                id=metric_data['metric_id']
                            ).first()
                            if metric:
                                metric.normalized_value = normalized_value
                                metric.is_normalized = True
                        
                    except Exception as e:
                        self.logger.error(f"Error processing metric: {e}")
                        self.metrics['failed'] += 1
                
                session.commit()
                
        except Exception as e:
            self.logger.error(f"Batch metric processing failed: {e}")
            self.metrics['failed'] += len(metrics)
    
    def _process_feedback_batch(self, feedback_items: List[Dict[str, Any]]) -> None:
        """Process a batch of feedback."""
        try:
            # Aggregate ratings by clip
            clip_ratings = defaultdict(list)
            
            for feedback in feedback_items:
                if 'video_clip_id' in feedback and 'rating' in feedback:
                    clip_ratings[feedback['video_clip_id']].append(feedback['rating'])
            
            # Check for significant rating changes
            for clip_id, ratings in clip_ratings.items():
                avg_rating = sum(ratings) / len(ratings)
                
                # Check historical average
                with get_session() as session:
                    historical = session.query(
                        func.avg(FeedbackEntry.rating)
                    ).filter(
                        FeedbackEntry.video_clip_id == clip_id
                    ).scalar()
                    
                    if historical and abs(avg_rating - historical) > 2:
                        self._fire_callbacks('rating_change', {
                            'video_clip_id': clip_id,
                            'new_average': avg_rating,
                            'historical_average': historical,
                            'change': avg_rating - historical
                        })
            
        except Exception as e:
            self.logger.error(f"Batch feedback processing failed: {e}")
            self.metrics['failed'] += len(feedback_items)
    
    def _check_triggers(self) -> None:
        """Check and fire learning triggers."""
        try:
            triggered = self.trigger_manager.check_all_triggers()
            
            for trigger_info in triggered:
                # Fire trigger
                job_id = self.trigger_manager.fire_trigger(
                    trigger_info['name'],
                    trigger_info['reason'],
                    callback=self._trigger_callback
                )
                
                self.metrics['triggers_fired'] += 1
                
                # Notify callbacks
                self._fire_callbacks('trigger', {
                    'trigger_name': trigger_info['name'],
                    'trigger_type': trigger_info['type'],
                    'reason': trigger_info['reason'],
                    'job_id': job_id
                })
                
        except Exception as e:
            self.logger.error(f"Trigger checking failed: {e}")
    
    def _analyze_trends(self) -> None:
        """Analyze trends in metrics."""
        try:
            # Find trending metrics
            trending = self.trend_analyzer.identify_trending_metrics(
                min_samples=20,
                time_window_days=7,
                trend_threshold=0.6
            )
            
            for trend_info in trending:
                self._fire_callbacks('trend', {
                    'platform': trend_info['platform'],
                    'metric_type': trend_info['metric_type'],
                    'trend_analysis': trend_info['trend_analysis'],
                    'trend_score': trend_info['trend_score']
                })
                
        except Exception as e:
            self.logger.error(f"Trend analysis failed: {e}")
    
    def _trigger_callback(
        self,
        job_id: str,
        trigger_name: str,
        reason: str
    ) -> None:
        """Callback for learning triggers."""
        self.logger.info(f"Learning triggered: {trigger_name} - {reason}")
        
        # Here you would integrate with the ML learning system
        # For now, just log the event
        self._fire_callbacks('learning_triggered', {
            'job_id': job_id,
            'trigger_name': trigger_name,
            'reason': reason,
            'timestamp': datetime.utcnow()
        })
    
    def _fire_callbacks(
        self,
        event_type: str,
        event_data: Dict[str, Any]
    ) -> None:
        """Fire callbacks for an event."""
        for callback in self.callbacks.get(event_type, []):
            try:
                callback(event_data)
            except Exception as e:
                self.logger.error(f"Callback error for {event_type}: {e}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get processing metrics."""
        return {
            'processed': self.metrics['processed'],
            'failed': self.metrics['failed'],
            'outliers_detected': self.metrics['outliers_detected'],
            'triggers_fired': self.metrics['triggers_fired'],
            'queue_size': self.processing_queue.qsize(),
            'workers_active': sum(1 for w in self.workers if w.is_alive())
        }


class AsyncFeedbackProcessor:
    """Asynchronous version of the feedback processor."""
    
    def __init__(self, batch_size: int = 100, batch_timeout: float = 5.0):
        """Initialize async feedback processor."""
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Components
        self.processor = FeedbackProcessor(batch_size, batch_timeout)
        
        # Async queue
        self.async_queue = asyncio.Queue()
        self.processing_task = None
    
    async def start(self):
        """Start async processing."""
        self.processor.start()
        self.processing_task = asyncio.create_task(self._process_async())
        self.logger.info("Started async feedback processor")
    
    async def stop(self):
        """Stop async processing."""
        if self.processing_task:
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass
        
        self.processor.stop()
        self.logger.info("Stopped async feedback processor")
    
    async def process_feedback(self, feedback_data: Dict[str, Any]) -> None:
        """Process feedback asynchronously."""
        await self.async_queue.put({
            'type': 'feedback',
            'data': feedback_data
        })
    
    async def process_metric(self, metric_data: Dict[str, Any]) -> None:
        """Process metric asynchronously."""
        await self.async_queue.put({
            'type': 'metric',
            'data': metric_data
        })
    
    async def _process_async(self):
        """Async processing loop."""
        batch = []
        
        while True:
            try:
                # Get items with timeout
                item = await asyncio.wait_for(
                    self.async_queue.get(),
                    timeout=self.batch_timeout
                )
                batch.append(item)
                
                # Process batch if full
                if len(batch) >= self.batch_size:
                    await self._process_batch_async(batch)
                    batch = []
                    
            except asyncio.TimeoutError:
                # Process any remaining items
                if batch:
                    await self._process_batch_async(batch)
                    batch = []
            except Exception as e:
                self.logger.error(f"Async processing error: {e}")
                batch = []
    
    async def _process_batch_async(self, batch: List[Dict[str, Any]]) -> None:
        """Process batch asynchronously."""
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        
        for item in batch:
            if item['type'] == 'feedback':
                await loop.run_in_executor(
                    None,
                    self.processor.process_feedback,
                    item['data']
                )
            elif item['type'] == 'metric':
                await loop.run_in_executor(
                    None,
                    self.processor.process_metric,
                    item['data']
                )


# Import sqlalchemy func
from sqlalchemy import func