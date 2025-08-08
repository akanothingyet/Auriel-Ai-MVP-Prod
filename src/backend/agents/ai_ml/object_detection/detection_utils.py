"""
Utility functions for object detection system
"""

import cv2
import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
import asyncio
import json

from .detection_models import ObjectDetection, DetectionResult, BatchDetectionResult, BoundingBox

logger = logging.getLogger(__name__)

class DetectionUtils:
    """Utility functions for object detection processing"""
    
    @staticmethod
    def apply_nms(
        detections: List[ObjectDetection], 
        iou_threshold: float = 0.45
    ) -> List[ObjectDetection]:
        """Apply Non-Maximum Suppression to remove duplicate detections"""
        if not detections:
            return []
        
        try:
            # Convert to format expected by cv2.dnn.NMSBoxes
            boxes = []
            scores = []
            class_ids = []
            
            for detection in detections:
                bbox = detection.bbox
                boxes.append([bbox.x1, bbox.y1, bbox.width, bbox.height])
                scores.append(float(detection.confidence))
                class_ids.append(detection.class_id)
            
            # Apply NMS
            indices = cv2.dnn.NMSBoxes(
                boxes, scores, 0.0, iou_threshold
            )
            
            # Return filtered detections
            if len(indices) > 0:
                indices = indices.flatten()
                return [detections[i] for i in indices]
            else:
                return detections[:1] if detections else []
                
        except Exception as e:
            logger.error(f"NMS failed: {e}")
            return detections
    
    @staticmethod
    def calculate_iou(box1: BoundingBox, box2: BoundingBox) -> float:
        """Calculate Intersection over Union between two bounding boxes"""
        try:
            # Calculate intersection
            x1 = max(box1.x1, box2.x1)
            y1 = max(box1.y1, box2.y1)
            x2 = min(box1.x2, box2.x2)
            y2 = min(box1.y2, box2.y2)
            
            if x2 <= x1 or y2 <= y1:
                return 0.0
            
            intersection = (x2 - x1) * (y2 - y1)
            
            # Calculate union
            area1 = box1.area
            area2 = box2.area
            union = area1 + area2 - intersection
            
            return intersection / union if union > 0 else 0.0
            
        except Exception as e:
            logger.error(f"IoU calculation failed: {e}")
            return 0.0
    
    @staticmethod
    def draw_detections(
        image: np.ndarray, 
        detections: List[ObjectDetection],
        show_confidence: bool = True,
        thickness: int = 2
    ) -> np.ndarray:
        """Draw detection bounding boxes on image"""
        try:
            img_copy = image.copy()
            
            # Color map for different categories
            color_map = {
                'person': (0, 255, 0),      # Green
                'vehicle': (255, 0, 0),     # Blue  
                'animal': (0, 255, 255),    # Yellow
                'object': (255, 255, 0),    # Cyan
                'food': (255, 0, 255),      # Magenta
                'electronics': (0, 128, 255), # Orange
                'furniture': (128, 0, 255), # Purple
                'clothing': (255, 128, 0),  # Light blue
                'sports': (0, 255, 128),    # Light green
                'nature': (128, 255, 0)     # Lime
            }
            
            for detection in detections:
                bbox = detection.bbox
                
                # Get color for category
                category_name = detection.category.value
                color = color_map.get(category_name, (255, 255, 255))
                
                # Draw bounding box
                cv2.rectangle(
                    img_copy,
                    (int(bbox.x1), int(bbox.y1)),
                    (int(bbox.x2), int(bbox.y2)),
                    color,
                    thickness
                )
                
                # Draw label
                label = detection.class_name
                if show_confidence:
                    label += f" {detection.confidence:.2f}"
                
                # Calculate text position
                label_size = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )[0]
                
                text_x = int(bbox.x1)
                text_y = int(bbox.y1) - 10 if bbox.y1 > 20 else int(bbox.y1) + 20
                
                # Draw label background
                cv2.rectangle(
                    img_copy,
                    (text_x, text_y - label_size[1] - 5),
                    (text_x + label_size[0] + 5, text_y + 5),
                    color,
                    -1
                )
                
                # Draw label text
                cv2.putText(
                    img_copy,
                    label,
                    (text_x + 2, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 0, 0),
                    1
                )
            
            return img_copy
            
        except Exception as e:
            logger.error(f"Failed to draw detections: {e}")
            return image
    
    @staticmethod
    def filter_detections(
        detections: List[ObjectDetection],
        min_confidence: float = 0.5,
        target_classes: Optional[List[str]] = None,
        min_area: float = 0.0,
        max_area: float = float('inf')
    ) -> List[ObjectDetection]:
        """Filter detections based on criteria"""
        try:
            filtered = []
            
            for detection in detections:
                # Check confidence
                if detection.confidence < min_confidence:
                    continue
                
                # Check target classes
                if target_classes and detection.class_name not in target_classes:
                    continue
                
                # Check area
                area = detection.bbox.area
                if area < min_area or area > max_area:
                    continue
                
                filtered.append(detection)
            
            return filtered
            
        except Exception as e:
            logger.error(f"Detection filtering failed: {e}")
            return detections
    
    @staticmethod
    def get_detection_statistics(results: List[DetectionResult]) -> Dict[str, Any]:
        """Calculate statistics from detection results"""
        try:
            if not results:
                return {}
            
            # Basic stats
            total_frames = len(results)
            total_objects = sum(r.total_objects for r in results)
            total_time = sum(r.processing_time for r in results)
            
            # Class distribution
            class_counts = {}
            category_counts = {}
            confidence_scores = []
            
            for result in results:
                for detection in result.detections:
                    # Count classes
                    class_name = detection.class_name
                    class_counts[class_name] = class_counts.get(class_name, 0) + 1
                    
                    # Count categories
                    category = detection.category.value
                    category_counts[category] = category_counts.get(category, 0) + 1
                    
                    # Collect confidence scores
                    confidence_scores.append(detection.confidence)
            
            # Calculate performance metrics
            avg_fps = total_frames / total_time if total_time > 0 else 0
            avg_objects_per_frame = total_objects / total_frames
            avg_confidence = np.mean(confidence_scores) if confidence_scores else 0
            
            return {
                'total_frames': total_frames,
                'total_objects': total_objects,
                'total_processing_time': total_time,
                'average_fps': avg_fps,
                'average_objects_per_frame': avg_objects_per_frame,
                'average_confidence': avg_confidence,
                'class_distribution': class_counts,
                'category_distribution': category_counts,
                'unique_classes': len(class_counts),
                'min_confidence': min(confidence_scores) if confidence_scores else 0,
                'max_confidence': max(confidence_scores) if confidence_scores else 0
            }
            
        except Exception as e:
            logger.error(f"Statistics calculation failed: {e}")
            return {}
    
    @staticmethod
    async def export_to_csv(
        batch_result: BatchDetectionResult, 
        output_path: Path
    ) -> bool:
        """Export batch detection results to CSV"""
        try:
            # Prepare data for CSV
            rows = []
            
            for result in batch_result.results:
                for detection in result.detections:
                    row = {
                        'frame_number': result.frame_number,
                        'timestamp': result.timestamp,
                        'class_id': detection.class_id,
                        'class_name': detection.class_name,
                        'confidence': detection.confidence,
                        'category': detection.category.value,
                        'bbox_x1': detection.bbox.x1,
                        'bbox_y1': detection.bbox.y1,
                        'bbox_x2': detection.bbox.x2,
                        'bbox_y2': detection.bbox.y2,
                        'bbox_width': detection.bbox.width,
                        'bbox_height': detection.bbox.height,
                        'bbox_area': detection.bbox.area,
                        'bbox_center_x': detection.bbox.center[0],
                        'bbox_center_y': detection.bbox.center[1]
                    }
                    rows.append(row)
            
            # Create DataFrame and save
            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False)
            
            logger.info(f"Exported {len(rows)} detections to CSV: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return False
    
    @staticmethod
    def create_detection_summary(
        batch_result: BatchDetectionResult
    ) -> Dict[str, Any]:
        """Create summary of detection batch results"""
        try:
            # Get statistics
            stats = DetectionUtils.get_detection_statistics(batch_result.results)
            
            # Top detected classes
            class_dist = stats.get('class_distribution', {})
            top_classes = sorted(
                class_dist.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            # Performance analysis
            processing_times = [r.processing_time for r in batch_result.results]
            
            summary = {
                'video_info': {
                    'path': batch_result.video_path,
                    'total_frames': batch_result.total_frames,
                    'processed_frames': batch_result.processed_frames,
                    'completion_rate': batch_result.processed_frames / batch_result.total_frames * 100
                },
                'detection_summary': {
                    'total_objects': batch_result.total_objects_detected,
                    'unique_classes': len(batch_result.unique_classes),
                    'average_objects_per_frame': stats.get('average_objects_per_frame', 0),
                    'average_confidence': stats.get('average_confidence', 0)
                },
                'performance': {
                    'total_time': batch_result.total_processing_time,
                    'average_fps': batch_result.average_fps,
                    'min_processing_time': min(processing_times) if processing_times else 0,
                    'max_processing_time': max(processing_times) if processing_times else 0,
                    'avg_processing_time': np.mean(processing_times) if processing_times else 0
                },
                'top_classes': top_classes,
                'category_distribution': stats.get('category_distribution', {}),
                'metadata': batch_result.metadata
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Summary creation failed: {e}")
            return {}
    
    @staticmethod
    def validate_detection_result(result: DetectionResult) -> List[str]:
        """Validate detection result and return list of issues"""
        issues = []
        
        try:
            # Check basic fields
            if result.frame_width <= 0 or result.frame_height <= 0:
                issues.append("Invalid frame dimensions")
            
            if result.processing_time < 0:
                issues.append("Invalid processing time")
            
            if result.confidence_threshold < 0 or result.confidence_threshold > 1:
                issues.append("Invalid confidence threshold")
            
            # Check detections
            for i, detection in enumerate(result.detections):
                if detection.confidence < 0 or detection.confidence > 1:
                    issues.append(f"Detection {i}: Invalid confidence score")
                
                bbox = detection.bbox
                if (bbox.x1 < 0 or bbox.y1 < 0 or 
                    bbox.x2 > result.frame_width or 
                    bbox.y2 > result.frame_height):
                    issues.append(f"Detection {i}: Bounding box out of frame bounds")
                
                if bbox.x2 <= bbox.x1 or bbox.y2 <= bbox.y1:
                    issues.append(f"Detection {i}: Invalid bounding box dimensions")
            
            return issues
            
        except Exception as e:
            issues.append(f"Validation error: {e}")
            return issues
    
    @staticmethod
    def merge_detection_results(
        results_list: List[List[DetectionResult]]
    ) -> List[DetectionResult]:
        """Merge multiple detection result lists"""
        try:
            merged = []
            
            for results in results_list:
                merged.extend(results)
            
            # Sort by frame number and timestamp
            merged.sort(key=lambda x: (x.frame_number, x.timestamp))
            
            return merged
            
        except Exception as e:
            logger.error(f"Results merging failed: {e}")
            return []
    
    @staticmethod
    def create_detection_heatmap(
        results: List[DetectionResult],
        frame_width: int,
        frame_height: int,
        grid_size: int = 20
    ) -> np.ndarray:
        """Create heatmap of detection locations"""
        try:
            # Create heatmap grid
            heatmap = np.zeros((grid_size, grid_size), dtype=np.float32)
            
            # Calculate grid cell size
            cell_w = frame_width / grid_size
            cell_h = frame_height / grid_size
            
            # Accumulate detections
            for result in results:
                for detection in result.detections:
                    center_x, center_y = detection.bbox.center
                    
                    # Map to grid coordinates
                    grid_x = int(center_x / cell_w)
                    grid_y = int(center_y / cell_h)
                    
                    # Clamp to grid bounds
                    grid_x = max(0, min(grid_x, grid_size - 1))
                    grid_y = max(0, min(grid_y, grid_size - 1))
                    
                    # Add weighted by confidence
                    heatmap[grid_y, grid_x] += detection.confidence
            
            # Normalize heatmap
            if heatmap.max() > 0:
                heatmap = heatmap / heatmap.max()
            
            return heatmap
            
        except Exception as e:
            logger.error(f"Heatmap creation failed: {e}")
            return np.zeros((grid_size, grid_size))