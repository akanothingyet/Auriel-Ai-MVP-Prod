"""
Advanced Thumbnail Generation Engine
Combines Stable Diffusion, DALL-E, and video frame analysis for optimal thumbnails
"""

import os
import cv2
import numpy as np
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import json

logger = logging.getLogger(__name__)

@dataclass
class ThumbnailRequest:
    """Thumbnail generation request parameters"""
    video_path: str
    style_preference: str = "viral"  # viral, professional, creative, minimal
    target_platform: str = "youtube"  # youtube, tiktok, instagram, twitter
    include_text: bool = True
    text_content: Optional[str] = None
    color_scheme: Optional[str] = None
    face_prominence: float = 0.7  # 0-1 scale
    emotion_target: str = "excitement"  # excitement, curiosity, surprise, joy
    
@dataclass
class ThumbnailCandidate:
    """Generated thumbnail candidate with metadata"""
    image_path: str
    confidence_score: float
    predicted_ctr: float
    generation_method: str  # "frame_extraction", "ai_generated", "hybrid"
    face_prominence_score: float
    text_readability_score: float
    color_harmony_score: float
    platform_optimization_score: float
    metadata: Dict

class ThumbnailGenerator:
    """Advanced AI-powered thumbnail generation system"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.setup_ai_models()
        self.setup_style_templates()
        
    def setup_ai_models(self):
        """Initialize AI models for thumbnail generation"""
        try:
            # Stable Diffusion setup (optional - requires external API)
            self.stable_diffusion_enabled = self.config.get('enable_stable_diffusion', False)
            self.stable_diffusion_api_key = os.getenv('STABLE_DIFFUSION_API_KEY')
            
            # DALL-E setup (optional - requires OpenAI API)
            self.dalle_enabled = self.config.get('enable_dalle', False)
            self.dalle_api_key = os.getenv('OPENAI_API_KEY')
            
            # Local CV models always available
            self.cv_models_ready = True
            
            logger.info("Thumbnail generation AI models initialized")
            
        except Exception as e:
            logger.warning(f"Some AI models failed to initialize: {e}")
            self.stable_diffusion_enabled = False
            self.dalle_enabled = False
    
    def setup_style_templates(self):
        """Setup thumbnail style templates for different platforms"""
        self.style_templates = {
            'viral': {
                'colors': ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA726'],
                'fonts': ['impact', 'arial_bold', 'roboto_bold'],
                'effects': ['high_contrast', 'saturation_boost', 'glow'],
                'composition': 'rule_of_thirds'
            },
            'professional': {
                'colors': ['#2C3E50', '#3498DB', '#E74C3C', '#27AE60'],
                'fonts': ['roboto', 'open_sans', 'lato'],
                'effects': ['subtle_shadow', 'clean_lines'],
                'composition': 'centered'
            },
            'creative': {
                'colors': ['#9B59B6', '#E67E22', '#1ABC9C', '#F39C12'],
                'fonts': ['creative_sans', 'modern_bold'],
                'effects': ['gradient_overlay', 'artistic_blur'],
                'composition': 'dynamic'
            }
        }
    
    async def generate_thumbnails(self, request: ThumbnailRequest, 
                                count: int = 5) -> List[ThumbnailCandidate]:
        """Generate multiple thumbnail candidates using various methods"""
        candidates = []
        
        try:
            # Method 1: Extract and enhance best video frames
            frame_candidates = await self._generate_from_frames(request, count // 2)
            candidates.extend(frame_candidates)
            
            # Method 2: AI-generated thumbnails (if available)
            if self.stable_diffusion_enabled or self.dalle_enabled:
                ai_candidates = await self._generate_ai_thumbnails(request, count // 2)
                candidates.extend(ai_candidates)
            else:
                # Fallback: Enhanced frame processing
                enhanced_candidates = await self._generate_enhanced_frames(request, count // 2)
                candidates.extend(enhanced_candidates)
            
            # Sort by confidence score
            candidates.sort(key=lambda x: x.confidence_score, reverse=True)
            
            logger.info(f"Generated {len(candidates)} thumbnail candidates")
            return candidates[:count]
            
        except Exception as e:
            logger.error(f"Thumbnail generation failed: {e}")
            return []
    
    async def _generate_from_frames(self, request: ThumbnailRequest, 
                                  count: int) -> List[ThumbnailCandidate]:
        """Generate thumbnails from best video frames"""
        candidates = []
        
        try:
            # Extract key frames from video
            frames = await self._extract_key_frames(request.video_path)
            
            for i, frame in enumerate(frames[:count]):
                # Enhance frame for thumbnail use
                enhanced_frame = self._enhance_frame(frame, request)
                
                # Add text overlay if requested
                if request.include_text:
                    enhanced_frame = self._add_text_overlay(enhanced_frame, request)
                
                # Save thumbnail candidate
                thumbnail_path = f"thumbnails/frame_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                os.makedirs(os.path.dirname(thumbnail_path), exist_ok=True)
                cv2.imwrite(thumbnail_path, enhanced_frame)
                
                # Calculate scores
                scores = self._calculate_thumbnail_scores(enhanced_frame, request)
                
                candidate = ThumbnailCandidate(
                    image_path=thumbnail_path,
                    confidence_score=scores['overall'],
                    predicted_ctr=scores['predicted_ctr'],
                    generation_method="frame_extraction",
                    face_prominence_score=scores['face_prominence'],
                    text_readability_score=scores['text_readability'],
                    color_harmony_score=scores['color_harmony'],
                    platform_optimization_score=scores['platform_score'],
                    metadata={'frame_index': i, 'extraction_method': 'keyframe'}
                )
                
                candidates.append(candidate)
                
            return candidates
            
        except Exception as e:
            logger.error(f"Frame-based thumbnail generation failed: {e}")
            return []
    
    async def _generate_ai_thumbnails(self, request: ThumbnailRequest, 
                                    count: int) -> List[ThumbnailCandidate]:
        """Generate thumbnails using AI models (Stable Diffusion/DALL-E)"""
        candidates = []
        
        try:
            # Create AI prompt based on video content and request
            prompt = self._create_ai_prompt(request)
            
            for i in range(count):
                # Try Stable Diffusion first, fallback to DALL-E
                if self.stable_diffusion_enabled:
                    image_path = await self._generate_stable_diffusion(prompt, i)
                elif self.dalle_enabled:
                    image_path = await self._generate_dalle(prompt, i)
                else:
                    continue
                
                if image_path:
                    # Load and analyze generated image
                    image = cv2.imread(image_path)
                    scores = self._calculate_thumbnail_scores(image, request)
                    
                    candidate = ThumbnailCandidate(
                        image_path=image_path,
                        confidence_score=scores['overall'],
                        predicted_ctr=scores['predicted_ctr'],
                        generation_method="ai_generated",
                        face_prominence_score=scores['face_prominence'],
                        text_readability_score=scores['text_readability'],
                        color_harmony_score=scores['color_harmony'],
                        platform_optimization_score=scores['platform_score'],
                        metadata={'ai_prompt': prompt, 'generation_index': i}
                    )
                    
                    candidates.append(candidate)
            
            return candidates
            
        except Exception as e:
            logger.error(f"AI thumbnail generation failed: {e}")
            return []
    
    async def _generate_enhanced_frames(self, request: ThumbnailRequest, 
                                      count: int) -> List[ThumbnailCandidate]:
        """Generate enhanced thumbnails using advanced CV techniques"""
        candidates = []
        
        try:
            # Extract multiple frame candidates
            frames = await self._extract_diverse_frames(request.video_path, count * 2)
            
            for i, frame in enumerate(frames[:count]):
                # Apply advanced enhancement techniques
                enhanced = self._apply_viral_enhancements(frame, request)
                
                # Save enhanced thumbnail
                thumbnail_path = f"thumbnails/enhanced_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                os.makedirs(os.path.dirname(thumbnail_path), exist_ok=True)
                cv2.imwrite(thumbnail_path, enhanced)
                
                # Calculate comprehensive scores
                scores = self._calculate_thumbnail_scores(enhanced, request)
                
                candidate = ThumbnailCandidate(
                    image_path=thumbnail_path,
                    confidence_score=scores['overall'],
                    predicted_ctr=scores['predicted_ctr'],
                    generation_method="enhanced_frame",
                    face_prominence_score=scores['face_prominence'],
                    text_readability_score=scores['text_readability'],
                    color_harmony_score=scores['color_harmony'],
                    platform_optimization_score=scores['platform_score'],
                    metadata={'enhancement_type': 'viral', 'frame_diversity_index': i}
                )
                
                candidates.append(candidate)
            
            return candidates
            
        except Exception as e:
            logger.error(f"Enhanced frame generation failed: {e}")
            return []
    
    async def _extract_key_frames(self, video_path: str) -> List[np.ndarray]:
        """Extract key frames from video using scene detection"""
        frames = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Sample frames at strategic positions
            positions = [0.1, 0.3, 0.5, 0.7, 0.9]  # 10%, 30%, 50%, 70%, 90%
            
            for pos in positions:
                frame_idx = int(frame_count * pos)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                
                ret, frame = cap.read()
                if ret:
                    frames.append(frame)
            
            cap.release()
            return frames
            
        except Exception as e:
            logger.error(f"Key frame extraction failed: {e}")
            return []
    
    async def _extract_diverse_frames(self, video_path: str, count: int) -> List[np.ndarray]:
        """Extract diverse frames using histogram analysis"""
        frames = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Sample more frames and select most diverse
            sample_size = min(count * 3, 50)
            sample_frames = []
            
            for i in range(sample_size):
                frame_idx = int((frame_count / sample_size) * i)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                
                ret, frame = cap.read()
                if ret:
                    hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
                    sample_frames.append((frame, hist.flatten()))
            
            # Select most diverse frames
            selected_indices = self._select_diverse_frames(sample_frames, count)
            frames = [sample_frames[i][0] for i in selected_indices]
            
            cap.release()
            return frames
            
        except Exception as e:
            logger.error(f"Diverse frame extraction failed: {e}")
            return []
    
    def _select_diverse_frames(self, sample_frames: List[Tuple], count: int) -> List[int]:
        """Select most diverse frames based on histogram comparison"""
        if len(sample_frames) <= count:
            return list(range(len(sample_frames)))
        
        selected = [0]  # Always include first frame
        
        for _ in range(count - 1):
            max_distance = 0
            best_idx = 0
            
            for i, (frame, hist) in enumerate(sample_frames):
                if i in selected:
                    continue
                
                # Calculate minimum distance to selected frames
                min_dist = float('inf')
                for selected_idx in selected:
                    dist = cv2.compareHist(hist, sample_frames[selected_idx][1], 
                                         cv2.HISTCMP_CHISQR)
                    min_dist = min(min_dist, dist)
                
                if min_dist > max_distance:
                    max_distance = min_dist
                    best_idx = i
            
            selected.append(best_idx)
        
        return selected
    
    def _enhance_frame(self, frame: np.ndarray, request: ThumbnailRequest) -> np.ndarray:
        """Enhance frame for thumbnail use"""
        try:
            # Resize to thumbnail dimensions
            height, width = frame.shape[:2]
            aspect_ratio = width / height
            
            if aspect_ratio > 16/9:  # Wide frame
                new_width = 1280
                new_height = int(new_width / aspect_ratio)
            else:
                new_height = 720
                new_width = int(new_height * aspect_ratio)
            
            enhanced = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)
            
            # Apply style-specific enhancements
            style = request.style_preference
            if style == "viral":
                enhanced = self._apply_viral_style(enhanced)
            elif style == "professional":
                enhanced = self._apply_professional_style(enhanced)
            elif style == "creative":
                enhanced = self._apply_creative_style(enhanced)
            
            return enhanced
            
        except Exception as e:
            logger.error(f"Frame enhancement failed: {e}")
            return frame
    
    def _apply_viral_style(self, image: np.ndarray) -> np.ndarray:
        """Apply viral style enhancements"""
        try:
            # Increase saturation
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = hsv[:, :, 1] * 1.3  # Boost saturation
            image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            
            # Increase contrast
            image = cv2.convertScaleAbs(image, alpha=1.2, beta=10)
            
            # Apply unsharp mask for clarity
            gaussian = cv2.GaussianBlur(image, (0, 0), 2.0)
            image = cv2.addWeighted(image, 1.5, gaussian, -0.5, 0)
            
            return np.clip(image, 0, 255).astype(np.uint8)
            
        except Exception as e:
            logger.error(f"Viral style application failed: {e}")
            return image
    
    def _apply_professional_style(self, image: np.ndarray) -> np.ndarray:
        """Apply professional style enhancements"""
        try:
            # Subtle contrast adjustment
            image = cv2.convertScaleAbs(image, alpha=1.1, beta=5)
            
            # Noise reduction
            image = cv2.bilateralFilter(image, 9, 75, 75)
            
            return image
            
        except Exception as e:
            logger.error(f"Professional style application failed: {e}")
            return image
    
    def _apply_creative_style(self, image: np.ndarray) -> np.ndarray:
        """Apply creative style enhancements"""
        try:
            # Color grading
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            lab[:, :, 1] = lab[:, :, 1] * 1.1  # Adjust green-magenta
            lab[:, :, 2] = lab[:, :, 2] * 1.1  # Adjust blue-yellow
            image = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            
            # Slight vignette effect
            rows, cols = image.shape[:2]
            X_resultant_kernel = cv2.getGaussianKernel(cols, cols/4)
            Y_resultant_kernel = cv2.getGaussianKernel(rows, rows/4)
            resultant_kernel = Y_resultant_kernel * X_resultant_kernel.T
            mask = 255 * resultant_kernel / np.linalg.norm(resultant_kernel)
            
            for i in range(3):
                image[:, :, i] = image[:, :, i] * mask / 255
            
            return np.clip(image, 0, 255).astype(np.uint8)
            
        except Exception as e:
            logger.error(f"Creative style application failed: {e}")
            return image
    
    def _apply_viral_enhancements(self, frame: np.ndarray, request: ThumbnailRequest) -> np.ndarray:
        """Apply advanced viral enhancements"""
        try:
            # Start with basic enhancement
            enhanced = self._enhance_frame(frame, request)
            
            # Add platform-specific optimizations
            if request.target_platform == "youtube":
                enhanced = self._optimize_for_youtube(enhanced)
            elif request.target_platform == "tiktok":
                enhanced = self._optimize_for_tiktok(enhanced)
            elif request.target_platform == "instagram":
                enhanced = self._optimize_for_instagram(enhanced)
            
            return enhanced
            
        except Exception as e:
            logger.error(f"Viral enhancement failed: {e}")
            return frame
    
    def _optimize_for_youtube(self, image: np.ndarray) -> np.ndarray:
        """Optimize thumbnail for YouTube"""
        try:
            # YouTube prefers high contrast, bright thumbnails
            image = cv2.convertScaleAbs(image, alpha=1.3, beta=15)
            
            # Resize to YouTube thumbnail ratio (16:9)
            height, width = image.shape[:2]
            if width / height != 16/9:
                new_width = 1280
                new_height = 720
                image = cv2.resize(image, (new_width, new_height))
            
            return image
            
        except Exception as e:
            logger.error(f"YouTube optimization failed: {e}")
            return image
    
    def _optimize_for_tiktok(self, image: np.ndarray) -> np.ndarray:
        """Optimize thumbnail for TikTok"""
        try:
            # TikTok prefers vertical format (9:16)
            height, width = image.shape[:2]
            if height / width != 16/9:
                new_width = 720
                new_height = 1280
                image = cv2.resize(image, (new_width, new_height))
            
            # High saturation for mobile viewing
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = hsv[:, :, 1] * 1.4
            image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            
            return np.clip(image, 0, 255).astype(np.uint8)
            
        except Exception as e:
            logger.error(f"TikTok optimization failed: {e}")
            return image
    
    def _optimize_for_instagram(self, image: np.ndarray) -> np.ndarray:
        """Optimize thumbnail for Instagram"""
        try:
            # Instagram prefers square format (1:1)
            height, width = image.shape[:2]
            size = min(height, width)
            
            # Center crop to square
            y_start = (height - size) // 2
            x_start = (width - size) // 2
            image = image[y_start:y_start+size, x_start:x_start+size]
            
            # Resize to Instagram optimal size
            image = cv2.resize(image, (1080, 1080))
            
            # Apply Instagram-style filter (subtle warm tone)
            image = cv2.convertScaleAbs(image, alpha=1.05, beta=8)
            
            return image
            
        except Exception as e:
            logger.error(f"Instagram optimization failed: {e}")
            return image
    
    def _add_text_overlay(self, image: np.ndarray, request: ThumbnailRequest) -> np.ndarray:
        """Add optimized text overlay to thumbnail"""
        try:
            if not request.text_content:
                return image
            
            # Convert to PIL for better text rendering
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_image)
            
            # Calculate optimal font size and position
            img_width, img_height = pil_image.size
            font_size = max(30, img_width // 20)
            
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Add text with outline for better readability
            text = request.text_content[:50]  # Limit text length
            
            # Calculate text position
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (img_width - text_width) // 2
            y = img_height - text_height - 50  # Position near bottom
            
            # Draw text outline (black)
            outline_width = max(2, font_size // 15)
            for dx in range(-outline_width, outline_width + 1):
                for dy in range(-outline_width, outline_width + 1):
                    if dx != 0 or dy != 0:
                        draw.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0))
            
            # Draw main text (white)
            draw.text((x, y), text, font=font, fill=(255, 255, 255))
            
            # Convert back to OpenCV format
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            logger.error(f"Text overlay failed: {e}")
            return image
    
    def _calculate_thumbnail_scores(self, image: np.ndarray, request: ThumbnailRequest) -> Dict:
        """Calculate comprehensive thumbnail quality scores"""
        scores = {}
        
        try:
            # Face prominence score (placeholder - would use face detection)
            scores['face_prominence'] = 0.5  # Default score
            
            # Text readability score
            scores['text_readability'] = 0.8 if request.include_text else 1.0
            
            # Color harmony score (based on color distribution)
            scores['color_harmony'] = self._calculate_color_harmony(image)
            
            # Platform optimization score
            scores['platform_score'] = self._calculate_platform_score(image, request.target_platform)
            
            # Predicted CTR (simplified model)
            scores['predicted_ctr'] = (
                scores['face_prominence'] * 0.3 +
                scores['text_readability'] * 0.2 +
                scores['color_harmony'] * 0.25 +
                scores['platform_score'] * 0.25
            )
            
            # Overall confidence score
            scores['overall'] = scores['predicted_ctr'] * 0.8 + 0.2  # Add base confidence
            
            return scores
            
        except Exception as e:
            logger.error(f"Score calculation failed: {e}")
            return {
                'face_prominence': 0.5,
                'text_readability': 0.5,
                'color_harmony': 0.5,
                'platform_score': 0.5,
                'predicted_ctr': 0.5,
                'overall': 0.5
            }
    
    def _calculate_color_harmony(self, image: np.ndarray) -> float:
        """Calculate color harmony score based on color theory"""
        try:
            # Convert to HSV for better color analysis
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # Calculate color distribution
            h_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
            s_hist = cv2.calcHist([hsv], [1], None, [256], [0, 256])
            
            # Normalize histograms
            h_hist = h_hist.flatten() / h_hist.sum()
            s_hist = s_hist.flatten() / s_hist.sum()
            
            # Calculate harmony score based on dominant colors and saturation
            dominant_hues = np.argsort(h_hist)[-3:]  # Top 3 hues
            harmony_score = 1.0 - (np.std(dominant_hues) / 180.0)  # Lower std = better harmony
            
            # Factor in saturation - higher saturation generally better for thumbnails
            avg_saturation = np.average(np.arange(256), weights=s_hist) / 255.0
            
            final_score = (harmony_score * 0.6 + avg_saturation * 0.4)
            return np.clip(final_score, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Color harmony calculation failed: {e}")
            return 0.5
    
    def _calculate_platform_score(self, image: np.ndarray, platform: str) -> float:
        """Calculate platform-specific optimization score"""
        try:
            height, width = image.shape[:2]
            aspect_ratio = width / height
            
            if platform == "youtube":
                # YouTube prefers 16:9 ratio
                ideal_ratio = 16/9
                ratio_score = 1.0 - abs(aspect_ratio - ideal_ratio) / ideal_ratio
            elif platform == "tiktok":
                # TikTok prefers 9:16 ratio
                ideal_ratio = 9/16
                ratio_score = 1.0 - abs(aspect_ratio - ideal_ratio) / ideal_ratio
            elif platform == "instagram":
                # Instagram prefers 1:1 ratio
                ideal_ratio = 1.0
                ratio_score = 1.0 - abs(aspect_ratio - ideal_ratio)
            else:
                ratio_score = 0.7  # Default score
            
            # Factor in resolution
            resolution_score = min(1.0, (width * height) / (1280 * 720))
            
            return (ratio_score * 0.7 + resolution_score * 0.3)
            
        except Exception as e:
            logger.error(f"Platform score calculation failed: {e}")
            return 0.5
    
    def _create_ai_prompt(self, request: ThumbnailRequest) -> str:
        """Create AI prompt for thumbnail generation"""
        style_map = {
            'viral': 'eye-catching, high contrast, vibrant colors, dramatic',
            'professional': 'clean, professional, modern, sophisticated',
            'creative': 'artistic, unique, creative composition, stylized'
        }
        
        platform_map = {
            'youtube': 'optimized for YouTube thumbnails, 16:9 aspect ratio',
            'tiktok': 'mobile-first, vertical format, bold and attention-grabbing',
            'instagram': 'Instagram-style, square format, aesthetic'
        }
        
        prompt_parts = [
            f"Create a {style_map.get(request.style_preference, 'appealing')} thumbnail",
            f"with {request.emotion_target} emotion",
            f"{platform_map.get(request.target_platform, 'social media optimized')}",
            "high quality, professional, engaging"
        ]
        
        if request.text_content:
            prompt_parts.append(f"with text overlay saying '{request.text_content}'")
        
        if request.color_scheme:
            prompt_parts.append(f"using {request.color_scheme} color scheme")
        
        return ", ".join(prompt_parts)
    
    async def _generate_stable_diffusion(self, prompt: str, index: int) -> Optional[str]:
        """Generate thumbnail using Stable Diffusion"""
        try:
            logger.info(f"Generating Stable Diffusion thumbnail with prompt: {prompt}")
            
            # Try multiple Stable Diffusion approaches
            generated_path = None
            
            # Method 1: HuggingFace Diffusers (local)
            if not generated_path:
                generated_path = await self._generate_with_diffusers(prompt, index)
            
            # Method 2: Stability AI API (if key available)
            if not generated_path and self.stable_diffusion_api_key:
                generated_path = await self._generate_with_stability_api(prompt, index)
            
            # Method 3: Replicate API (alternative)
            if not generated_path:
                generated_path = await self._generate_with_replicate(prompt, index)
                
            return generated_path
            
        except Exception as e:
            logger.error(f"Stable Diffusion generation failed: {e}")
            return None
    
    async def _generate_with_diffusers(self, prompt: str, index: int) -> Optional[str]:
        """Generate using HuggingFace Diffusers library"""
        try:
            # Import diffusers locally to avoid startup dependency
            import torch
            from diffusers import StableDiffusionPipeline
            import gc
            
            # Use lightweight model for thumbnail generation
            model_id = "runwayml/stable-diffusion-v1-5"
            
            # Check if CUDA is available
            device = "cuda" if torch.cuda.is_available() else "cpu"
            torch_dtype = torch.float16 if device == "cuda" else torch.float32
            
            # Load pipeline with optimization
            pipe = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch_dtype,
                use_safetensors=True,
                variant="fp16" if device == "cuda" else None
            )
            
            if device == "cuda":
                pipe.enable_model_cpu_offload()  # Save memory
                pipe.enable_xformers_memory_efficient_attention()  # Faster inference
            
            pipe = pipe.to(device)
            
            # Generate thumbnail-optimized image
            thumbnail_prompt = f"{prompt}, thumbnail style, high quality, professional, 8K, ultra detailed"
            negative_prompt = "blurry, low quality, distorted, ugly, bad anatomy, watermark, text"
            
            # Generate image
            with torch.no_grad():
                image = pipe(
                    prompt=thumbnail_prompt,
                    negative_prompt=negative_prompt,
                    num_inference_steps=20,  # Fast generation
                    guidance_scale=7.5,
                    width=1024,
                    height=576,  # 16:9 aspect ratio
                    num_images_per_prompt=1
                ).images[0]
            
            # Save generated image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"thumbnails/sd_{index}_{timestamp}.jpg"
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Convert to cv2 format and optimize
            img_array = np.array(image)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Apply thumbnail-specific enhancements
            img_bgr = cv2.convertScaleAbs(img_bgr, alpha=1.2, beta=10)  # Increase contrast
            
            cv2.imwrite(output_path, img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            # Clean up GPU memory
            del pipe
            if device == "cuda":
                torch.cuda.empty_cache()
            gc.collect()
            
            logger.info(f"Generated Stable Diffusion thumbnail: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("Diffusers library not available, skipping local Stable Diffusion")
            return None
        except Exception as e:
            logger.error(f"Local Stable Diffusion generation failed: {e}")
            return None
    
    async def _generate_with_stability_api(self, prompt: str, index: int) -> Optional[str]:
        """Generate using Stability AI API"""
        try:
            import aiohttp
            import base64
            
            url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
            
            headers = {
                "Authorization": f"Bearer {self.stable_diffusion_api_key}",
                "Content-Type": "application/json",
            }
            
            payload = {
                "text_prompts": [
                    {
                        "text": f"{prompt}, thumbnail style, click-worthy, professional, high quality",
                        "weight": 1
                    },
                    {
                        "text": "blurry, low quality, distorted, watermark",
                        "weight": -1
                    }
                ],
                "cfg_scale": 7.5,
                "height": 576,
                "width": 1024,
                "samples": 1,
                "steps": 20,
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Save the generated image
                        for i, artifact in enumerate(data["artifacts"]):
                            if artifact["finishReason"] == "SUCCESS":
                                image_data = base64.b64decode(artifact["base64"])
                                
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                output_path = f"thumbnails/stability_{index}_{timestamp}.jpg"
                                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                                
                                with open(output_path, "wb") as f:
                                    f.write(image_data)
                                
                                logger.info(f"Generated Stability AI thumbnail: {output_path}")
                                return output_path
                    else:
                        logger.error(f"Stability AI API error: {response.status}")
                        return None
                        
        except ImportError:
            logger.warning("aiohttp not available for Stability AI API")
            return None
        except Exception as e:
            logger.error(f"Stability AI API generation failed: {e}")
            return None
    
    async def _generate_with_replicate(self, prompt: str, index: int) -> Optional[str]:
        """Generate using Replicate API as fallback"""
        try:
            import replicate
            
            # Use SDXL model on Replicate
            output = replicate.run(
                "stability-ai/sdxl:39ed52f2a78e934b3ba6e2a89f5b1c712de7dfea535525255b1aa35c5565e08b",
                input={
                    "prompt": f"{prompt}, thumbnail style, click-worthy, professional, ultra detailed",
                    "negative_prompt": "blurry, low quality, distorted, ugly, watermark",
                    "width": 1024,
                    "height": 576,
                    "num_inference_steps": 20,
                    "guidance_scale": 7.5,
                    "scheduler": "DPMSolverMultistep"
                }
            )
            
            if output:
                # Download the generated image
                import requests
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = f"thumbnails/replicate_{index}_{timestamp}.jpg"
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                response = requests.get(output[0])
                if response.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    
                    logger.info(f"Generated Replicate thumbnail: {output_path}")
                    return output_path
                        
        except ImportError:
            logger.warning("Replicate library not available")
            return None
        except Exception as e:
            logger.error(f"Replicate generation failed: {e}")
            return None
    
    async def _generate_dalle(self, prompt: str, index: int) -> Optional[str]:
        """Generate thumbnail using DALL-E (placeholder)"""
        try:
            # This would integrate with OpenAI DALL-E API
            logger.info(f"Would generate DALL-E thumbnail with prompt: {prompt}")
            return None  # Placeholder - would return actual image path
            
        except Exception as e:
            logger.error(f"DALL-E generation failed: {e}")
            return None