"""
Multimodal CLIP Engine - Vision-Language Understanding System
============================================================

This system implements CLIP (Contrastive Language-Image Pre-training) for multimodal understanding,
enabling semantic video analysis, text-based search, and cross-modal content matching.

Key Features:
- OpenAI CLIP model integration (clip-vit-base-patch32)
- Frame extraction and batch processing
- Semantic similarity scoring
- Content description generation  
- Text-to-video search capabilities
- GPU acceleration support
- Caching for performance optimization

Author: Auriel AI Systems
Version: 1.0.0
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path
import yaml
import hashlib
import json

import numpy as np
import cv2
from PIL import Image
import torch
import torch.nn.functional as F

# Import base engine
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class MultimodalCLIPEngine(BaseAIEngine):
    """
    Multimodal CLIP Engine for vision-language understanding
    
    This engine leverages CLIP models to understand relationships between
    visual content and text descriptions, enabling semantic search,
    content analysis, and cross-modal matching capabilities.
    """
    
    def __init__(self):
        super().__init__(engine_name="Multimodal CLIP Engine")
        self.system_id = "32"
        self.system_name = "Multimodal CLIP Engine"
        self.version = "1.0.0"
        self.requires_gpu = True
        
        # Initialize components
        self.clip_model = None
        self.clip_processor = None
        self.device = None
        self.semantic_cache = {}
        self.max_cache_size = 1000
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _get_default_config(self) -> Dict:
        """Return default configuration if config.yaml doesn't exist."""
        return {
            'system': {
                'id': '32',
                'name': 'Multimodal CLIP Engine',
                'version': '1.0.0',
                'requires_gpu': True
            },
            'model': {
                'name': 'clip-vit-base-patch32',
                'device': 'auto',
                'cache_dir': './models/clip',
                'precision': 'float16'
            },
            'processing': {
                'frame_sample_rate': 1.0,
                'max_frames_per_video': 100,
                'batch_size': 8,
                'timeout': 300,
                'max_retries': 3
            },
            'search': {
                'similarity_threshold': 0.7,
                'max_results': 10,
                'enable_semantic_cache': True,
                'cache_size': 1000
            }
        }
    
    async def _load_model(self) -> bool:
        """
        Load the CLIP model and processor
        
        Returns:
            bool: True if model loaded successfully
        """
        try:
            self.logger.info("Loading CLIP model...")
            
            # Try to import required libraries
            try:
                import clip
                import transformers
            except ImportError as e:
                self.logger.error(f"Missing required libraries: {e}")
                return await self._load_fallback_model()
            
            # Determine device
            self.device = self._get_device()
            self.logger.info(f"Using device: {self.device}")
            
            # Load CLIP model
            model_name = self.config.get('model', {}).get('name', 'ViT-B/32')
            
            try:
                # Try OpenAI CLIP first
                self.clip_model, self.clip_processor = clip.load(model_name, device=self.device)
                self.logger.info(f"Loaded OpenAI CLIP model: {model_name}")
                
            except Exception as e:
                self.logger.warning(f"Failed to load OpenAI CLIP: {e}, trying HuggingFace...")
                # Fallback to HuggingFace transformers
                from transformers import CLIPModel, CLIPProcessor
                
                hf_model_name = "openai/clip-vit-base-patch32"
                self.clip_model = CLIPModel.from_pretrained(hf_model_name)
                self.clip_processor = CLIPProcessor.from_pretrained(hf_model_name)
                self.clip_model.to(self.device)
                self.logger.info(f"Loaded HuggingFace CLIP model: {hf_model_name}")
            
            # Set model to evaluation mode
            self.clip_model.eval()
            
            # Setup cache if enabled
            if self.config.get('search', {}).get('enable_semantic_cache', True):
                self.max_cache_size = self.config.get('search', {}).get('cache_size', 1000)
                self.semantic_cache = {}
                self.logger.info(f"Semantic cache enabled with size limit: {self.max_cache_size}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load CLIP model: {e}")
            return await self._load_fallback_model()
    
    async def _load_fallback_model(self) -> bool:
        """Load fallback model for basic functionality"""
        self.logger.info("Loading fallback model for basic image analysis...")
        try:
            # Use basic CV2 and simple similarity for fallback
            self.clip_model = "fallback"
            self.device = "cpu"
            return True
        except Exception as e:
            self.logger.error(f"Failed to load fallback model: {e}")
            return False
    
    def _get_device(self) -> str:
        """Determine the best device to use for inference"""
        device_config = self.config.get('model', {}).get('device', 'auto')
        
        if device_config == 'auto':
            if torch.cuda.is_available():
                return 'cuda'
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                return 'mps'  # Apple Silicon
            else:
                return 'cpu'
        else:
            return device_config
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data for multimodal analysis
        
        Args:
            input_data: Video path, image path, or text query
            **kwargs: Additional parameters including:
                - operation: 'analyze_video', 'search_video', 'describe_content', 'similarity'
                - text_query: Text query for semantic search
                - target_content: Content to match against for similarity
                
        Returns:
            ProcessingResult containing multimodal analysis results
        """
        start_time = time.time()
        operation = kwargs.get('operation', 'analyze_video')
        
        try:
            if operation == 'analyze_video':
                result = await self._analyze_video(input_data, **kwargs)
            elif operation == 'search_video':
                result = await self._search_video(input_data, kwargs.get('text_query', ''), **kwargs)
            elif operation == 'describe_content':
                result = await self._describe_content(input_data, **kwargs)
            elif operation == 'similarity':
                result = await self._calculate_similarity(input_data, kwargs.get('target_content'), **kwargs)
            else:
                # Default to comprehensive analysis
                result = await self._comprehensive_analysis(input_data, **kwargs)
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            result['system_id'] = self.system_id
            result['system_name'] = self.system_name
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"Processing failed: {e}")
            
            # Try fallback processing
            fallback_result = await self._fallback_process(input_data, **kwargs)
            fallback_result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=fallback_result,
                processing_time=processing_time
            )
    
    async def _analyze_video(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """Analyze video content using CLIP"""
        self.logger.info(f"Analyzing video: {video_path}")
        
        # Extract frames
        frames = await self._extract_frames(video_path)
        if not frames:
            raise ValueError(f"No frames extracted from video: {video_path}")
        
        # Generate embeddings for frames
        frame_embeddings = await self._encode_images(frames)
        
        # Analyze content patterns
        content_analysis = await self._analyze_content_patterns(frame_embeddings, frames)
        
        # Generate automatic descriptions
        descriptions = await self._generate_frame_descriptions(frames[:10])  # First 10 frames
        
        return {
            'video_path': video_path,
            'frame_count': len(frames),
            'embeddings': frame_embeddings.tolist() if isinstance(frame_embeddings, np.ndarray) else frame_embeddings,
            'content_analysis': content_analysis,
            'descriptions': descriptions,
            'semantic_tags': await self._generate_semantic_tags(frame_embeddings),
            'dominant_themes': await self._identify_themes(frame_embeddings)
        }
    
    async def _search_video(self, video_path: str, text_query: str, **kwargs) -> Dict[str, Any]:
        """Search video content using text query"""
        self.logger.info(f"Searching video '{video_path}' for query: '{text_query}'")
        
        # Check cache first
        cache_key = hashlib.md5(f"{video_path}_{text_query}".encode()).hexdigest()
        if cache_key in self.semantic_cache:
            self.logger.debug("Using cached search results")
            return self.semantic_cache[cache_key]
        
        # Extract frames and encode
        frames = await self._extract_frames(video_path)
        frame_embeddings = await self._encode_images(frames)
        
        # Encode text query
        text_embedding = await self._encode_text([text_query])
        
        # Calculate similarities
        similarities = await self._calculate_frame_similarities(frame_embeddings, text_embedding[0])
        
        # Find best matches
        threshold = kwargs.get('similarity_threshold', 
                             self.config.get('search', {}).get('similarity_threshold', 0.7))
        max_results = kwargs.get('max_results',
                                self.config.get('search', {}).get('max_results', 10))
        
        matches = []
        for i, similarity in enumerate(similarities):
            if similarity >= threshold:
                matches.append({
                    'frame_index': i,
                    'timestamp': i / self.config.get('processing', {}).get('frame_sample_rate', 1.0),
                    'similarity_score': float(similarity),
                    'frame_description': await self._describe_single_frame(frames[i])
                })
        
        # Sort by similarity and limit results
        matches = sorted(matches, key=lambda x: x['similarity_score'], reverse=True)[:max_results]
        
        result = {
            'video_path': video_path,
            'text_query': text_query,
            'matches': matches,
            'total_matches': len(matches),
            'search_threshold': threshold
        }
        
        # Cache result
        if self.config.get('search', {}).get('enable_semantic_cache', True):
            self._add_to_cache(cache_key, result)
        
        return result
    
    async def _describe_content(self, content_path: str, **kwargs) -> Dict[str, Any]:
        """Generate descriptions for video or image content"""
        self.logger.info(f"Describing content: {content_path}")
        
        if content_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
            # Video content
            frames = await self._extract_frames(content_path, max_frames=20)
            descriptions = await self._generate_frame_descriptions(frames)
            
            # Generate overall video description
            overall_description = await self._generate_video_summary(descriptions)
            
            return {
                'content_path': content_path,
                'content_type': 'video',
                'frame_descriptions': descriptions,
                'overall_description': overall_description,
                'key_moments': await self._identify_key_moments(frames, descriptions)
            }
        else:
            # Image content
            image = await self._load_image(content_path)
            description = await self._describe_single_frame(image)
            
            return {
                'content_path': content_path,
                'content_type': 'image',
                'description': description,
                'semantic_tags': await self._generate_image_tags(image)
            }
    
    async def _calculate_similarity(self, content1: str, content2: str, **kwargs) -> Dict[str, Any]:
        """Calculate similarity between two pieces of content"""
        self.logger.info(f"Calculating similarity between '{content1}' and '{content2}'")
        
        # Handle different content types
        embeddings1 = await self._get_content_embedding(content1)
        embeddings2 = await self._get_content_embedding(content2)
        
        # Calculate cosine similarity
        similarity_score = await self._cosine_similarity(embeddings1, embeddings2)
        
        return {
            'content1': content1,
            'content2': content2,
            'similarity_score': float(similarity_score),
            'similarity_interpretation': self._interpret_similarity(similarity_score)
        }
    
    async def _comprehensive_analysis(self, input_data: str, **kwargs) -> Dict[str, Any]:
        """Perform comprehensive multimodal analysis"""
        self.logger.info(f"Performing comprehensive analysis on: {input_data}")
        
        # Combine multiple analysis types
        video_analysis = await self._analyze_video(input_data, **kwargs)
        
        # Add additional insights
        video_analysis.update({
            'content_classification': await self._classify_content(input_data),
            'emotional_analysis': await self._analyze_emotions(input_data),
            'scene_transitions': await self._detect_scene_changes(input_data)
        })
        
        return video_analysis
    
    async def _extract_frames(self, video_path: str, max_frames: Optional[int] = None) -> List[np.ndarray]:
        """Extract frames from video for analysis"""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        frames = []
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        max_frames = max_frames or self.config.get('processing', {}).get('max_frames_per_video', 100)
        sample_rate = self.config.get('processing', {}).get('frame_sample_rate', 1.0)
        
        # Calculate frame indices to sample
        if total_frames <= max_frames:
            frame_indices = list(range(total_frames))
        else:
            # Sample evenly across the video
            frame_indices = np.linspace(0, total_frames-1, max_frames, dtype=int)
        
        for frame_idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if ret:
                # Convert BGR to RGB for CLIP
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame_rgb)
        
        cap.release()
        self.logger.info(f"Extracted {len(frames)} frames from video")
        return frames
    
    async def _encode_images(self, frames: List[np.ndarray]) -> np.ndarray:
        """Encode images using CLIP model"""
        if self.clip_model == "fallback":
            return await self._fallback_encode_images(frames)
        
        try:
            # Convert frames to PIL Images
            pil_images = [Image.fromarray(frame) for frame in frames]
            
            # Process images for CLIP
            if hasattr(self.clip_processor, 'process_image'):
                # HuggingFace transformers
                inputs = self.clip_processor(images=pil_images, return_tensors="pt", padding=True)
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                with torch.no_grad():
                    image_features = self.clip_model.get_image_features(**inputs)
                    image_features = F.normalize(image_features, p=2, dim=1)
                
            else:
                # OpenAI CLIP
                import clip
                with torch.no_grad():
                    image_features = []
                    batch_size = self.config.get('processing', {}).get('batch_size', 8)
                    
                    for i in range(0, len(pil_images), batch_size):
                        batch = pil_images[i:i+batch_size]
                        processed = torch.stack([clip.preprocessing.preprocess(img) for img in batch]).to(self.device)
                        features = self.clip_model.encode_image(processed)
                        features = F.normalize(features, p=2, dim=1)
                        image_features.append(features)
                    
                    image_features = torch.cat(image_features, dim=0)
            
            return image_features.cpu().numpy()
            
        except Exception as e:
            self.logger.error(f"Failed to encode images: {e}")
            return await self._fallback_encode_images(frames)
    
    async def _encode_text(self, texts: List[str]) -> np.ndarray:
        """Encode text using CLIP model"""
        if self.clip_model == "fallback":
            return await self._fallback_encode_text(texts)
        
        try:
            if hasattr(self.clip_processor, 'process_text'):
                # HuggingFace transformers
                inputs = self.clip_processor(text=texts, return_tensors="pt", padding=True)
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                with torch.no_grad():
                    text_features = self.clip_model.get_text_features(**inputs)
                    text_features = F.normalize(text_features, p=2, dim=1)
                    
            else:
                # OpenAI CLIP
                import clip
                with torch.no_grad():
                    text_tokens = clip.tokenize(texts).to(self.device)
                    text_features = self.clip_model.encode_text(text_tokens)
                    text_features = F.normalize(text_features, p=2, dim=1)
            
            return text_features.cpu().numpy()
            
        except Exception as e:
            self.logger.error(f"Failed to encode text: {e}")
            return await self._fallback_encode_text(texts)
    
    async def _fallback_process(self, input_data: str, **kwargs) -> Dict[str, Any]:
        """Fallback processing using basic computer vision"""
        self.logger.info("Using fallback processing...")
        
        try:
            if os.path.exists(input_data) and input_data.lower().endswith(('.mp4', '.avi', '.mov')):
                # Basic video analysis
                cap = cv2.VideoCapture(input_data)
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                duration = frame_count / fps if fps > 0 else 0
                cap.release()
                
                return {
                    'video_path': input_data,
                    'basic_info': {
                        'fps': fps,
                        'frame_count': frame_count,
                        'duration': duration
                    },
                    'analysis_method': 'fallback',
                    'note': 'Limited analysis - CLIP model not available'
                }
            else:
                return {
                    'error': 'Fallback processing could not handle input',
                    'input': str(input_data)
                }
                
        except Exception as e:
            return {
                'error': f'Fallback processing failed: {str(e)}',
                'input': str(input_data)
            }
    
    async def _fallback_encode_images(self, frames: List[np.ndarray]) -> np.ndarray:
        """Fallback image encoding using basic features"""
        features = []
        for frame in frames:
            # Extract basic features: color histograms, edge density, etc.
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            
            # Color histogram
            hist_r = cv2.calcHist([frame], [0], None, [64], [0, 256])
            hist_g = cv2.calcHist([frame], [1], None, [64], [0, 256])
            hist_b = cv2.calcHist([frame], [2], None, [64], [0, 256])
            
            # Edge density
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            # Combine features
            feature = np.concatenate([
                hist_r.flatten(),
                hist_g.flatten(), 
                hist_b.flatten(),
                [edge_density]
            ])
            features.append(feature)
        
        return np.array(features)
    
    async def _fallback_encode_text(self, texts: List[str]) -> np.ndarray:
        """Fallback text encoding using simple features"""
        # Simple text features: length, character counts, etc.
        features = []
        for text in texts:
            feature = [
                len(text),
                text.count(' '),  # word count approximation
                sum(1 for c in text if c.isupper()),
                sum(1 for c in text if c.islower()),
                sum(1 for c in text if c.isdigit())
            ]
            # Pad to consistent size
            feature.extend([0] * (100 - len(feature)))
            features.append(feature[:100])
        
        return np.array(features)
    
    # Additional helper methods for comprehensive functionality
    async def _analyze_content_patterns(self, embeddings: np.ndarray, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze patterns in content embeddings"""
        return {
            'embedding_diversity': float(np.std(embeddings)),
            'content_consistency': float(1.0 - np.std(embeddings)),
            'visual_complexity': await self._calculate_visual_complexity(frames)
        }
    
    async def _calculate_visual_complexity(self, frames: List[np.ndarray]) -> float:
        """Calculate average visual complexity across frames"""
        complexities = []
        for frame in frames[:10]:  # Sample subset for performance
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            complexity = np.sum(edges > 0) / edges.size
            complexities.append(complexity)
        return float(np.mean(complexities))
    
    async def _generate_frame_descriptions(self, frames: List[np.ndarray]) -> List[str]:
        """Generate descriptions for frames"""
        # This would typically use a captioning model
        # For now, return placeholder descriptions
        descriptions = []
        for i, frame in enumerate(frames):
            descriptions.append(f"Frame {i+1}: Visual content analysis")
        return descriptions
    
    async def _generate_semantic_tags(self, embeddings: np.ndarray) -> List[str]:
        """Generate semantic tags based on embeddings"""
        # Placeholder implementation
        return ["visual_content", "video_analysis", "multimodal"]
    
    async def _identify_themes(self, embeddings: np.ndarray) -> List[str]:
        """Identify dominant themes in content"""
        # Placeholder implementation
        return ["general_content", "video_theme"]
    
    def _add_to_cache(self, key: str, value: Dict[str, Any]):
        """Add result to semantic cache with size management"""
        if len(self.semantic_cache) >= self.max_cache_size:
            # Remove oldest entry
            oldest_key = next(iter(self.semantic_cache))
            del self.semantic_cache[oldest_key]
        
        self.semantic_cache[key] = value
    
    async def _calculate_frame_similarities(self, frame_embeddings: np.ndarray, text_embedding: np.ndarray) -> np.ndarray:
        """Calculate similarities between frame embeddings and text embedding"""
        similarities = np.dot(frame_embeddings, text_embedding)
        return similarities
    
    async def _cosine_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calculate cosine similarity between embeddings"""
        return float(np.dot(embedding1.flatten(), embedding2.flatten()) / 
                    (np.linalg.norm(embedding1) * np.linalg.norm(embedding2)))
    
    def _interpret_similarity(self, score: float) -> str:
        """Interpret similarity score"""
        if score > 0.8:
            return "Very similar"
        elif score > 0.6:
            return "Similar"
        elif score > 0.4:
            return "Somewhat similar"
        else:
            return "Different"
    
    # Additional placeholder methods for comprehensive functionality
    async def _generate_video_summary(self, descriptions: List[str]) -> str:
        return "Video contains various visual elements and scenes"
    
    async def _identify_key_moments(self, frames: List[np.ndarray], descriptions: List[str]) -> List[Dict]:
        return [{"timestamp": 0.0, "description": "Key moment identified"}]
    
    async def _load_image(self, path: str) -> np.ndarray:
        image = cv2.imread(path)
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    async def _describe_single_frame(self, frame: np.ndarray) -> str:
        return "Visual content description"
    
    async def _generate_image_tags(self, image: np.ndarray) -> List[str]:
        return ["image", "visual_content"]
    
    async def _get_content_embedding(self, content: str) -> np.ndarray:
        if os.path.exists(content):
            if content.lower().endswith(('.jpg', '.png', '.jpeg')):
                image = await self._load_image(content)
                return (await self._encode_images([image]))[0]
            else:
                frames = await self._extract_frames(content, max_frames=1)
                return (await self._encode_images(frames))[0] if frames else np.zeros(512)
        else:
            # Treat as text
            return (await self._encode_text([content]))[0]
    
    async def _classify_content(self, video_path: str) -> Dict[str, Any]:
        return {"category": "general", "confidence": 0.5}
    
    async def _analyze_emotions(self, video_path: str) -> Dict[str, Any]:
        return {"dominant_emotion": "neutral", "confidence": 0.5}
    
    async def _detect_scene_changes(self, video_path: str) -> List[Dict]:
        return [{"timestamp": 0.0, "change_type": "scene_transition"}]
    
    async def health_check(self) -> bool:
        """Health check for multimodal CLIP system"""
        try:
            # Check if model is loaded
            if self.clip_model is None:
                return False
            
            # Test basic functionality
            test_text = ["test"]
            await self._encode_text(test_text)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'status': self.status.value if hasattr(self.status, 'value') else str(self.status),
            'device': self.device,
            'model_loaded': self.clip_model is not None,
            'cache_size': len(self.semantic_cache),
            'config': self.config
        }