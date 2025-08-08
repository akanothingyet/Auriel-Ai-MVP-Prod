"""
Pattern Recognition Accuracy Testing
Tests pattern matching algorithms for precision, recall, and F1 scores
"""

import pytest
import numpy as np
from typing import Dict, List, Tuple, Any, Set
from dataclasses import dataclass
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
import json
from pathlib import Path
import tempfile
from collections import defaultdict
from unittest.mock import Mock, patch

from backend.agents.ai_ml.patterns.pattern_recognizer import PatternRecognizer
from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase


@dataclass
class Pattern:
    """Represents a pattern for testing"""
    pattern_id: str
    pattern_type: str
    features: np.ndarray
    confidence: float
    metadata: Dict[str, Any]


@dataclass
class PatternMatch:
    """Represents a pattern match result"""
    pattern_id: str
    confidence: float
    location: Tuple[int, int]  # start, end frame/position
    match_type: str


class PatternRecognitionAccuracyTester:
    """Test pattern recognition accuracy"""
    
    def __init__(self):
        self.test_results = {}
        self.confusion_matrices = {}
        self.pattern_types = [
            'hook_pattern', 'emotion_peak', 'engagement_spike',
            'viral_moment', 'story_arc', 'audio_pattern'
        ]
    
    def test_pattern_detection_accuracy(
        self,
        recognizer: PatternRecognizer,
        test_data: List[Tuple[Any, List[Pattern]]],
        confidence_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        Test pattern detection accuracy
        
        Args:
            recognizer: Pattern recognizer to test
            test_data: List of (input_data, ground_truth_patterns)
            confidence_threshold: Minimum confidence for detection
            
        Returns:
            Dict with accuracy metrics
        """
        all_predictions = []
        all_ground_truth = []
        pattern_type_metrics = defaultdict(lambda: {
            'true_positives': 0,
            'false_positives': 0,
            'false_negatives': 0
        })
        
        for input_data, ground_truth_patterns in test_data:
            # Get predictions
            detected_patterns = recognizer.recognize_patterns(
                input_data, confidence_threshold=confidence_threshold
            )
            
            # Convert to pattern matches for comparison
            detected_matches = self._convert_to_matches(detected_patterns)
            ground_truth_matches = self._convert_to_matches(ground_truth_patterns)
            
            # Calculate metrics for each pattern type
            for pattern_type in self.pattern_types:
                detected_type = [m for m in detected_matches if m.match_type == pattern_type]
                ground_truth_type = [m for m in ground_truth_matches if m.match_type == pattern_type]
                
                tp, fp, fn = self._calculate_pattern_metrics(
                    detected_type, ground_truth_type
                )
                
                pattern_type_metrics[pattern_type]['true_positives'] += tp
                pattern_type_metrics[pattern_type]['false_positives'] += fp
                pattern_type_metrics[pattern_type]['false_negatives'] += fn
        
        # Calculate overall metrics
        results = {
            'pattern_type_metrics': {},
            'overall_metrics': {
                'total_true_positives': 0,
                'total_false_positives': 0,
                'total_false_negatives': 0
            }
        }
        
        for pattern_type, metrics in pattern_type_metrics.items():
            tp = metrics['true_positives']
            fp = metrics['false_positives']
            fn = metrics['false_negatives']
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
            
            results['pattern_type_metrics'][pattern_type] = {
                'precision': precision,
                'recall': recall,
                'f1_score': f1,
                'true_positives': tp,
                'false_positives': fp,
                'false_negatives': fn
            }
            
            results['overall_metrics']['total_true_positives'] += tp
            results['overall_metrics']['total_false_positives'] += fp
            results['overall_metrics']['total_false_negatives'] += fn
        
        # Calculate overall precision, recall, F1
        total_tp = results['overall_metrics']['total_true_positives']
        total_fp = results['overall_metrics']['total_false_positives']
        total_fn = results['overall_metrics']['total_false_negatives']
        
        results['overall_metrics']['precision'] = (
            total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0
        )
        results['overall_metrics']['recall'] = (
            total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0
        )
        results['overall_metrics']['f1_score'] = (
            2 * (results['overall_metrics']['precision'] * results['overall_metrics']['recall']) /
            (results['overall_metrics']['precision'] + results['overall_metrics']['recall'])
            if (results['overall_metrics']['precision'] + results['overall_metrics']['recall']) > 0 else 0
        )
        
        self.test_results['pattern_detection_accuracy'] = results
        return results
    
    def test_false_positive_rate(
        self,
        recognizer: PatternRecognizer,
        negative_samples: List[Any],
        confidence_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        Test false positive rate on negative samples
        
        Args:
            recognizer: Pattern recognizer to test
            negative_samples: Samples that should have no patterns
            confidence_threshold: Minimum confidence for detection
            
        Returns:
            Dict with false positive analysis
        """
        false_positive_counts = defaultdict(int)
        total_false_positives = 0
        
        for sample in negative_samples:
            detected_patterns = recognizer.recognize_patterns(
                sample, confidence_threshold=confidence_threshold
            )
            
            # All detections are false positives
            for pattern in detected_patterns:
                false_positive_counts[pattern.pattern_type] += 1
                total_false_positives += 1
        
        results = {
            'total_negative_samples': len(negative_samples),
            'total_false_positives': total_false_positives,
            'false_positive_rate': total_false_positives / len(negative_samples) if negative_samples else 0,
            'false_positives_by_type': dict(false_positive_counts),
            'average_false_positives_per_sample': total_false_positives / len(negative_samples) if negative_samples else 0
        }
        
        self.test_results['false_positive_analysis'] = results
        return results
    
    def test_pattern_consistency(
        self,
        recognizer: PatternRecognizer,
        test_sample: Any,
        n_runs: int = 10,
        confidence_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        Test consistency of pattern detection across multiple runs
        
        Args:
            recognizer: Pattern recognizer to test
            test_sample: Sample to test repeatedly
            n_runs: Number of runs
            confidence_threshold: Minimum confidence
            
        Returns:
            Dict with consistency analysis
        """
        all_detections = []
        
        for _ in range(n_runs):
            detected_patterns = recognizer.recognize_patterns(
                test_sample, confidence_threshold=confidence_threshold
            )
            all_detections.append(detected_patterns)
        
        # Analyze consistency
        pattern_frequencies = defaultdict(int)
        confidence_variations = defaultdict(list)
        
        for detection_set in all_detections:
            detected_ids = set()
            for pattern in detection_set:
                pattern_key = f"{pattern.pattern_id}_{pattern.pattern_type}"
                detected_ids.add(pattern_key)
                confidence_variations[pattern_key].append(pattern.confidence)
            
            for pattern_id in detected_ids:
                pattern_frequencies[pattern_id] += 1
        
        # Calculate consistency metrics
        consistency_scores = {}
        for pattern_id, frequency in pattern_frequencies.items():
            consistency_scores[pattern_id] = frequency / n_runs
        
        # Calculate confidence stability
        confidence_stability = {}
        for pattern_id, confidences in confidence_variations.items():
            if len(confidences) > 1:
                confidence_stability[pattern_id] = {
                    'mean': np.mean(confidences),
                    'std': np.std(confidences),
                    'cv': np.std(confidences) / np.mean(confidences) if np.mean(confidences) > 0 else 0
                }
        
        results = {
            'n_runs': n_runs,
            'consistency_scores': consistency_scores,
            'average_consistency': np.mean(list(consistency_scores.values())) if consistency_scores else 0,
            'perfectly_consistent_patterns': sum(1 for score in consistency_scores.values() if score == 1.0),
            'confidence_stability': confidence_stability,
            'inconsistent_patterns': [p for p, score in consistency_scores.items() if score < 0.8]
        }
        
        self.test_results['pattern_consistency'] = results
        return results
    
    def test_temporal_stability(
        self,
        recognizer: PatternRecognizer,
        temporal_sequence: List[Any],
        expected_patterns: List[List[Pattern]],
        confidence_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """
        Test temporal stability of pattern detection
        
        Args:
            recognizer: Pattern recognizer to test
            temporal_sequence: Sequence of temporal data
            expected_patterns: Expected patterns at each time step
            confidence_threshold: Minimum confidence
            
        Returns:
            Dict with temporal stability analysis
        """
        temporal_results = []
        pattern_continuity = defaultdict(list)
        
        for t, (data, expected) in enumerate(zip(temporal_sequence, expected_patterns)):
            detected = recognizer.recognize_patterns(
                data, confidence_threshold=confidence_threshold
            )
            
            # Track pattern continuity
            for pattern in detected:
                pattern_continuity[pattern.pattern_id].append(t)
            
            # Calculate accuracy at this time step
            detected_matches = self._convert_to_matches(detected)
            expected_matches = self._convert_to_matches(expected)
            
            tp, fp, fn = self._calculate_pattern_metrics(detected_matches, expected_matches)
            
            temporal_results.append({
                'time_step': t,
                'true_positives': tp,
                'false_positives': fp,
                'false_negatives': fn,
                'precision': tp / (tp + fp) if (tp + fp) > 0 else 0,
                'recall': tp / (tp + fn) if (tp + fn) > 0 else 0
            })
        
        # Analyze temporal stability
        stability_scores = {}
        for pattern_id, time_steps in pattern_continuity.items():
            if len(time_steps) > 1:
                # Check for gaps in detection
                gaps = []
                for i in range(1, len(time_steps)):
                    gap = time_steps[i] - time_steps[i-1] - 1
                    if gap > 0:
                        gaps.append(gap)
                
                stability_scores[pattern_id] = {
                    'detection_count': len(time_steps),
                    'first_detection': time_steps[0],
                    'last_detection': time_steps[-1],
                    'max_gap': max(gaps) if gaps else 0,
                    'average_gap': np.mean(gaps) if gaps else 0,
                    'continuous': len(gaps) == 0
                }
        
        # Calculate overall temporal metrics
        avg_precision = np.mean([r['precision'] for r in temporal_results])
        avg_recall = np.mean([r['recall'] for r in temporal_results])
        
        results = {
            'temporal_sequence_length': len(temporal_sequence),
            'temporal_results': temporal_results,
            'average_precision': avg_precision,
            'average_recall': avg_recall,
            'pattern_stability': stability_scores,
            'stable_patterns': sum(1 for s in stability_scores.values() if s['continuous'])
        }
        
        self.test_results['temporal_stability'] = results
        return results
    
    def test_edge_cases(
        self,
        recognizer: PatternRecognizer,
        edge_cases: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Test pattern recognition on edge cases
        
        Args:
            recognizer: Pattern recognizer to test
            edge_cases: Dict of edge case name to test data
            
        Returns:
            Dict with edge case test results
        """
        edge_case_results = {}
        
        for case_name, case_data in edge_cases.items():
            try:
                # Test recognition
                detected = recognizer.recognize_patterns(case_data)
                
                edge_case_results[case_name] = {
                    'success': True,
                    'patterns_detected': len(detected),
                    'error': None
                }
                
                # Special checks for specific edge cases
                if case_name == 'empty_input':
                    edge_case_results[case_name]['handled_correctly'] = len(detected) == 0
                elif case_name == 'noisy_input':
                    # Check if confidence is appropriately low
                    avg_confidence = np.mean([p.confidence for p in detected]) if detected else 0
                    edge_case_results[case_name]['average_confidence'] = avg_confidence
                    edge_case_results[case_name]['handled_correctly'] = avg_confidence < 0.5
                elif case_name == 'very_long_input':
                    # Check processing completed
                    edge_case_results[case_name]['handled_correctly'] = True
                
            except Exception as e:
                edge_case_results[case_name] = {
                    'success': False,
                    'patterns_detected': 0,
                    'error': str(e)
                }
        
        results = {
            'total_edge_cases': len(edge_cases),
            'successful_cases': sum(1 for r in edge_case_results.values() if r['success']),
            'edge_case_results': edge_case_results
        }
        
        self.test_results['edge_case_testing'] = results
        return results
    
    def generate_accuracy_report(self) -> Dict[str, Any]:
        """Generate comprehensive accuracy report"""
        report = {
            'test_results': self.test_results,
            'summary': {},
            'recommendations': []
        }
        
        # Summarize key metrics
        if 'pattern_detection_accuracy' in self.test_results:
            accuracy_data = self.test_results['pattern_detection_accuracy']
            report['summary']['overall_precision'] = accuracy_data['overall_metrics']['precision']
            report['summary']['overall_recall'] = accuracy_data['overall_metrics']['recall']
            report['summary']['overall_f1_score'] = accuracy_data['overall_metrics']['f1_score']
            
            # Find worst performing pattern types
            worst_patterns = []
            for pattern_type, metrics in accuracy_data['pattern_type_metrics'].items():
                if metrics['f1_score'] < 0.8:
                    worst_patterns.append((pattern_type, metrics['f1_score']))
            
            if worst_patterns:
                report['recommendations'].append(
                    f"Improve detection for patterns: {', '.join([p[0] for p in worst_patterns])}"
                )
        
        if 'false_positive_analysis' in self.test_results:
            fp_data = self.test_results['false_positive_analysis']
            report['summary']['false_positive_rate'] = fp_data['false_positive_rate']
            
            if fp_data['false_positive_rate'] > 0.1:
                report['recommendations'].append(
                    "High false positive rate detected. Consider adjusting confidence thresholds."
                )
        
        if 'pattern_consistency' in self.test_results:
            consistency_data = self.test_results['pattern_consistency']
            report['summary']['average_consistency'] = consistency_data['average_consistency']
            
            if consistency_data['average_consistency'] < 0.9:
                report['recommendations'].append(
                    "Pattern detection inconsistency detected. Review feature extraction stability."
                )
        
        return report
    
    def _convert_to_matches(self, patterns: List[Pattern]) -> List[PatternMatch]:
        """Convert patterns to pattern matches for comparison"""
        matches = []
        for pattern in patterns:
            match = PatternMatch(
                pattern_id=pattern.pattern_id,
                confidence=pattern.confidence,
                location=(0, 0),  # Default location
                match_type=pattern.pattern_type
            )
            matches.append(match)
        return matches
    
    def _calculate_pattern_metrics(
        self,
        detected: List[PatternMatch],
        ground_truth: List[PatternMatch],
        iou_threshold: float = 0.5
    ) -> Tuple[int, int, int]:
        """Calculate true positives, false positives, and false negatives"""
        tp = 0
        matched_gt = set()
        
        # Calculate true positives
        for det in detected:
            for i, gt in enumerate(ground_truth):
                if i in matched_gt:
                    continue
                    
                if det.match_type == gt.match_type:
                    # Simple matching based on type and confidence
                    if abs(det.confidence - gt.confidence) < 0.2:
                        tp += 1
                        matched_gt.add(i)
                        break
        
        fp = len(detected) - tp
        fn = len(ground_truth) - tp
        
        return tp, fp, fn


class TestPatternRecognitionAccuracy:
    """Test cases for pattern recognition accuracy"""
    
    @pytest.fixture
    def mock_recognizer(self):
        """Create mock pattern recognizer"""
        recognizer = Mock(spec=PatternRecognizer)
        
        def mock_recognize(data, confidence_threshold=0.7):
            # Simulate pattern recognition with some randomness
            patterns = []
            if hasattr(data, 'shape') and data.shape[0] > 100:
                patterns.append(Pattern(
                    pattern_id="hook_1",
                    pattern_type="hook_pattern",
                    features=np.random.rand(128),
                    confidence=0.85,
                    metadata={}
                ))
            if np.random.rand() > 0.3:
                patterns.append(Pattern(
                    pattern_id="emotion_1",
                    pattern_type="emotion_peak",
                    features=np.random.rand(128),
                    confidence=0.75,
                    metadata={}
                ))
            return patterns
        
        recognizer.recognize_patterns = mock_recognize
        return recognizer
    
    @pytest.fixture
    def test_data(self):
        """Create test data with ground truth"""
        test_samples = []
        for i in range(10):
            data = np.random.randn(200, 10)
            ground_truth = [
                Pattern(
                    pattern_id=f"hook_{i}",
                    pattern_type="hook_pattern",
                    features=np.random.rand(128),
                    confidence=0.85,
                    metadata={}
                ),
                Pattern(
                    pattern_id=f"emotion_{i}",
                    pattern_type="emotion_peak",
                    features=np.random.rand(128),
                    confidence=0.75,
                    metadata={}
                )
            ]
            test_samples.append((data, ground_truth))
        return test_samples
    
    @pytest.fixture
    def accuracy_tester(self):
        """Create accuracy tester instance"""
        return PatternRecognitionAccuracyTester()
    
    def test_pattern_detection_accuracy(self, mock_recognizer, test_data, accuracy_tester):
        """Test pattern detection accuracy calculation"""
        results = accuracy_tester.test_pattern_detection_accuracy(
            mock_recognizer, test_data
        )
        
        assert 'pattern_type_metrics' in results
        assert 'overall_metrics' in results
        assert 'precision' in results['overall_metrics']
        assert 0 <= results['overall_metrics']['precision'] <= 1
        assert 'recall' in results['overall_metrics']
        assert 0 <= results['overall_metrics']['recall'] <= 1
        assert 'f1_score' in results['overall_metrics']
    
    def test_false_positive_rate(self, mock_recognizer, accuracy_tester):
        """Test false positive rate calculation"""
        negative_samples = [np.random.randn(50, 10) for _ in range(20)]
        
        results = accuracy_tester.test_false_positive_rate(
            mock_recognizer, negative_samples
        )
        
        assert 'total_negative_samples' in results
        assert 'total_false_positives' in results
        assert 'false_positive_rate' in results
        assert 0 <= results['false_positive_rate'] <= 1
    
    def test_pattern_consistency(self, mock_recognizer, accuracy_tester):
        """Test pattern consistency across runs"""
        test_sample = np.random.randn(200, 10)
        
        results = accuracy_tester.test_pattern_consistency(
            mock_recognizer, test_sample, n_runs=5
        )
        
        assert 'consistency_scores' in results
        assert 'average_consistency' in results
        assert 0 <= results['average_consistency'] <= 1
        assert 'confidence_stability' in results
    
    def test_temporal_stability(self, mock_recognizer, accuracy_tester):
        """Test temporal stability"""
        temporal_sequence = [np.random.randn(200, 10) for _ in range(10)]
        expected_patterns = [[
            Pattern("hook_t", "hook_pattern", np.random.rand(128), 0.8, {})
        ] for _ in range(10)]
        
        results = accuracy_tester.test_temporal_stability(
            mock_recognizer, temporal_sequence, expected_patterns
        )
        
        assert 'temporal_results' in results
        assert 'average_precision' in results
        assert 'average_recall' in results
        assert 'pattern_stability' in results
    
    def test_edge_cases(self, mock_recognizer, accuracy_tester):
        """Test edge case handling"""
        edge_cases = {
            'empty_input': np.array([]),
            'noisy_input': np.random.randn(100, 10) * 10,
            'very_long_input': np.random.randn(10000, 10)
        }
        
        results = accuracy_tester.test_edge_cases(mock_recognizer, edge_cases)
        
        assert 'edge_case_results' in results
        assert len(results['edge_case_results']) == len(edge_cases)
        assert 'successful_cases' in results
    
    def test_accuracy_report_generation(self, mock_recognizer, test_data, accuracy_tester):
        """Test accuracy report generation"""
        # Run various tests
        accuracy_tester.test_pattern_detection_accuracy(mock_recognizer, test_data)
        accuracy_tester.test_false_positive_rate(
            mock_recognizer, [np.random.randn(50, 10) for _ in range(10)]
        )
        
        # Generate report
        report = accuracy_tester.generate_accuracy_report()
        
        assert 'test_results' in report
        assert 'summary' in report
        assert 'recommendations' in report
        assert isinstance(report['recommendations'], list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])