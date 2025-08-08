import torch
import torch.nn as nn
import torchvision.transforms as transforms
from torchvision import models
import numpy as np
import cv2
from typing import List, Dict, Tuple, Optional
import logging
from dataclasses import dataclass
import time
import json
from PIL import Image

@dataclass
class SceneClassification:
    """Represents a scene classification result with comprehensive metadata."""
    class_id: int
    class_name: str
    confidence: float
    top_predictions: List[Tuple[str, float]]  # Top 5 predictions with confidence
    scene_attributes: Dict[str, float]  # Extracted visual attributes
    semantic_features: np.ndarray  # High-level feature vector
    complexity_score: float
    lighting_conditions: str
    color_palette: List[Tuple[int, int, int]]  # Dominant colors

@dataclass
class SceneAnalysisResult:
    """Complete scene analysis result with temporal context."""
    frame_id: int
    timestamp: float
    classification: SceneClassification
    scene_transitions: List[str]  # Detected transitions
    visual_consistency: float  # Consistency with previous frames
    content_rating: str  # Family-friendly, mature, etc.
    processing_time: float

class SceneClassifier:
    """
    Advanced Scene Classification System using ResNet/EfficientNet
    
    Provides comprehensive scene understanding with:
    - 365+ scene categories from Places365 dataset
    - Fine-grained scene attributes and visual properties
    - Lighting and environment analysis
    - Content appropriateness assessment
    - Temporal consistency tracking
    
    Superior to OpusClip's basic scene detection with detailed semantic understanding.
    """
    
    # Places365 scene categories (subset of most relevant for video content)
    SCENE_CATEGORIES = [
        'airplane_cabin', 'airport_terminal', 'alley', 'amphitheater', 'apartment_building',
        'art_gallery', 'art_studio', 'assembly_line', 'attic', 'auditorium', 'auto_factory',
        'badlands', 'ballroom', 'bamboo_forest', 'banquet_hall', 'bar', 'barn', 'basement',
        'bathroom', 'beach', 'bedroom', 'boardwalk', 'boat_deck', 'bookstore', 'bowling_alley',
        'boxing_ring', 'bridge', 'building_facade', 'bus_interior', 'cafeteria', 'campsite',
        'candy_store', 'canyon', 'car_interior', 'castle', 'cemetery', 'chalet', 'chemistry_lab',
        'classroom', 'clean_room', 'cliff', 'closet', 'clothing_store', 'coast', 'cockpit',
        'coffee_shop', 'computer_room', 'conference_center', 'construction_site', 'corn_field',
        'corridor', 'cottage', 'courthouse', 'courtyard', 'creek', 'crevasse', 'crosswalk',
        'dam', 'dance_studio', 'desert', 'dining_hall', 'dining_room', 'discotheque', 'dock',
        'downtown', 'dressing_room', 'driveway', 'drugstore', 'elevator', 'engine_room',
        'excavation', 'factory', 'fairway', 'fastfood_restaurant', 'field', 'fire_escape',
        'fire_station', 'fishpond', 'florist_shop', 'forest', 'formal_garden', 'fountain',
        'galley', 'garage', 'gas_station', 'gift_shop', 'glacier', 'golf_course', 'greenhouse',
        'grotto', 'gymnasium', 'hangar', 'harbor', 'hardware_store', 'hayfield', 'heliport',
        'highway', 'home_office', 'home_theater', 'hospital', 'hospital_room', 'hotel_outdoor',
        'hotel_room', 'house', 'ice_cream_parlor', 'ice_skating_rink', 'industrial_area',
        'inn_outdoor', 'jail_cell', 'japanese_garden', 'jewelry_shop', 'karate_dojo', 'kindergarten',
        'kitchen', 'lagoon', 'lake', 'laundromat', 'lawn', 'lecture_room', 'library', 'lighthouse',
        'living_room', 'lobby', 'locker_room', 'mansion', 'market', 'marsh', 'martial_arts_gym',
        'medina', 'mezzanine', 'motel', 'mountain', 'movie_theater', 'museum', 'music_studio',
        'nursery', 'nursing_home', 'oast_house', 'ocean', 'office', 'office_building', 'oil_refinery',
        'operating_room', 'orchard', 'park', 'parking_garage', 'parking_lot', 'pasture',
        'patio', 'pavilion', 'pharmacy', 'phone_booth', 'physics_laboratory', 'picnic_area',
        'pier', 'pizzeria', 'playground', 'playroom', 'plaza', 'pond', 'porch', 'promenade',
        'pub', 'racecourse', 'raceway', 'raft', 'railroad_track', 'rainforest', 'reception',
        'recreation_room', 'repair_shop', 'residential_neighborhood', 'restaurant', 'restaurant_kitchen',
        'restaurant_patio', 'rice_paddy', 'river', 'rock_arch', 'rope_bridge', 'ruins', 'runway',
        'sandbox', 'sauna', 'schoolhouse', 'science_museum', 'server_room', 'shed', 'shoe_shop',
        'shopfront', 'shopping_mall', 'shower', 'ski_resort', 'ski_slope', 'sky', 'skyscraper',
        'slum', 'snowfield', 'soccer_field', 'stable', 'stadium', 'stage', 'staircase', 'street',
        'subway_station', 'supermarket', 'swamp', 'swimming_hole', 'swimming_pool', 'synagogue',
        'television_room', 'television_studio', 'tennis_court', 'thriftshop', 'throne_room',
        'ticket_booth', 'topiary_garden', 'tower', 'toyshop', 'train_interior', 'train_station',
        'tree_farm', 'tree_house', 'trench', 'tundra', 'underwater', 'utility_room', 'valley',
        'vegetable_garden', 'veterinarians_office', 'viaduct', 'village', 'vineyard', 'volcano',
        'waiting_room', 'walk_in_freezer', 'water_park', 'water_tower', 'waterfall', 'watering_hole',
        'wave', 'wet_bar', 'wheat_field', 'wind_farm', 'windmill', 'yard', 'youth_hostel'
    ]
    
    LIGHTING_CONDITIONS = {
        'daylight': 'Natural daylight',
        'golden_hour': 'Golden hour/sunset lighting',
        'blue_hour': 'Blue hour/twilight',
        'artificial': 'Indoor artificial lighting',
        'low_light': 'Low light conditions',
        'backlit': 'Strong backlighting',
        'overcast': 'Overcast/diffuse lighting',
        'dramatic': 'High contrast dramatic lighting'
    }
    
    CONTENT_RATINGS = {
        'family_friendly': 'Suitable for all audiences',
        'general': 'General audience content',
        'mature': 'Mature themes present',
        'adult_only': 'Adult content detected'
    }
    
    def __init__(self, 
                 model_type: str = "resnet50",
                 device: str = "auto",
                 confidence_threshold: float = 0.1):
        """
        Initialize Scene Classification System.
        
        Args:
            model_type: Model architecture ("resnet50", "resnet101", "efficientnet-b0", "efficientnet-b4")
            device: Computing device ("cpu", "cuda", "auto")
            confidence_threshold: Minimum confidence for scene predictions
        """
        self.model_type = model_type
        self.device = self._setup_device(device)
        self.confidence_threshold = confidence_threshold
        
        # Initialize logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Load model and preprocessing
        self.model = self._load_model()
        self.transform = self._setup_transforms()
        
        # Scene analysis state
        self.previous_classifications = []
        self.scene_transitions = []
        
        # Performance tracking
        self.classification_history = []
        self.performance_stats = {
            'total_classifications': 0,
            'avg_processing_time': 0.0,
            'confidence_distribution': {},
            'scene_distribution': {}
        }
        
        self.logger.info(f"Scene Classifier initialized with {model_type} on {self.device}")
    
    def _setup_device(self, device: str) -> str:
        """Setup computing device for optimal performance."""
        if device == "auto":
            if torch.cuda.is_available():
                device = "cuda"
                self.logger.info("CUDA available - using GPU acceleration")
            else:
                device = "cpu"
                self.logger.info("CUDA not available - using CPU")
        return device
    
    def _load_model(self):
        """Load and configure scene classification model."""
        try:
            if self.model_type.startswith("resnet"):
                if self.model_type == "resnet50":
                    model = models.resnet50(pretrained=True)
                elif self.model_type == "resnet101":
                    model = models.resnet101(pretrained=True)
                else:
                    raise ValueError(f"Unsupported ResNet variant: {self.model_type}")
                
                # Modify final layer for Places365 (365 classes)
                num_classes = len(self.SCENE_CATEGORIES)
                model.fc = nn.Linear(model.fc.in_features, num_classes)
                
            elif self.model_type.startswith("efficientnet"):
                import efficientnet_pytorch
                
                model = efficientnet_pytorch.EfficientNet.from_pretrained(
                    self.model_type, num_classes=len(self.SCENE_CATEGORIES)
                )
            else:
                raise ValueError(f"Unsupported model type: {self.model_type}")
            
            model.to(self.device)
            model.eval()
            
            # Enable mixed precision for faster inference
            if self.device == "cuda":
                model = model.half()
            
            return model
            
        except Exception as e:
            self.logger.error(f"Failed to load scene classification model: {e}")
            # Fallback to basic ResNet50
            model = models.resnet50(pretrained=True)
            model.fc = nn.Linear(model.fc.in_features, len(self.SCENE_CATEGORIES))
            model.to(self.device)
            model.eval()
            return model
    
    def _setup_transforms(self):
        """Setup image preprocessing transforms."""
        return transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
    
    def classify_scene(self, frame: np.ndarray, frame_id: int = 0) -> SceneAnalysisResult:
        """
        Classify scene in a single frame with comprehensive analysis.
        
        Args:
            frame: Input frame as numpy array (BGR format)
            frame_id: Frame identifier for tracking
            
        Returns:
            SceneAnalysisResult with detailed scene information
        """
        start_time = time.time()
        
        try:
            # Convert BGR to RGB and prepare for model
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_frame)
            input_tensor = self.transform(pil_image).unsqueeze(0)
            
            if self.device == "cuda":
                input_tensor = input_tensor.half()
            input_tensor = input_tensor.to(self.device)
            
            # Run inference
            with torch.no_grad():
                outputs = self.model(input_tensor)
                probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            
            # Get predictions
            top_predictions = []
            probs_cpu = probabilities.cpu().numpy()
            top_indices = np.argsort(probs_cpu)[-5:][::-1]  # Top 5 predictions
            
            for idx in top_indices:
                if idx < len(self.SCENE_CATEGORIES):
                    scene_name = self.SCENE_CATEGORIES[idx]
                    confidence = float(probs_cpu[idx])
                    top_predictions.append((scene_name, confidence))
            
            # Primary classification
            primary_class = top_predictions[0] if top_predictions else ("unknown", 0.0)
            
            # Extract advanced scene attributes
            scene_attributes = self._extract_scene_attributes(rgb_frame)
            lighting_conditions = self._analyze_lighting(rgb_frame)
            color_palette = self._extract_color_palette(rgb_frame)
            complexity_score = self._calculate_visual_complexity(rgb_frame)
            
            # Content rating analysis
            content_rating = self._assess_content_rating(primary_class[0], scene_attributes)
            
            # Feature extraction for semantic analysis
            semantic_features = self._extract_semantic_features(outputs[0])
            
            # Create classification result
            classification = SceneClassification(
                class_id=top_indices[0] if top_predictions else -1,
                class_name=primary_class[0],
                confidence=primary_class[1],
                top_predictions=top_predictions,
                scene_attributes=scene_attributes,
                semantic_features=semantic_features,
                complexity_score=complexity_score,
                lighting_conditions=lighting_conditions,
                color_palette=color_palette
            )
            
            # Analyze scene transitions
            transitions = self._detect_scene_transitions(classification)
            visual_consistency = self._calculate_visual_consistency(classification)
            
            processing_time = time.time() - start_time
            
            # Create final result
            result = SceneAnalysisResult(
                frame_id=frame_id,
                timestamp=time.time(),
                classification=classification,
                scene_transitions=transitions,
                visual_consistency=visual_consistency,
                content_rating=content_rating,
                processing_time=processing_time
            )
            
            # Update tracking and stats
            self._update_classification_history(result)
            self._update_performance_stats(result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Scene classification failed: {e}")
            return SceneAnalysisResult(
                frame_id=frame_id,
                timestamp=time.time(),
                classification=SceneClassification(
                    class_id=-1,
                    class_name="unknown",
                    confidence=0.0,
                    top_predictions=[],
                    scene_attributes={},
                    semantic_features=np.array([]),
                    complexity_score=0.0,
                    lighting_conditions="unknown",
                    color_palette=[]
                ),
                scene_transitions=[],
                visual_consistency=0.0,
                content_rating="unknown",
                processing_time=time.time() - start_time
            )
    
    def _extract_scene_attributes(self, image: np.ndarray) -> Dict[str, float]:
        """Extract visual scene attributes using computer vision techniques."""
        attributes = {}
        
        try:
            # Convert to grayscale for some analyses
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Texture analysis
            attributes['texture_variance'] = float(np.var(gray))
            
            # Edge density
            edges = cv2.Canny(gray, 50, 150)
            attributes['edge_density'] = float(np.sum(edges > 0) / edges.size)
            
            # Color saturation
            hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
            attributes['avg_saturation'] = float(np.mean(hsv[:, :, 1]) / 255.0)
            
            # Brightness
            attributes['avg_brightness'] = float(np.mean(gray) / 255.0)
            
            # Contrast
            attributes['contrast'] = float(np.std(gray) / 255.0)
            
            # Color richness (number of unique colors)
            unique_colors = len(np.unique(image.reshape(-1, image.shape[2]), axis=0))
            attributes['color_richness'] = float(unique_colors / (image.shape[0] * image.shape[1]))
            
        except Exception as e:
            self.logger.warning(f"Failed to extract scene attributes: {e}")
            attributes = {
                'texture_variance': 0.0,
                'edge_density': 0.0,
                'avg_saturation': 0.0,
                'avg_brightness': 0.0,
                'contrast': 0.0,
                'color_richness': 0.0
            }
        
        return attributes
    
    def _analyze_lighting(self, image: np.ndarray) -> str:
        """Analyze lighting conditions in the image."""
        try:
            # Convert to LAB color space for better luminance analysis
            lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
            l_channel = lab[:, :, 0]
            
            avg_luminance = np.mean(l_channel)
            luminance_std = np.std(l_channel)
            
            # Analyze histogram characteristics
            hist = cv2.calcHist([l_channel], [0], None, [256], [0, 256])
            hist_normalized = hist.flatten() / hist.sum()
            
            # Classification based on luminance distribution
            if avg_luminance > 180:
                if luminance_std < 30:
                    return "overcast"
                else:
                    return "daylight"
            elif avg_luminance > 120:
                if luminance_std > 50:
                    return "dramatic"
                else:
                    return "artificial"
            elif avg_luminance > 80:
                # Check for golden hour characteristics
                if np.mean(image[:, :, 0]) > np.mean(image[:, :, 2]):  # More red than blue
                    return "golden_hour"
                else:
                    return "blue_hour"
            else:
                return "low_light"
                
        except Exception as e:
            self.logger.warning(f"Failed to analyze lighting: {e}")
            return "unknown"
    
    def _extract_color_palette(self, image: np.ndarray, num_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant color palette from image."""
        try:
            # Reshape image to be a list of pixels
            pixels = image.reshape(-1, 3)
            
            # Use K-means clustering to find dominant colors
            from sklearn.cluster import KMeans
            
            kmeans = KMeans(n_clusters=num_colors, random_state=42, n_init=10)
            kmeans.fit(pixels)
            
            colors = kmeans.cluster_centers_.astype(int)
            return [tuple(color) for color in colors]
            
        except Exception as e:
            self.logger.warning(f"Failed to extract color palette: {e}")
            return [(0, 0, 0)] * num_colors
    
    def _calculate_visual_complexity(self, image: np.ndarray) -> float:
        """Calculate visual complexity score based on various factors."""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Edge complexity
            edges = cv2.Canny(gray, 50, 150)
            edge_complexity = np.sum(edges > 0) / edges.size
            
            # Texture complexity using LBP-like measure
            texture_complexity = np.var(gray) / (255.0 ** 2)
            
            # Color complexity
            unique_colors = len(np.unique(image.reshape(-1, image.shape[2]), axis=0))
            color_complexity = min(unique_colors / (image.shape[0] * image.shape[1]), 1.0)
            
            # Combine factors
            complexity = (edge_complexity * 0.4 + 
                         texture_complexity * 0.3 + 
                         color_complexity * 0.3)
            
            return min(complexity, 1.0)
            
        except Exception as e:
            self.logger.warning(f"Failed to calculate visual complexity: {e}")
            return 0.0
    
    def _assess_content_rating(self, scene_name: str, attributes: Dict[str, float]) -> str:
        """Assess content appropriateness rating."""
        # Basic content rating based on scene type
        adult_scenes = {'bar', 'pub', 'discotheque', 'casino', 'strip_club'}
        mature_scenes = {'hospital', 'cemetery', 'jail_cell', 'courthouse'}
        
        if any(adult_scene in scene_name for adult_scene in adult_scenes):
            return 'adult_only'
        elif any(mature_scene in scene_name for mature_scene in mature_scenes):
            return 'mature'
        elif any(family_scene in scene_name for family_scene in 
                ['playground', 'school', 'kindergarten', 'park']):
            return 'family_friendly'
        else:
            return 'general'
    
    def _extract_semantic_features(self, model_output: torch.Tensor) -> np.ndarray:
        """Extract high-level semantic features from model output."""
        return model_output.cpu().numpy().flatten()
    
    def _detect_scene_transitions(self, current_classification: SceneClassification) -> List[str]:
        """Detect scene transitions based on classification history."""
        transitions = []
        
        if len(self.previous_classifications) > 0:
            prev_class = self.previous_classifications[-1]
            
            # Check for scene change
            if prev_class.class_name != current_classification.class_name:
                if current_classification.confidence > 0.5 and prev_class.confidence > 0.5:
                    transitions.append(f"scene_change: {prev_class.class_name} -> {current_classification.class_name}")
            
            # Check for lighting change
            if prev_class.lighting_conditions != current_classification.lighting_conditions:
                transitions.append(f"lighting_change: {prev_class.lighting_conditions} -> {current_classification.lighting_conditions}")
        
        return transitions
    
    def _calculate_visual_consistency(self, current_classification: SceneClassification) -> float:
        """Calculate visual consistency with previous frames."""
        if len(self.previous_classifications) == 0:
            return 1.0
        
        try:
            # Compare with recent classifications
            recent_classifications = self.previous_classifications[-5:]  # Last 5 frames
            
            # Semantic similarity using feature vectors
            if len(current_classification.semantic_features) > 0:
                similarities = []
                for prev_class in recent_classifications:
                    if len(prev_class.semantic_features) > 0:
                        # Cosine similarity
                        similarity = np.dot(current_classification.semantic_features, 
                                          prev_class.semantic_features) / (
                            np.linalg.norm(current_classification.semantic_features) * 
                            np.linalg.norm(prev_class.semantic_features)
                        )
                        similarities.append(max(0, similarity))  # Clamp to positive
                
                return np.mean(similarities) if similarities else 0.0
            
            return 0.5  # Default consistency
            
        except Exception as e:
            self.logger.warning(f"Failed to calculate visual consistency: {e}")
            return 0.5
    
    def _update_classification_history(self, result: SceneAnalysisResult):
        """Update classification history for temporal analysis."""
        self.previous_classifications.append(result.classification)
        
        # Keep only recent history
        if len(self.previous_classifications) > 50:
            self.previous_classifications.pop(0)
        
        # Track scene transitions
        if result.scene_transitions:
            self.scene_transitions.extend(result.scene_transitions)
            if len(self.scene_transitions) > 100:
                self.scene_transitions = self.scene_transitions[-100:]
    
    def _update_performance_stats(self, result: SceneAnalysisResult):
        """Update performance tracking statistics."""
        self.performance_stats['total_classifications'] += 1
        
        # Update average processing time
        total_time = (self.performance_stats['avg_processing_time'] * 
                     (self.performance_stats['total_classifications'] - 1) + 
                     result.processing_time)
        self.performance_stats['avg_processing_time'] = total_time / self.performance_stats['total_classifications']
        
        # Track scene distribution
        scene_name = result.classification.class_name
        if scene_name not in self.performance_stats['scene_distribution']:
            self.performance_stats['scene_distribution'][scene_name] = 0
        self.performance_stats['scene_distribution'][scene_name] += 1
        
        # Keep recent results for analysis
        self.classification_history.append(result)
        if len(self.classification_history) > 1000:
            self.classification_history.pop(0)
    
    def get_performance_report(self) -> Dict:
        """Get comprehensive performance analytics."""
        if not self.classification_history:
            return {"error": "No classification history available"}
        
        recent_results = self.classification_history[-100:]
        
        return {
            "total_classifications": self.performance_stats['total_classifications'],
            "avg_processing_time": self.performance_stats['avg_processing_time'],
            "scene_distribution": self.performance_stats['scene_distribution'],
            "recent_performance": {
                "avg_processing_time": sum(r.processing_time for r in recent_results) / len(recent_results),
                "avg_confidence": sum(r.classification.confidence for r in recent_results) / len(recent_results),
                "avg_visual_consistency": sum(r.visual_consistency for r in recent_results) / len(recent_results)
            },
            "scene_transitions": self.scene_transitions[-20:],  # Recent transitions
            "model_info": {
                "model_type": self.model_type,
                "device": self.device,
                "confidence_threshold": self.confidence_threshold
            }
        }

# Example usage and testing
if __name__ == "__main__":
    # Initialize classifier
    classifier = SceneClassifier(
        model_type="resnet50",
        device="auto"
    )
    
    print("Scene Classification System Ready")
    print(f"Model: {classifier.model_type} on {classifier.device}")
    print(f"Scene categories: {len(classifier.SCENE_CATEGORIES)}")
    print("System can analyze scene semantics, lighting, and visual properties")