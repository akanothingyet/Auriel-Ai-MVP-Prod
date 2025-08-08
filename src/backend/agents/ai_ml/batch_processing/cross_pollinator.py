"""
Cross Pollinator - Shares successful patterns across videos in a batch
"""

import logging
from typing import List, Dict, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
import numpy as np
from collections import defaultdict
import torch
import torch.nn.functional as F
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class PatternTransfer:
    """Represents a pattern transfer between videos"""
    source_video: str
    target_video: str
    pattern_type: str
    pattern_data: Dict[str, Any]
    confidence: float
    expected_improvement: float
    applied: bool = False
    

class CrossPollinator:
    """
    Facilitates cross-pollination of successful patterns across videos
    in a batch to improve overall performance
    """
    
    def __init__(
        self,
        min_success_threshold: float = 0.7,
        transfer_confidence_threshold: float = 0.6,
        max_transfers_per_video: int = 5,
        enable_adaptive_transfer: bool = True
    ):
        self.min_success_threshold = min_success_threshold
        self.transfer_confidence_threshold = transfer_confidence_threshold
        self.max_transfers_per_video = max_transfers_per_video
        self.enable_adaptive_transfer = enable_adaptive_transfer
        
        # Pattern effectiveness tracking
        self.pattern_effectiveness: Dict[str, List[float]] = defaultdict(list)
        self.transfer_history: List[PatternTransfer] = []
        
        # Pattern categories for transfer
        self.transferable_patterns = {
            'visual_hooks': {
                'weight': 0.3,
                'compatibility_check': self._check_visual_compatibility
            },
            'audio_sync': {
                'weight': 0.25,
                'compatibility_check': self._check_audio_compatibility
            },
            'pacing_rhythm': {
                'weight': 0.2,
                'compatibility_check': self._check_pacing_compatibility
            },
            'text_timing': {
                'weight': 0.15,
                'compatibility_check': self._check_text_compatibility
            },
            'transition_effects': {
                'weight': 0.1,
                'compatibility_check': self._check_transition_compatibility
            }
        }
        
        logger.info("Initialized Cross Pollinator")
        
    async def pollinate_results(
        self,
        video_results: List[Any],  # ProcessingResult objects
        shared_context: Dict[str, Any]
    ) -> List[Any]:
        """
        Apply cross-pollination to video results
        
        Args:
            video_results: List of processing results
            shared_context: Shared context from batch processing
            
        Returns:
            Enhanced video results with transferred patterns
        """
        if len(video_results) < 2:
            return video_results
            
        # Identify successful videos (donors)
        successful_videos = [
            result for result in video_results
            if result.success_score >= self.min_success_threshold
        ]
        
        if not successful_videos:
            logger.info("No successful videos found for cross-pollination")
            return video_results
            
        # Identify videos that could benefit (recipients)
        recipient_videos = [
            result for result in video_results
            if result.success_score < self.min_success_threshold
        ]
        
        if not recipient_videos:
            logger.info("All videos successful, no cross-pollination needed")
            return video_results
            
        # Extract successful patterns
        successful_patterns = self._extract_successful_patterns(
            successful_videos,
            shared_context
        )
        
        # Calculate pattern transferability
        transfer_proposals = self._propose_transfers(
            successful_patterns,
            recipient_videos
        )
        
        # Apply transfers
        enhanced_results = self._apply_transfers(
            video_results,
            transfer_proposals
        )
        
        # Update shared context with transfer insights
        shared_context['cross_pollination'] = {
            'transfers_applied': len([t for t in transfer_proposals if t.applied]),
            'average_improvement': self._calculate_average_improvement(transfer_proposals),
            'top_patterns': self._get_top_patterns(successful_patterns)
        }
        
        return enhanced_results
        
    def _extract_successful_patterns(
        self,
        successful_videos: List[Any],
        shared_context: Dict[str, Any]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Extract patterns from successful videos"""
        patterns = defaultdict(list)
        
        for video in successful_videos:
            # Extract patterns by category
            for pattern_type in self.transferable_patterns:
                if pattern_type in video.patterns_detected:
                    pattern_data = {
                        'source_video': video.video_path,
                        'success_score': video.success_score,
                        'pattern_details': video.patterns_detected[pattern_type],
                        'context': self._extract_pattern_context(
                            video,
                            pattern_type,
                            shared_context
                        )
                    }
                    patterns[pattern_type].append(pattern_data)
                    
        # Sort patterns by success score
        for pattern_type in patterns:
            patterns[pattern_type].sort(
                key=lambda x: x['success_score'],
                reverse=True
            )
            
        return dict(patterns)
        
    def _extract_pattern_context(
        self,
        video_result: Any,
        pattern_type: str,
        shared_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract context information for a pattern"""
        context = {
            'video_duration': video_result.processing_time,
            'platform_target': shared_context.get('platform_target', 'general'),
            'optimization_profile': video_result.optimization_applied
        }
        
        # Add pattern-specific context
        if pattern_type == 'visual_hooks':
            context['visual_style'] = shared_context.get('style_profile', {})
        elif pattern_type == 'audio_sync':
            context['audio_profile'] = shared_context.get('audio_profile', {})
            
        return context
        
    def _propose_transfers(
        self,
        successful_patterns: Dict[str, List[Dict[str, Any]]],
        recipient_videos: List[Any]
    ) -> List[PatternTransfer]:
        """Propose pattern transfers from successful to recipient videos"""
        transfer_proposals = []
        
        for recipient in recipient_videos:
            video_transfers = []
            
            for pattern_type, patterns in successful_patterns.items():
                if not patterns:
                    continue
                    
                # Check compatibility and calculate transfer confidence
                for pattern in patterns[:3]:  # Consider top 3 patterns of each type
                    compatibility = self.transferable_patterns[pattern_type]['compatibility_check'](
                        pattern,
                        recipient
                    )
                    
                    if compatibility >= self.transfer_confidence_threshold:
                        # Calculate expected improvement
                        expected_improvement = self._calculate_expected_improvement(
                            pattern,
                            recipient,
                            pattern_type
                        )
                        
                        transfer = PatternTransfer(
                            source_video=pattern['source_video'],
                            target_video=recipient.video_path,
                            pattern_type=pattern_type,
                            pattern_data=pattern['pattern_details'],
                            confidence=compatibility,
                            expected_improvement=expected_improvement
                        )
                        
                        video_transfers.append(transfer)
                        
            # Select best transfers for this video
            video_transfers.sort(
                key=lambda x: x.expected_improvement * x.confidence,
                reverse=True
            )
            
            transfer_proposals.extend(
                video_transfers[:self.max_transfers_per_video]
            )
            
        return transfer_proposals
        
    def _check_visual_compatibility(
        self,
        pattern: Dict[str, Any],
        recipient: Any
    ) -> float:
        """Check if visual pattern is compatible with recipient video"""
        # Check resolution compatibility
        pattern_res = pattern['context'].get('resolution', '1920x1080')
        recipient_res = recipient.optimization_applied.get('resolution', '1920x1080')
        
        if pattern_res == recipient_res:
            compatibility = 1.0
        else:
            # Calculate resolution difference
            p_width, p_height = map(int, pattern_res.split('x'))
            r_width, r_height = map(int, recipient_res.split('x'))
            
            width_ratio = min(p_width, r_width) / max(p_width, r_width)
            height_ratio = min(p_height, r_height) / max(p_height, r_height)
            
            compatibility = (width_ratio + height_ratio) / 2
            
        # Check style compatibility
        if 'visual_style' in pattern['context']:
            # Would perform actual style comparison
            compatibility *= 0.8  # Placeholder
            
        return compatibility
        
    def _check_audio_compatibility(
        self,
        pattern: Dict[str, Any],
        recipient: Any
    ) -> float:
        """Check if audio pattern is compatible with recipient video"""
        # Check if recipient has audio
        if not recipient.optimization_applied.get('has_audio', True):
            return 0.0
            
        # Check tempo/rhythm compatibility
        pattern_tempo = pattern['pattern_details'].get('tempo', 120)
        
        # Would analyze recipient's audio characteristics
        compatibility = 0.8  # Placeholder
        
        return compatibility
        
    def _check_pacing_compatibility(
        self,
        pattern: Dict[str, Any],
        recipient: Any
    ) -> float:
        """Check if pacing pattern is compatible with recipient video"""
        # Check duration compatibility
        pattern_duration = pattern['context'].get('video_duration', 60)
        recipient_duration = recipient.processing_time
        
        duration_ratio = min(pattern_duration, recipient_duration) / \
                        max(pattern_duration, recipient_duration)
                        
        # Check content type compatibility
        content_match = 1.0
        if 'content_type' in pattern['context'] and hasattr(recipient, 'content_type'):
            content_match = 1.0 if pattern['context']['content_type'] == recipient.content_type else 0.7
            
        return duration_ratio * content_match
        
    def _check_text_compatibility(
        self,
        pattern: Dict[str, Any],
        recipient: Any
    ) -> float:
        """Check if text timing pattern is compatible"""
        # Check if recipient has text/captions
        if not recipient.optimization_applied.get('has_text', True):
            return 0.0
            
        # Language compatibility
        pattern_lang = pattern['pattern_details'].get('language', 'en')
        recipient_lang = recipient.optimization_applied.get('language', 'en')
        
        if pattern_lang == recipient_lang:
            return 1.0
        else:
            return 0.5  # Partial compatibility for different languages
            
    def _check_transition_compatibility(
        self,
        pattern: Dict[str, Any],
        recipient: Any
    ) -> float:
        """Check if transition effects are compatible"""
        # Check if recipient has multiple scenes
        if recipient.optimization_applied.get('scene_count', 1) < 2:
            return 0.0
            
        # Check style compatibility
        pattern_style = pattern['pattern_details'].get('style', 'modern')
        
        # Would perform actual style analysis
        return 0.8  # Placeholder
        
    def _calculate_expected_improvement(
        self,
        pattern: Dict[str, Any],
        recipient: Any,
        pattern_type: str
    ) -> float:
        """Calculate expected improvement from pattern transfer"""
        # Base improvement from pattern success
        base_improvement = pattern['success_score'] - recipient.success_score
        
        # Weight by pattern type importance
        pattern_weight = self.transferable_patterns[pattern_type]['weight']
        
        # Adjust based on historical effectiveness
        if pattern_type in self.pattern_effectiveness:
            historical_effectiveness = np.mean(
                self.pattern_effectiveness[pattern_type][-10:]
            )
            effectiveness_factor = historical_effectiveness
        else:
            effectiveness_factor = 0.5  # Default effectiveness
            
        # Calculate final expected improvement
        expected_improvement = base_improvement * pattern_weight * effectiveness_factor
        
        # Cap at reasonable maximum
        return min(expected_improvement, 0.3)  # Max 30% improvement
        
    def _apply_transfers(
        self,
        video_results: List[Any],
        transfer_proposals: List[PatternTransfer]
    ) -> List[Any]:
        """Apply pattern transfers to video results"""
        # Create mapping for quick lookup
        results_map = {
            result.video_path: result
            for result in video_results
        }
        
        # Group transfers by target video
        transfers_by_target = defaultdict(list)
        for transfer in transfer_proposals:
            transfers_by_target[transfer.target_video].append(transfer)
            
        # Apply transfers
        for target_video, transfers in transfers_by_target.items():
            if target_video not in results_map:
                continue
                
            target_result = results_map[target_video]
            
            # Apply each transfer
            for transfer in transfers:
                self._apply_single_transfer(target_result, transfer)
                transfer.applied = True
                
                # Record transfer
                self.transfer_history.append(transfer)
                
            # Update success score based on transfers
            total_improvement = sum(
                t.expected_improvement * t.confidence
                for t in transfers
            )
            
            # Apply improvement with diminishing returns
            improvement_factor = 1 - np.exp(-total_improvement)
            new_score = target_result.success_score + \
                       (1 - target_result.success_score) * improvement_factor
                       
            target_result.success_score = min(new_score, 0.95)  # Cap at 95%
            
            # Add transfer information to result
            target_result.shared_insights.extend([
                f"Applied {transfer.pattern_type} from {Path(transfer.source_video).stem}"
                for transfer in transfers
            ])
            
        return video_results
        
    def _apply_single_transfer(
        self,
        target_result: Any,
        transfer: PatternTransfer
    ):
        """Apply a single pattern transfer"""
        # Add pattern to detected patterns
        if transfer.pattern_type not in target_result.patterns_detected:
            target_result.patterns_detected[transfer.pattern_type] = transfer.pattern_data
        else:
            # Merge pattern data
            if isinstance(transfer.pattern_data, dict):
                target_result.patterns_detected[transfer.pattern_type].update(
                    transfer.pattern_data
                )
                
        # Update optimization recommendations
        if 'optimizations' not in target_result.optimization_applied:
            target_result.optimization_applied['optimizations'] = []
            
        target_result.optimization_applied['optimizations'].append({
            'type': transfer.pattern_type,
            'source': 'cross_pollination',
            'confidence': transfer.confidence,
            'details': transfer.pattern_data
        })
        
    def _calculate_average_improvement(
        self,
        transfers: List[PatternTransfer]
    ) -> float:
        """Calculate average improvement from transfers"""
        if not transfers:
            return 0.0
            
        improvements = [
            t.expected_improvement * t.confidence
            for t in transfers
            if t.applied
        ]
        
        return np.mean(improvements) if improvements else 0.0
        
    def _get_top_patterns(
        self,
        successful_patterns: Dict[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """Get top patterns across all categories"""
        all_patterns = []
        
        for pattern_type, patterns in successful_patterns.items():
            for pattern in patterns[:2]:  # Top 2 from each category
                all_patterns.append({
                    'type': pattern_type,
                    'success_score': pattern['success_score'],
                    'source': Path(pattern['source_video']).stem
                })
                
        # Sort by success score
        all_patterns.sort(key=lambda x: x['success_score'], reverse=True)
        
        return all_patterns[:5]  # Return top 5
        
    def update_pattern_effectiveness(
        self,
        pattern_type: str,
        actual_improvement: float
    ):
        """Update pattern effectiveness based on actual results"""
        self.pattern_effectiveness[pattern_type].append(actual_improvement)
        
        # Keep only recent history
        if len(self.pattern_effectiveness[pattern_type]) > 100:
            self.pattern_effectiveness[pattern_type] = \
                self.pattern_effectiveness[pattern_type][-50:]
                
    def get_transfer_statistics(self) -> Dict[str, Any]:
        """Get statistics about pattern transfers"""
        if not self.transfer_history:
            return {
                'total_transfers': 0,
                'average_confidence': 0.0,
                'average_improvement': 0.0,
                'pattern_distribution': {}
            }
            
        # Calculate statistics
        pattern_counts = defaultdict(int)
        total_confidence = 0.0
        total_improvement = 0.0
        
        for transfer in self.transfer_history:
            pattern_counts[transfer.pattern_type] += 1
            total_confidence += transfer.confidence
            total_improvement += transfer.expected_improvement
            
        return {
            'total_transfers': len(self.transfer_history),
            'average_confidence': total_confidence / len(self.transfer_history),
            'average_improvement': total_improvement / len(self.transfer_history),
            'pattern_distribution': dict(pattern_counts),
            'effectiveness_by_pattern': {
                pattern: np.mean(scores) if scores else 0.0
                for pattern, scores in self.pattern_effectiveness.items()
            }
        }
        
    def reset_transfer_history(self):
        """Reset transfer history for new batch"""
        self.transfer_history.clear()
        
        
from pathlib import Path  # Add this import at the top