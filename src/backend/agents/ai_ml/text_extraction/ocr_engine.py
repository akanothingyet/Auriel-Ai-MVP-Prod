"""
PaddleOCR Text Extraction Engine - Checkpoint 9.6
Comprehensive OCR system with 80+ language support, scene text recognition,
handwriting detection, and table structure analysis.
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any, Union
import numpy as np
import cv2
from PIL import Image
import json
import xml.etree.ElementTree as ET

try:
    import paddleocr
    from paddleocr import PaddleOCR
    PADDLEOCR_AVAILABLE = True
except ImportError:
    PADDLEOCR_AVAILABLE = False
    logging.warning("PaddleOCR not available. Install with: pip install paddleocr")

from .text_extraction_models import (
    TextExtractionRequest, TextExtractionResult, BatchTextExtractionResult,
    DetectedText, TextLine, TextWord, TextBoundingBox, TableStructure,
    HandwritingResult, LanguageDetectionResult, SupportedLanguage,
    TextOrientation, TextType, PADDLEOCR_MODELS, LANGUAGE_MAPPINGS,
    DEFAULT_TEXT_EXTRACTION_CONFIG
)
from .language_detector import LanguageDetector
from .table_recognizer import TableStructureRecognizer  
from .handwriting_recognizer import HandwritingRecognizer
from .scene_text_detector import SceneTextDetector

logger = logging.getLogger(__name__)


class TextExtractionEngine:
    """
    Advanced Text Extraction Engine using PaddleOCR
    
    Features:
    - 80+ language support with automatic detection
    - Scene text and handwriting recognition
    - Table structure analysis
    - GPU acceleration support
    - Batch processing capabilities
    - Real-time processing optimization
    """
    
    def __init__(
        self,
        model_name: str = "multilingual",
        use_gpu: bool = True,
        languages: List[str] = None,
        confidence_threshold: float = 0.5,
        **kwargs
    ):
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.confidence_threshold = confidence_threshold
        self.languages = languages or ["en"]
        
        # Component engines
        self.ocr_engine = None
        self.language_detector = LanguageDetector()
        self.table_recognizer = TableStructureRecognizer()
        self.handwriting_recognizer = HandwritingRecognizer()
        self.scene_text_detector = SceneTextDetector()
        
        # Performance tracking
        self.detection_times = []
        self.recognition_times = []
        self.total_processed = 0
        
        # Configuration
        self.config = {**DEFAULT_TEXT_EXTRACTION_CONFIG, **kwargs}
        self.model_config = PADDLEOCR_MODELS.get(model_name, PADDLEOCR_MODELS["multilingual"])
        
        self.initialized = False
        
    async def initialize(self) -> None:
        """Initialize the PaddleOCR engine and component systems"""
        if not PADDLEOCR_AVAILABLE:
            raise RuntimeError("PaddleOCR is not available. Please install with: pip install paddleocr")
            
        try:
            logger.info(f"Initializing PaddleOCR engine with model: {self.model_name}")
            
            # Initialize main OCR engine
            self.ocr_engine = PaddleOCR(
                use_gpu=self.use_gpu,
                lang=self.languages[0] if self.languages else "en",
                use_angle_cls=self.config.get("use_angle_cls", True),
                use_direction_classify=self.config.get("use_direction_classify", True),
                det_algorithm=self.config.get("det_algorithm", "DB"),
                rec_algorithm=self.config.get("rec_algorithm", "SVTR_LCNet"),
                cls_algorithm=self.config.get("cls_algorithm", "MV3"),
                show_log=self.config.get("show_log", False),
                max_text_length=self.config.get("max_text_length", 25000)
            )
            
            # Initialize component engines
            await self.language_detector.initialize()
            await self.table_recognizer.initialize(use_gpu=self.use_gpu)
            await self.handwriting_recognizer.initialize(use_gpu=self.use_gpu)
            await self.scene_text_detector.initialize(use_gpu=self.use_gpu)
            
            self.initialized = True
            logger.info(f"Text extraction engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize text extraction engine: {e}")
            raise
    
    async def extract_text_comprehensive(
        self,
        request: TextExtractionRequest
    ) -> TextExtractionResult:
        """
        Comprehensive text extraction with all features
        
        Args:
            request: TextExtractionRequest with input data and options
            
        Returns:
            TextExtractionResult with detected text, tables, and metadata
        """
        if not self.initialized:
            await self.initialize()
            
        start_time = time.time()
        
        try:
            # Load and preprocess image
            image = await self._load_image(request)
            if image is None:
                raise ValueError("Could not load image data")
                
            # Prepare result object
            result = TextExtractionResult(
                request_id=request.request_id,
                detected_texts=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                original_path=request.image_path,
                frame_number=request.frame_number,
                timestamp=request.timestamp,
                model_version=f"PaddleOCR-{self.model_name}",
                confidence_threshold=request.min_confidence
            )
            
            # Language detection (if enabled)
            if request.auto_detect_language:
                lang_detection = await self.language_detector.detect_language(image)
                result.language_detection = lang_detection
                if lang_detection.language in LANGUAGE_MAPPINGS:
                    primary_lang = LANGUAGE_MAPPINGS[lang_detection.language]
                    if primary_lang not in self.languages:
                        self.languages = [primary_lang] + self.languages
            
            # Main OCR extraction
            detection_start = time.time()
            ocr_results = await self._extract_text_paddleocr(image, request)
            detection_time = time.time() - detection_start
            
            # Process OCR results into structured format
            detected_texts = await self._process_ocr_results(ocr_results, image, request)
            result.detected_texts = detected_texts
            
            # Table structure recognition (if enabled)
            if request.extract_tables:
                tables = await self.table_recognizer.extract_tables(image, detected_texts)
                result.tables = tables
                
            # Handwriting recognition (if enabled)  
            if request.extract_handwriting:
                handwriting = await self.handwriting_recognizer.extract_handwriting(image, detected_texts)
                result.handwriting = handwriting
                
            # Scene text enhancement
            scene_texts = await self.scene_text_detector.enhance_scene_text(image, detected_texts)
            result.detected_texts.extend(scene_texts)
            
            # Calculate metrics
            result.processing_time = time.time() - start_time
            result.detection_fps = 1.0 / detection_time if detection_time > 0 else 0
            result.total_text_regions = len(result.detected_texts)
            result.total_characters = sum(len(text.text) for text in result.detected_texts)
            result.total_words = sum(text.word_count for text in result.detected_texts)
            result.total_lines = sum(text.line_count for text in result.detected_texts)
            
            if result.detected_texts:
                result.average_confidence = sum(text.confidence for text in result.detected_texts) / len(result.detected_texts)
                high_conf_count = sum(1 for text in result.detected_texts if text.confidence > 0.8)
                result.high_confidence_ratio = high_conf_count / len(result.detected_texts)
            
            # Update performance tracking
            self.detection_times.append(detection_time)
            self.total_processed += 1
            
            logger.info(f"Text extraction completed: {result.total_text_regions} regions, "
                       f"{result.total_characters} chars in {result.processing_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            # Return empty result with error info
            return TextExtractionResult(
                request_id=request.request_id,
                detected_texts=[],
                processing_time=time.time() - start_time,
                model_version=f"PaddleOCR-{self.model_name}-error"
            )
    
    async def extract_text_batch(
        self,
        requests: List[TextExtractionRequest],
        max_workers: int = 4
    ) -> BatchTextExtractionResult:
        """
        Process multiple text extraction requests in batch
        
        Args:
            requests: List of TextExtractionRequest objects
            max_workers: Maximum parallel workers
            
        Returns:
            BatchTextExtractionResult with all results and batch metrics
        """
        if not self.initialized:
            await self.initialize()
            
        start_time = time.time()
        batch_id = f"batch_{int(time.time())}"
        
        # Process requests in parallel with semaphore for resource control
        semaphore = asyncio.Semaphore(max_workers)
        
        async def process_single(request: TextExtractionRequest) -> Optional[TextExtractionResult]:
            async with semaphore:
                try:
                    return await self.extract_text_comprehensive(request)
                except Exception as e:
                    logger.error(f"Batch item {request.request_id} failed: {e}")
                    return None
        
        # Execute all requests
        results = await asyncio.gather(*[process_single(req) for req in requests])
        
        # Filter successful results
        successful_results = [r for r in results if r is not None]
        failed_count = len(results) - len(successful_results)
        
        total_time = time.time() - start_time
        avg_fps = len(requests) / total_time if total_time > 0 else 0
        
        return BatchTextExtractionResult(
            results=successful_results,
            total_processing_time=total_time,
            average_fps=avg_fps,
            successful_extractions=len(successful_results),
            failed_extractions=failed_count,
            batch_id=batch_id
        )
    
    async def extract_video_text(
        self,
        video_path: str,
        frame_interval: int = 30,
        max_frames: Optional[int] = None,
        progress_callback: Optional[callable] = None
    ) -> BatchTextExtractionResult:
        """
        Extract text from video frames
        
        Args:
            video_path: Path to video file
            frame_interval: Extract text every N frames
            max_frames: Maximum number of frames to process
            progress_callback: Optional callback for progress updates
            
        Returns:
            BatchTextExtractionResult with text from all processed frames
        """
        import cv2
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
            
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        frames_to_process = min(total_frames // frame_interval, max_frames or float('inf'))
        requests = []
        
        frame_num = 0
        processed_frames = 0
        
        while cap.isOpened() and (max_frames is None or processed_frames < max_frames):
            ret, frame = cap.read()
            if not ret:
                break
                
            if frame_num % frame_interval == 0:
                timestamp = frame_num / fps
                request = TextExtractionRequest(
                    request_id=f"video_frame_{frame_num}",
                    image_data=frame,
                    frame_number=frame_num,
                    timestamp=timestamp,
                    auto_detect_language=processed_frames == 0,  # Only detect on first frame
                    extract_tables=True,
                    extract_handwriting=False  # Usually not relevant for video
                )
                requests.append(request)
                processed_frames += 1
                
                if progress_callback:
                    progress = processed_frames / frames_to_process
                    progress_callback(progress)
                    
            frame_num += 1
            
        cap.release()
        
        logger.info(f"Extracted {len(requests)} frames from video for text analysis")
        return await self.extract_text_batch(requests)
    
    async def _load_image(self, request: TextExtractionRequest) -> Optional[np.ndarray]:
        """Load image from various input sources"""
        if request.image_data is not None:
            return request.image_data
            
        elif request.image_path:
            try:
                image = cv2.imread(request.image_path)
                if image is None:
                    # Try with PIL for additional format support
                    pil_image = Image.open(request.image_path)
                    image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                return image
            except Exception as e:
                logger.error(f"Could not load image {request.image_path}: {e}")
                return None
                
        elif request.video_path and request.frame_number is not None:
            try:
                cap = cv2.VideoCapture(request.video_path)
                cap.set(cv2.CAP_PROP_POS_FRAMES, request.frame_number)
                ret, frame = cap.read()
                cap.release()
                return frame if ret else None
            except Exception as e:
                logger.error(f"Could not extract frame {request.frame_number} from {request.video_path}: {e}")
                return None
        
        return None
    
    async def _extract_text_paddleocr(
        self, 
        image: np.ndarray, 
        request: TextExtractionRequest
    ) -> List[List]:
        """Extract text using PaddleOCR engine"""
        try:
            # Resize image if too large for performance
            if request.max_image_size and max(image.shape[:2]) > request.max_image_size:
                scale = request.max_image_size / max(image.shape[:2])
                new_height = int(image.shape[0] * scale)
                new_width = int(image.shape[1] * scale)
                image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            # Run PaddleOCR
            ocr_results = self.ocr_engine.ocr(image, cls=self.config.get("use_angle_cls", True))
            
            # PaddleOCR returns list of lists, flatten if needed
            if ocr_results and isinstance(ocr_results[0], list):
                return ocr_results[0] if ocr_results[0] else []
            return ocr_results or []
            
        except Exception as e:
            logger.error(f"PaddleOCR extraction failed: {e}")
            return []
    
    async def _process_ocr_results(
        self,
        ocr_results: List[List],
        image: np.ndarray,
        request: TextExtractionRequest
    ) -> List[DetectedText]:
        """Process raw OCR results into structured DetectedText objects"""
        detected_texts = []
        
        for i, result in enumerate(ocr_results):
            try:
                if len(result) < 2:
                    continue
                    
                bbox_coords, text_data = result[0], result[1]
                text = text_data[0] if isinstance(text_data, (list, tuple)) else text_data
                confidence = text_data[1] if isinstance(text_data, (list, tuple)) and len(text_data) > 1 else 1.0
                
                # Filter by confidence
                if confidence < request.min_confidence:
                    continue
                
                # Create bounding box
                bbox_points = np.array(bbox_coords)
                x1, y1 = bbox_points.min(axis=0)
                x2, y2 = bbox_points.max(axis=0)
                
                bbox = TextBoundingBox(
                    x1=float(x1), y1=float(y1),
                    x2=float(x2), y2=float(y2),
                    confidence=float(confidence)
                )
                
                # Filter by size
                if bbox.width < request.min_text_size or bbox.height < request.min_text_size:
                    continue
                
                # Create word objects (simplified - treat each detection as one word)
                word = TextWord(
                    text=text,
                    bbox=bbox,
                    confidence=confidence,
                    language=SupportedLanguage.ENGLISH  # Will be updated by language detection
                )
                
                # Create line object
                line = TextLine(
                    words=[word],
                    text=text,
                    bbox=bbox,
                    confidence=confidence
                )
                
                # Create detected text object
                detected_text = DetectedText(
                    lines=[line],
                    text=text,
                    bbox=bbox,
                    confidence=confidence,
                    reading_order=i
                )
                
                detected_texts.append(detected_text)
                
            except Exception as e:
                logger.error(f"Error processing OCR result {i}: {e}")
                continue
        
        # Sort by reading order (top to bottom, left to right)
        detected_texts.sort(key=lambda x: (x.bbox.y1, x.bbox.x1))
        for i, text in enumerate(detected_texts):
            text.reading_order = i
            
        return detected_texts
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        if not self.detection_times:
            return {"status": "no_data"}
            
        avg_detection_time = sum(self.detection_times) / len(self.detection_times)
        avg_fps = 1.0 / avg_detection_time if avg_detection_time > 0 else 0
        
        return {
            "total_processed": self.total_processed,
            "average_detection_time": avg_detection_time,
            "average_fps": avg_fps,
            "min_detection_time": min(self.detection_times),
            "max_detection_time": max(self.detection_times),
            "model_name": self.model_name,
            "gpu_enabled": self.use_gpu,
            "supported_languages": len(self.languages)
        }
    
    def export_result(self, result: TextExtractionResult, format_type: str = "json") -> str:
        """Export extraction result in various formats"""
        if format_type == "json":
            return self._export_json(result)
        elif format_type == "xml":
            return self._export_xml(result)  
        elif format_type == "txt":
            return self._export_txt(result)
        elif format_type == "csv":
            return self._export_csv(result)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")
    
    def _export_json(self, result: TextExtractionResult) -> str:
        """Export result as JSON"""
        export_data = {
            "request_id": result.request_id,
            "processing_time": result.processing_time,
            "total_text_regions": result.total_text_regions,
            "total_characters": result.total_characters,
            "average_confidence": result.average_confidence,
            "detected_texts": [
                {
                    "text": text.text,
                    "confidence": text.confidence,
                    "bbox": {
                        "x1": text.bbox.x1, "y1": text.bbox.y1,
                        "x2": text.bbox.x2, "y2": text.bbox.y2
                    },
                    "reading_order": text.reading_order
                }
                for text in result.detected_texts
            ]
        }
        
        if result.tables:
            export_data["tables"] = [
                {
                    "text": table.to_csv(),
                    "rows": table.rows,
                    "columns": table.columns,
                    "confidence": table.confidence
                }
                for table in result.tables
            ]
            
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    def _export_xml(self, result: TextExtractionResult) -> str:
        """Export result as XML"""
        root = ET.Element("text_extraction_result")
        root.set("request_id", result.request_id)
        root.set("processing_time", str(result.processing_time))
        
        texts_elem = ET.SubElement(root, "detected_texts")
        for text in result.detected_texts:
            text_elem = ET.SubElement(texts_elem, "text")
            text_elem.set("confidence", str(text.confidence))
            text_elem.set("reading_order", str(text.reading_order))
            
            bbox_elem = ET.SubElement(text_elem, "bbox")
            bbox_elem.set("x1", str(text.bbox.x1))
            bbox_elem.set("y1", str(text.bbox.y1))
            bbox_elem.set("x2", str(text.bbox.x2))
            bbox_elem.set("y2", str(text.bbox.y2))
            
            content_elem = ET.SubElement(text_elem, "content")
            content_elem.text = text.text
            
        return ET.tostring(root, encoding="unicode")
    
    def _export_txt(self, result: TextExtractionResult) -> str:
        """Export result as plain text"""
        lines = []
        for text in result.text_by_reading_order:
            lines.append(text.text)
        return "\n".join(lines)
    
    def _export_csv(self, result: TextExtractionResult) -> str:
        """Export result as CSV"""
        import csv
        from io import StringIO
        
        output = StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(["text", "confidence", "x1", "y1", "x2", "y2", "reading_order"])
        
        # Data
        for text in result.detected_texts:
            writer.writerow([
                text.text,
                text.confidence,
                text.bbox.x1,
                text.bbox.y1,
                text.bbox.x2,
                text.bbox.y2,
                text.reading_order
            ])
            
        return output.getvalue()


# Factory function for easy initialization
async def create_text_extraction_engine(
    model_name: str = "multilingual",
    use_gpu: bool = True,
    languages: List[str] = None,
    confidence_threshold: float = 0.5
) -> TextExtractionEngine:
    """
    Create and initialize text extraction engine
    
    Args:
        model_name: PaddleOCR model to use
        use_gpu: Enable GPU acceleration
        languages: List of language codes
        confidence_threshold: Minimum confidence for text detection
        
    Returns:
        Initialized TextExtractionEngine
    """
    engine = TextExtractionEngine(
        model_name=model_name,
        use_gpu=use_gpu, 
        languages=languages,
        confidence_threshold=confidence_threshold
    )
    await engine.initialize()
    return engine