"""
Thumbnail Intelligence Engine
Main orchestrator for AI-powered thumbnail generation and optimization
"""

import os
import cv2
import numpy as np
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from datetime import datetime
import json
import uuid

from .thumbnail_generator import ThumbnailGenerator, ThumbnailRequest, ThumbnailCandidate
from .ctr_predictor import CTRPredictor, CTRPrediction
from .face_prominence_optimizer import FaceProminenceOptimizer, OptimizationResult
from .text_overlay_optimizer import TextOverlayOptimizer, OptimizationResult as TextOptResult
from .ab_testing_framework import ABTestingFramework, ThumbnailVariant, TestConfiguration

logger = logging.getLogger(__name__)

@dataclass
class ThumbnailRequest:
    """Comprehensive thumbnail generation request"""
    video_path: str
    text_overlay: Optional[str] = None
    target_platform: str = "youtube"
    style_preference: str = "viral"
    audience_demographic: str = "general"
    optimization_goals: List[str] = None
    constraints: Dict[str, Any] = None
    
@dataclass
class ThumbnailResult:
    """Complete thumbnail generation result"""
    thumbnail_path: str
    predicted_ctr: float
    confidence_score: float
    face_prominence_score: float
    text_readability_score: float
    optimization_applied: List[str]
    ab_test_ready: bool
    metadata: Dict[str, Any]

