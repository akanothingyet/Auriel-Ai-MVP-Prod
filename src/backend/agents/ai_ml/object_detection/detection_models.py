"""
Data models for object detection system
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from enum import Enum

class DetectionCategory(Enum):
    """Object detection categories"""
    PERSON = "person"
    VEHICLE = "vehicle"
    ANIMAL = "animal"
    OBJECT = "object"
    FOOD = "food"
    ELECTRONICS = "electronics"
    FURNITURE = "furniture"
    CLOTHING = "clothing"
    SPORTS = "sports"
    NATURE = "nature"

@dataclass
class BoundingBox:
    """Bounding box coordinates"""
    x1: float
    y1: float
    x2: float
    y2: float
    
    @property
    def width(self) -> float:
        return self.x2 - self.x1
    
    @property
    def height(self) -> float:
        return self.y2 - self.y1
    
    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)
    
    @property
    def area(self) -> float:
        return self.width * self.height

@dataclass
class ObjectDetection:
    """Single object detection result"""
    class_id: int
    class_name: str
    confidence: float
    bbox: BoundingBox
    category: DetectionCategory
    features: Optional[np.ndarray] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DetectionResult:
    """Complete detection result for a frame"""
    frame_number: int
    timestamp: float
    detections: List[ObjectDetection]
    frame_width: int
    frame_height: int
    processing_time: float
    model_version: str = "yolox-1.0"
    total_objects: int = 0
    confidence_threshold: float = 0.5
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        self.total_objects = len(self.detections)

@dataclass
class BatchDetectionResult:
    """Batch detection results for multiple frames"""
    video_path: str
    total_frames: int
    processed_frames: int
    results: List[DetectionResult]
    total_processing_time: float
    average_fps: float
    total_objects_detected: int
    unique_classes: List[str]
    class_distribution: Dict[str, int] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass 
class DetectionRequest:
    """Detection request parameters"""
    request_id: str
    frame_data: np.ndarray
    confidence_threshold: float = 0.5
    iou_threshold: float = 0.45
    max_detections: int = 100
    target_categories: Optional[List[str]] = None
    include_features: bool = False
    model_size: str = "m"  # s, m, l, x
    use_gpu: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ModelInfo:
    """YOLOX model information"""
    name: str
    size: str
    input_shape: Tuple[int, int, int]
    num_classes: int
    map_score: float
    fps_benchmark: float
    model_path: str
    config_path: str
    weights_url: str
    
# Predefined model configurations
YOLOX_MODELS = {
    "yolox-nano": ModelInfo(
        name="yolox-nano",
        size="nano", 
        input_shape=(416, 416, 3),
        num_classes=80,
        map_score=25.3,
        fps_benchmark=150,
        model_path="models/yolox_nano.pth",
        config_path="configs/yolox_nano.py",
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.pth"
    ),
    "yolox-tiny": ModelInfo(
        name="yolox-tiny",
        size="tiny",
        input_shape=(416, 416, 3),
        num_classes=80,
        map_score=32.8,
        fps_benchmark=120,
        model_path="models/yolox_tiny.pth",
        config_path="configs/yolox_tiny.py", 
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.pth"
    ),
    "yolox-s": ModelInfo(
        name="yolox-s",
        size="s",
        input_shape=(640, 640, 3),
        num_classes=80,
        map_score=40.5,
        fps_benchmark=100,
        model_path="models/yolox_s.pth",
        config_path="configs/yolox_s.py",
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.pth"
    ),
    "yolox-m": ModelInfo(
        name="yolox-m", 
        size="m",
        input_shape=(640, 640, 3),
        num_classes=80,
        map_score=46.9,
        fps_benchmark=80,
        model_path="models/yolox_m.pth",
        config_path="configs/yolox_m.py",
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_m.pth"
    ),
    "yolox-l": ModelInfo(
        name="yolox-l",
        size="l", 
        input_shape=(640, 640, 3),
        num_classes=80,
        map_score=49.7,
        fps_benchmark=60,
        model_path="models/yolox_l.pth",
        config_path="configs/yolox_l.py",
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_l.pth"
    ),
    "yolox-x": ModelInfo(
        name="yolox-x",
        size="x",
        input_shape=(640, 640, 3),
        num_classes=80,
        map_score=51.1,
        fps_benchmark=40,
        model_path="models/yolox_x.pth",
        config_path="configs/yolox_x.py",
        weights_url="https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_x.pth"
    )
}

# COCO class names (80 categories)
COCO_CLASSES = [
    'person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat', 
    'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'bird', 'cat', 
    'dog', 'horse', 'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'backpack', 
    'umbrella', 'handbag', 'tie', 'suitcase', 'frisbee', 'skis', 'snowboard', 'sports ball',
    'kite', 'baseball bat', 'baseball glove', 'skateboard', 'surfboard', 'tennis racket',
    'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 'bowl', 'banana', 'apple',
    'sandwich', 'orange', 'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 'cake',
    'chair', 'couch', 'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop',
    'mouse', 'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink',
    'refrigerator', 'book', 'clock', 'vase', 'scissors', 'teddy bear', 'hair drier', 'toothbrush'
]