class ThumbnailIntelligenceEngine:
    """Main orchestrator for thumbnail intelligence system"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.setup_components()
        self.setup_output_directory()
        
    def setup_components(self):
        """Initialize all AI components"""
        try:
            # Core generation components
            self.thumbnail_generator = ThumbnailGenerator(self.config.get('generator', {}))
            self.ctr_predictor = CTRPredictor(
                model_path=self.config.get('ctr_model_path'),
                config=self.config.get('ctr_predictor', {})
            )
            self.face_optimizer = FaceProminenceOptimizer(self.config.get('face_optimizer', {}))
            self.text_optimizer = TextOverlayOptimizer(self.config.get('text_optimizer', {}))
            
            # A/B testing framework
            self.ab_testing = ABTestingFramework(
                database_path=self.config.get('ab_test_db', 'thumbnail_tests.db'),
                config=self.config.get('ab_testing', {})
            )
            
            logger.info("Thumbnail intelligence components initialized")
            
        except Exception as e:
            logger.error(f"Component initialization failed: {e}")
            raise
    
    def setup_output_directory(self):
        """Setup output directory for thumbnails"""
        self.output_dir = Path(self.config.get('output_directory', 'generated_thumbnails'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.output_dir / 'candidates').mkdir(exist_ok=True)
        (self.output_dir / 'optimized').mkdir(exist_ok=True)
        (self.output_dir / 'ab_tests').mkdir(exist_ok=True)
    
    async def generate_optimal_thumbnail(self, request: ThumbnailRequest) -> ThumbnailResult:
        """Generate optimal thumbnail with full AI pipeline"""
        try:
            logger.info(f"Starting thumbnail generation for {request.video_path}")
            
            # Step 1: Generate initial thumbnail candidates
            generation_request = self._convert_to_generation_request(request)
            candidates = await self.thumbnail_generator.generate_thumbnails(
                generation_request, count=5
            )
            
            if not candidates:
                raise ValueError("No thumbnail candidates generated")
            
            # Step 2: Optimize each candidate
            optimized_candidates = []
            for candidate in candidates:
                optimized = await self._optimize_thumbnail_candidate(candidate, request)
                optimized_candidates.append(optimized)
            
            # Step 3: Select best candidate based on comprehensive scoring
            best_candidate = self._select_best_candidate(optimized_candidates, request)
            
            # Step 4: Generate final optimized thumbnail
            final_result = await self._generate_final_thumbnail(best_candidate, request)
            
            logger.info(f"Thumbnail generation completed: {final_result.thumbnail_path}")
            return final_result
            
        except Exception as e:
            logger.error(f"Thumbnail generation failed: {e}")
            return self._create_fallback_result(request, str(e))
    
    async def generate_ab_test_variants(self, request: ThumbnailRequest, 
                                      variant_count: int = 3) -> List[ThumbnailResult]:
        """Generate multiple variants for A/B testing"""
        try:
            logger.info(f"Generating {variant_count} A/B test variants")
            
            # Generate diverse candidates with different approaches
            variants = []
            
            for i in range(variant_count):
                # Modify request for variety
                variant_request = self._create_variant_request(request, i)
                
                # Generate thumbnail variant
                variant_result = await self.generate_optimal_thumbnail(variant_request)
                variant_result.ab_test_ready = True
                
                variants.append(variant_result)
            
            # Ensure variants are sufficiently different
            variants = self._ensure_variant_diversity(variants)
            
            logger.info(f"Generated {len(variants)} diverse A/B test variants")
            return variants
            
        except Exception as e:
            logger.error(f"A/B variant generation failed: {e}")
            return []
    
    async def create_ab_test(self, request: ThumbnailRequest, 
                           test_name: str, variants: List[ThumbnailResult]) -> str:
        """Create A/B test with generated variants"""
        try:
            # Convert results to thumbnail variants
            thumbnail_variants = []
            for i, result in enumerate(variants):
                variant = ThumbnailVariant(
                    variant_id=str(uuid.uuid4()),
                    name=f"variant_{i+1}",
                    image_path=result.thumbnail_path,
                    thumbnail_data={
                        'predicted_ctr': result.predicted_ctr,
                        'confidence_score': result.confidence_score,
                        'face_prominence_score': result.face_prominence_score,
                        'text_readability_score': result.text_readability_score,
                        'optimizations': result.optimization_applied
                    },
                    metadata=result.metadata
                )
                thumbnail_variants.append(variant)
            
            # Create test configuration
            test_config = TestConfiguration(
                test_name=test_name,
                platform=request.target_platform,
                target_audience={
                    'demographic': request.audience_demographic,
                    'platform': request.target_platform
                },
                success_metrics=['ctr', 'engagement_time'],
                test_duration=7,  # 7 days default
                minimum_sample_size=1000,
                significance_level=0.05,
                expected_effect_size=0.1
            )
            
            # Create A/B test
            test_id = self.ab_testing.create_ab_test(test_config, thumbnail_variants)
            
            logger.info(f"Created A/B test {test_id} with {len(variants)} variants")
            return test_id
            
        except Exception as e:
            logger.error(f"A/B test creation failed: {e}")
            return ""
    
    async def _optimize_thumbnail_candidate(self, candidate: ThumbnailCandidate,
                                          request: ThumbnailRequest) -> Dict[str, Any]:
        """Optimize a single thumbnail candidate"""
        try:
            # Load thumbnail image
            image = cv2.imread(candidate.image_path)
            if image is None:
                raise ValueError(f"Could not load thumbnail: {candidate.image_path}")
            
            optimizations = []
            optimized_image = image.copy()
            
            # Face prominence optimization
            face_result = self.face_optimizer.optimize_face_prominence(
                optimized_image, request.target_platform
            )
            
            if face_result.improvement_score > 0.1:  # Significant improvement
                optimized_image = face_result.optimized_image
                optimizations.extend(face_result.applied_transforms)
            
            # Text overlay optimization (if text provided)
            if request.text_overlay:
                text_result = self.text_optimizer.optimize_text_overlay(
                    optimized_image, 
                    request.text_overlay,
                    request.target_platform,
                    request.style_preference
                )
                
                if text_result.overall_improvement > 0.1:
                    optimized_image = text_result.optimized_image
                    optimizations.extend(text_result.applied_optimizations)
            
            # Save optimized image
            optimized_path = self.output_dir / 'optimized' / f"opt_{Path(candidate.image_path).name}"
            cv2.imwrite(str(optimized_path), optimized_image)
            
            # Predict CTR for optimized thumbnail
            ctr_prediction = self.ctr_predictor.predict_ctr(
                str(optimized_path),
                {
                    'platform': request.target_platform,
                    'has_face': face_result.original_prominence > 0.3,
                    'has_text': request.text_overlay is not None,
                    'style': request.style_preference
                }
            )
            
            return {
                'original_candidate': candidate,
                'optimized_path': str(optimized_path),
                'face_optimization': face_result,
                'text_optimization': text_result if request.text_overlay else None,
                'ctr_prediction': ctr_prediction,
                'optimizations_applied': optimizations,
                'final_image': optimized_image
            }
            
        except Exception as e:
            logger.error(f"Candidate optimization failed: {e}")
            return {
                'original_candidate': candidate,
                'optimized_path': candidate.image_path,
                'face_optimization': None,
                'text_optimization': None,
                'ctr_prediction': self.ctr_predictor.predict_ctr(candidate.image_path),
                'optimizations_applied': [],
                'final_image': image if 'image' in locals() else None
            }
    
    def _select_best_candidate(self, optimized_candidates: List[Dict], 
                              request: ThumbnailRequest) -> Dict[str, Any]:
        """Select best candidate based on comprehensive scoring"""
        try:
            scored_candidates = []
            
            for candidate in optimized_candidates:
                # Calculate composite score
                ctr_score = candidate['ctr_prediction'].predicted_ctr
                confidence_score = candidate['ctr_prediction'].confidence_score
                
                face_score = 0.5  # Default
                if candidate['face_optimization']:
                    face_score = candidate['face_optimization'].optimized_prominence
                
                text_score = 1.0  # Default (no text penalty)
                if candidate['text_optimization']:
                    text_score = candidate['text_optimization'].readability_scores[0].overall_score
                
                # Weighted composite score
                composite_score = (
                    ctr_score * 0.4 +
                    confidence_score * 0.2 +
                    face_score * 0.25 +
                    text_score * 0.15
                )
                
                # Platform-specific adjustments
                if request.target_platform == 'tiktok':
                    # Boost mobile-optimized thumbnails
                    composite_score *= 1.1 if face_score > 0.6 else 1.0
                elif request.target_platform == 'youtube':
                    # Boost high-contrast thumbnails
                    composite_score *= 1.1 if ctr_score > 0.08 else 1.0
                
                scored_candidates.append({
                    'candidate': candidate,
                    'composite_score': composite_score
                })
            
            # Sort by composite score
            scored_candidates.sort(key=lambda x: x['composite_score'], reverse=True)
            
            best = scored_candidates[0]['candidate']
            logger.info(f"Selected best candidate with score: {scored_candidates[0]['composite_score']:.3f}")
            
            return best
            
        except Exception as e:
            logger.error(f"Candidate selection failed: {e}")
            # Return first candidate as fallback
            return optimized_candidates[0] if optimized_candidates else {}
    
    async def _generate_final_thumbnail(self, best_candidate: Dict[str, Any],
                                      request: ThumbnailRequest) -> ThumbnailResult:
        """Generate final optimized thumbnail result"""
        try:
            # Create final thumbnail path
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_filename = f"thumbnail_{timestamp}.jpg"
            final_path = self.output_dir / final_filename
            
            # Copy optimized thumbnail to final location
            if best_candidate.get('final_image') is not None:
                cv2.imwrite(str(final_path), best_candidate['final_image'])
            else:
                # Fallback: copy from optimized path
                import shutil
                shutil.copy2(best_candidate['optimized_path'], final_path)
            
            # Extract metrics
            ctr_pred = best_candidate['ctr_prediction']
            face_opt = best_candidate.get('face_optimization')
            text_opt = best_candidate.get('text_optimization')
            
            # Calculate scores
            face_score = face_opt.optimized_prominence if face_opt else 0.5
            text_score = (text_opt.readability_scores[0].overall_score 
                         if text_opt and text_opt.readability_scores else 1.0)
            
            # Create result
            result = ThumbnailResult(
                thumbnail_path=str(final_path),
                predicted_ctr=ctr_pred.predicted_ctr,
                confidence_score=ctr_pred.confidence_score,
                face_prominence_score=face_score,
                text_readability_score=text_score,
                optimization_applied=best_candidate['optimizations_applied'],
                ab_test_ready=True,
                metadata={
                    'generation_method': 'ai_optimized',
                    'original_candidate': best_candidate['original_candidate'].metadata,
                    'platform_scores': ctr_pred.platform_scores,
                    'feature_importance': ctr_pred.feature_importance,
                    'request_params': {
                        'platform': request.target_platform,
                        'style': request.style_preference,
                        'text_overlay': request.text_overlay is not None
                    },
                    'generated_at': datetime.now().isoformat()
                }
            )
            
            # Save metadata
            metadata_path = final_path.with_suffix('.json')
            with open(metadata_path, 'w') as f:
                json.dump(result.__dict__, f, indent=2, default=str)
            
            return result
            
        except Exception as e:
            logger.error(f"Final thumbnail generation failed: {e}")
            return self._create_fallback_result(request, str(e))
    
    def _convert_to_generation_request(self, request: ThumbnailRequest):
        """Convert ThumbnailRequest to generator-specific request"""
        from .thumbnail_generator import ThumbnailRequest as GenRequest
        
        return GenRequest(
            video_path=request.video_path,
            style_preference=request.style_preference,
            target_platform=request.target_platform,
            include_text=request.text_overlay is not None,
            text_content=request.text_overlay,
            face_prominence=0.7,  # Default
            emotion_target="excitement"  # Default
        )
    
    def _create_variant_request(self, original_request: ThumbnailRequest, 
                               variant_index: int) -> ThumbnailRequest:
        """Create variant request for A/B testing"""
        variants = {
            0: {
                'style_preference': 'viral',
                'text_approach': 'bold'
            },
            1: {
                'style_preference': 'professional', 
                'text_approach': 'clean'
            },
            2: {
                'style_preference': 'creative',
                'text_approach': 'artistic'
            }
        }
        
        variant_config = variants.get(variant_index, variants[0])
        
        # Create modified request
        variant_request = ThumbnailRequest(
            video_path=original_request.video_path,
            text_overlay=original_request.text_overlay,
            target_platform=original_request.target_platform,
            style_preference=variant_config['style_preference'],
            audience_demographic=original_request.audience_demographic,
            optimization_goals=original_request.optimization_goals,
            constraints=original_request.constraints
        )
        
        return variant_request
    
    def _ensure_variant_diversity(self, variants: List[ThumbnailResult]) -> List[ThumbnailResult]:
        """Ensure A/B test variants are sufficiently different"""
        try:
            if len(variants) <= 1:
                return variants
            
            # Calculate similarity between variants
            diverse_variants = [variants[0]]  # Always include first
            
            for candidate in variants[1:]:
                is_diverse = True
                
                for existing in diverse_variants:
                    # Simple diversity check based on predicted CTR
                    ctr_diff = abs(candidate.predicted_ctr - existing.predicted_ctr)
                    face_diff = abs(candidate.face_prominence_score - existing.face_prominence_score)
                    
                    if ctr_diff < 0.02 and face_diff < 0.1:  # Too similar
                        is_diverse = False
                        break
                
                if is_diverse:
                    diverse_variants.append(candidate)
                
                if len(diverse_variants) >= 3:  # Limit variants
                    break
            
            logger.info(f"Selected {len(diverse_variants)} diverse variants from {len(variants)} candidates")
            return diverse_variants
            
        except Exception as e:
            logger.error(f"Variant diversity check failed: {e}")
            return variants[:3]  # Return first 3 as fallback
    
    def _create_fallback_result(self, request: ThumbnailRequest, 
                               error_msg: str) -> ThumbnailResult:
        """Create fallback result when generation fails"""
        try:
            # Create simple thumbnail from video frame
            fallback_path = self.output_dir / f"fallback_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            
            # Extract middle frame as fallback
            cap = cv2.VideoCapture(request.video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count // 2)
            
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                # Resize to standard thumbnail size
                frame = cv2.resize(frame, (1280, 720))
                cv2.imwrite(str(fallback_path), frame)
            else:
                # Create blank thumbnail
                blank = np.zeros((720, 1280, 3), dtype=np.uint8)
                cv2.putText(blank, "Thumbnail Generation Failed", (100, 360),
                          cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
                cv2.imwrite(str(fallback_path), blank)
            
            return ThumbnailResult(
                thumbnail_path=str(fallback_path),
                predicted_ctr=0.05,  # Average baseline
                confidence_score=0.3,
                face_prominence_score=0.5,
                text_readability_score=0.5,
                optimization_applied=['fallback_generation'],
                ab_test_ready=False,
                metadata={
                    'error': error_msg,
                    'generation_method': 'fallback',
                    'platform': request.target_platform
                }
            )
            
        except Exception as e:
            logger.error(f"Fallback result creation failed: {e}")
            # Return absolute fallback
            return ThumbnailResult(
                thumbnail_path="",
                predicted_ctr=0.05,
                confidence_score=0.1,
                face_prominence_score=0.5,
                text_readability_score=0.5,
                optimization_applied=[],
                ab_test_ready=False,
                metadata={'error': f"Complete failure: {error_msg}"}
            )
    
    def get_platform_recommendations(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific thumbnail recommendations"""
        recommendations = {
            'youtube': {
                'optimal_ctr_range': (0.08, 0.15),
                'font_size_range': (36, 120),
                'aspect_ratio': '16:9',
                'recommended_styles': ['viral', 'creative'],
                'key_elements': ['high_contrast', 'face_prominence', 'text_overlay'],
                'color_preferences': 'vibrant_colors'
            },
            'tiktok': {
                'optimal_ctr_range': (0.12, 0.25),
                'font_size_range': (24, 80),
                'aspect_ratio': '9:16',
                'recommended_styles': ['viral', 'creative'],
                'key_elements': ['mobile_optimized', 'high_saturation', 'bold_text'],
                'color_preferences': 'high_saturation'
            },
            'instagram': {
                'optimal_ctr_range': (0.06, 0.12),
                'font_size_range': (30, 100),
                'aspect_ratio': '1:1',
                'recommended_styles': ['professional', 'creative'],
                'key_elements': ['aesthetic_appeal', 'balanced_composition'],
                'color_preferences': 'warm_tones'
            },
            'twitter': {
                'optimal_ctr_range': (0.04, 0.08),
                'font_size_range': (28, 90),
                'aspect_ratio': '16:9',
                'recommended_styles': ['professional', 'viral'],
                'key_elements': ['clear_messaging', 'high_contrast'],
                'color_preferences': 'balanced'
            }
        }
        
        return recommendations.get(platform, recommendations['youtube'])
    
    def analyze_thumbnail_performance(self, thumbnail_path: str,
                                    actual_metrics: Dict[str, float]) -> Dict[str, Any]:
        """Analyze thumbnail performance against predictions"""
        try:
            # Load thumbnail and get predictions
            ctr_prediction = self.ctr_predictor.predict_ctr(thumbnail_path)
            
            # Compare with actual metrics
            actual_ctr = actual_metrics.get('ctr', 0.0)
            predicted_ctr = ctr_prediction.predicted_ctr
            
            # Calculate accuracy metrics
            ctr_error = abs(actual_ctr - predicted_ctr)
            ctr_accuracy = 1.0 - (ctr_error / max(actual_ctr, 0.001))
            
            analysis = {
                'prediction_accuracy': {
                    'ctr_predicted': predicted_ctr,
                    'ctr_actual': actual_ctr,
                    'ctr_error': ctr_error,
                    'ctr_accuracy': ctr_accuracy
                },
                'performance_category': self._categorize_performance(actual_ctr),
                'improvement_suggestions': self._generate_improvement_suggestions(
                    thumbnail_path, actual_metrics, ctr_prediction
                ),
                'learning_data': {
                    'thumbnail_features': ctr_prediction.feature_importance,
                    'actual_metrics': actual_metrics,
                    'timestamp': datetime.now().isoformat()
                }
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Performance analysis failed: {e}")
            return {'error': str(e)}
    
    def _categorize_performance(self, actual_ctr: float) -> str:
        """Categorize thumbnail performance"""
        if actual_ctr >= 0.15:
            return 'excellent'
        elif actual_ctr >= 0.10:
            return 'good'
        elif actual_ctr >= 0.05:
            return 'average'
        else:
            return 'poor'
    
    def _generate_improvement_suggestions(self, thumbnail_path: str,
                                        actual_metrics: Dict[str, float],
                                        prediction: CTRPrediction) -> List[str]:
        """Generate suggestions for thumbnail improvement"""
        suggestions = []
        
        try:
            actual_ctr = actual_metrics.get('ctr', 0.0)
            
            if actual_ctr < 0.05:
                suggestions.append("Consider increasing face prominence in thumbnail")
                suggestions.append("Try brighter, high-contrast colors")
                suggestions.append("Test different text overlay positions")
            
            if actual_ctr < prediction.predicted_ctr * 0.8:
                suggestions.append("Actual performance below prediction - consider A/B testing variants")
            
            # Feature-specific suggestions
            feature_importance = prediction.feature_importance
            if feature_importance.get('face_presence', 0) > 0.3 and actual_ctr < 0.08:
                suggestions.append("Face detection indicates faces present - optimize face positioning")
            
            if feature_importance.get('text_overlay', 0) > 0.2 and actual_ctr < 0.06:
                suggestions.append("Text overlay detected - improve text readability and contrast")
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Improvement suggestions generation failed: {e}")
            return ["Unable to generate suggestions due to analysis error"]