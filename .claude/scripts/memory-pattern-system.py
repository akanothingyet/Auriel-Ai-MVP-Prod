#!/usr/bin/env python3
"""
Memory and Pattern Recognition System
Implements learning from agent activities and pattern identification
"""

import json
import re
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, Counter

logger = logging.getLogger(__name__)

class MemoryPatternSystem:
    """Advanced memory system with pattern recognition and learning"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.memory_path = self.base_path / ".claude" / "memory"
        
        # Pattern storage files
        self.frontend_patterns = self.memory_path / "learned-patterns" / "frontend-patterns.json"
        self.backend_patterns = self.memory_path / "learned-patterns" / "backend-patterns.json"
        self.debugging_patterns = self.memory_path / "learned-patterns" / "debugging-patterns.json"
        self.optimization_patterns = self.memory_path / "learned-patterns" / "optimization-patterns.json"
        
        # Memory storage
        self.knowledge_base = self.memory_path / "team-knowledge" / "accumulated-knowledge.json"
        
        # Ensure directories exist
        for pattern_file in [self.frontend_patterns, self.backend_patterns, 
                           self.debugging_patterns, self.optimization_patterns]:
            pattern_file.parent.mkdir(parents=True, exist_ok=True)
    
    def store_memory(self, key: str, value: Any, category: str, agent: str = None) -> None:
        """Store information in long-term memory with categorization"""
        try:
            memory_item = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "key": key,
                "value": value,
                "category": category,
                "agent": agent,
                "frequency": 1,
                "last_accessed": datetime.now(timezone.utc).isoformat(),
                "relevance_score": 1.0
            }
            
            # Determine storage location based on category
            storage_file = self._get_storage_file(category)
            
            # Load existing memories
            memories = self._load_memories(storage_file)
            
            # Check if memory already exists
            existing_key = None
            for mem_key, mem_data in memories.items():
                if mem_data.get("key") == key:
                    existing_key = mem_key
                    break
            
            if existing_key:
                # Update existing memory
                memories[existing_key]["frequency"] += 1
                memories[existing_key]["last_accessed"] = memory_item["last_accessed"]
                memories[existing_key]["value"] = value  # Update with latest value
                memories[existing_key]["relevance_score"] += 0.1  # Boost relevance
            else:
                # Add new memory
                memory_id = f"{category}_{int(datetime.now().timestamp())}"
                memories[memory_id] = memory_item
            
            # Save updated memories
            self._save_memories(storage_file, memories)
            logger.info(f"Memory stored: {key} in {category}")
            
        except Exception as e:
            logger.error(f"Error storing memory: {e}")
    
    def recall_memory(self, query: str, context: str = None, limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant memories based on query and context"""
        try:
            all_memories = []
            
            # Search across all pattern files
            for pattern_file in [self.frontend_patterns, self.backend_patterns, 
                               self.debugging_patterns, self.optimization_patterns]:
                if pattern_file.exists():
                    memories = self._load_memories(pattern_file)
                    all_memories.extend(memories.values())
            
            # Score memories based on relevance to query
            scored_memories = []
            for memory in all_memories:
                score = self._calculate_relevance_score(memory, query, context)
                if score > 0.3:  # Threshold for relevance
                    memory_copy = memory.copy()
                    memory_copy["query_relevance"] = score
                    scored_memories.append(memory_copy)
            
            # Sort by relevance and return top results
            scored_memories.sort(key=lambda x: x["query_relevance"], reverse=True)
            return scored_memories[:limit]
            
        except Exception as e:
            logger.error(f"Error recalling memory: {e}")
            return []
    
    def recognize_pattern(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify patterns in agent activities and events"""
        if not events:
            return {"patterns": [], "confidence": 0.0}
        
        try:
            patterns = {
                "sequential_patterns": self._identify_sequential_patterns(events),
                "frequency_patterns": self._identify_frequency_patterns(events),
                "error_patterns": self._identify_error_patterns(events),
                "performance_patterns": self._identify_performance_patterns(events),
                "collaboration_patterns": self._identify_collaboration_patterns(events)
            }
            
            # Calculate overall confidence
            pattern_confidences = []
            for pattern_type, pattern_data in patterns.items():
                if isinstance(pattern_data, dict) and "confidence" in pattern_data:
                    pattern_confidences.append(pattern_data["confidence"])
                elif isinstance(pattern_data, list):
                    pattern_confidences.extend([p.get("confidence", 0) for p in pattern_data])
            
            overall_confidence = sum(pattern_confidences) / len(pattern_confidences) if pattern_confidences else 0.0
            
            result = {
                "patterns": patterns,
                "confidence": overall_confidence,
                "analyzed_events": len(events),
                "analysis_timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Store high-confidence patterns
            if overall_confidence > 0.8:
                self._store_recognized_pattern(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error recognizing patterns: {e}")
            return {"patterns": [], "confidence": 0.0}
    
    def learn_from_outcome(self, task: Dict[str, Any], approach: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Learn from task outcomes and update knowledge base"""
        try:
            learning = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "task_type": self._classify_task(task),
                "approach": approach,
                "success": result.get("success", False),
                "metrics": result.get("metrics", {}),
                "lessons": self._extract_lessons(task, approach, result),
                "agent": result.get("agent"),
                "duration_minutes": result.get("duration_minutes")
            }
            
            # Store learning in knowledge base
            knowledge = self._load_knowledge_base()
            learning_id = f"learning_{int(datetime.now().timestamp())}"
            knowledge[learning_id] = learning
            
            # Update success rates for similar tasks
            self._update_success_rates(knowledge, learning)
            
            # Save updated knowledge
            self._save_knowledge_base(knowledge)
            
            logger.info(f"Learning recorded from {learning['task_type']} - Success: {learning['success']}")
            return learning
            
        except Exception as e:
            logger.error(f"Error learning from outcome: {e}")
            return {}
    
    def _get_storage_file(self, category: str) -> Path:
        """Determine appropriate storage file based on category"""
        category_mapping = {
            "frontend": self.frontend_patterns,
            "ui": self.frontend_patterns,
            "react": self.frontend_patterns,
            "backend": self.backend_patterns,
            "api": self.backend_patterns,
            "database": self.backend_patterns,
            "debug": self.debugging_patterns,
            "error": self.debugging_patterns,
            "fix": self.debugging_patterns,
            "performance": self.optimization_patterns,
            "optimization": self.optimization_patterns,
            "scaling": self.optimization_patterns
        }
        
        for key, file_path in category_mapping.items():
            if key in category.lower():
                return file_path
        
        # Default to frontend patterns
        return self.frontend_patterns
    
    def _load_memories(self, file_path: Path) -> Dict[str, Any]:
        """Load memories from file"""
        try:
            if file_path.exists():
                with open(file_path, 'r') as f:
                    return json.load(f)
            return {}
        except Exception:
            return {}
    
    def _save_memories(self, file_path: Path, memories: Dict[str, Any]) -> None:
        """Save memories to file"""
        try:
            with open(file_path, 'w') as f:
                json.dump(memories, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving memories to {file_path}: {e}")
    
    def _calculate_relevance_score(self, memory: Dict[str, Any], query: str, context: str = None) -> float:
        """Calculate relevance score for memory based on query"""
        score = 0.0
        
        # Text similarity in key and value
        memory_text = f"{memory.get('key', '')} {str(memory.get('value', ''))}"
        query_words = set(query.lower().split())
        memory_words = set(memory_text.lower().split())
        
        # Jaccard similarity
        intersection = len(query_words & memory_words)
        union = len(query_words | memory_words)
        if union > 0:
            score += (intersection / union) * 0.5
        
        # Boost score based on frequency and recency
        frequency_boost = min(memory.get("frequency", 1) / 10, 0.2)
        score += frequency_boost
        
        # Recency boost
        try:
            last_accessed = datetime.fromisoformat(memory.get("last_accessed", "").replace('Z', '+00:00'))
            days_since_access = (datetime.now(timezone.utc) - last_accessed).days
            recency_boost = max(0, 0.1 - (days_since_access * 0.01))
            score += recency_boost
        except:
            pass
        
        # Context matching
        if context and memory.get("category"):
            if context.lower() in memory["category"].lower():
                score += 0.2
        
        return min(score, 1.0)
    
    def _identify_sequential_patterns(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify sequential patterns in events"""
        patterns = []
        
        # Look for common sequences
        sequences = []
        for i in range(len(events) - 1):
            sequence = [events[i].get("type"), events[i + 1].get("type")]
            sequences.append(tuple(sequence))
        
        # Count sequence frequency
        sequence_counts = Counter(sequences)
        
        for sequence, count in sequence_counts.items():
            if count >= 2:  # Minimum frequency threshold
                patterns.append({
                    "type": "sequential",
                    "sequence": sequence,
                    "frequency": count,
                    "confidence": min(count / len(sequences), 1.0)
                })
        
        return patterns
    
    def _identify_frequency_patterns(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify frequency patterns in events"""
        event_types = [event.get("type") for event in events if event.get("type")]
        type_counts = Counter(event_types)
        
        most_common = type_counts.most_common(3)
        total_events = len(events)
        
        return {
            "type": "frequency",
            "most_common_events": [
                {
                    "event_type": event_type,
                    "count": count,
                    "percentage": (count / total_events) * 100
                }
                for event_type, count in most_common
            ],
            "confidence": 0.9 if most_common else 0.0
        }
    
    def _identify_error_patterns(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify error patterns in events"""
        error_events = [e for e in events if e.get("type") == "error" or "error" in str(e.get("details", "")).lower()]
        
        if not error_events:
            return []
        
        # Group errors by type or message similarity
        error_groups = defaultdict(list)
        for error in error_events:
            error_key = error.get("details", {}).get("error_type", "unknown")
            error_groups[error_key].append(error)
        
        patterns = []
        for error_type, group in error_groups.items():
            if len(group) >= 2:
                patterns.append({
                    "type": "error_pattern",
                    "error_type": error_type,
                    "frequency": len(group),
                    "confidence": min(len(group) / len(error_events), 1.0),
                    "time_distribution": self._analyze_time_distribution([e.get("timestamp") for e in group])
                })
        
        return patterns
    
    def _identify_performance_patterns(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify performance patterns in events"""
        performance_events = [e for e in events if "duration" in e or "performance" in str(e)]
        
        if not performance_events:
            return {"type": "performance", "confidence": 0.0}
        
        durations = []
        for event in performance_events:
            if "duration" in event:
                try:
                    durations.append(float(event["duration"]))
                except:
                    pass
        
        if durations:
            avg_duration = sum(durations) / len(durations)
            return {
                "type": "performance",
                "average_duration": avg_duration,
                "duration_trend": "improving" if len(durations) > 1 and durations[-1] < durations[0] else "stable",
                "confidence": 0.8
            }
        
        return {"type": "performance", "confidence": 0.0}
    
    def _identify_collaboration_patterns(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify collaboration patterns between agents"""
        handoff_events = [e for e in events if e.get("type") == "handoff" or "handoff" in str(e)]
        
        patterns = []
        if handoff_events:
            agent_pairs = []
            for event in handoff_events:
                details = event.get("details", {})
                from_agent = details.get("from_agent")
                to_agent = details.get("to_agent")
                if from_agent and to_agent:
                    agent_pairs.append((from_agent, to_agent))
            
            pair_counts = Counter(agent_pairs)
            for pair, count in pair_counts.items():
                if count >= 2:
                    patterns.append({
                        "type": "collaboration",
                        "agent_pair": pair,
                        "frequency": count,
                        "confidence": min(count / len(handoff_events), 1.0)
                    })
        
        return patterns
    
    def _analyze_time_distribution(self, timestamps: List[str]) -> Dict[str, Any]:
        """Analyze time distribution of events"""
        if not timestamps:
            return {}
        
        try:
            parsed_times = []
            for ts in timestamps:
                if ts:
                    parsed_times.append(datetime.fromisoformat(ts.replace('Z', '+00:00')))
            
            if len(parsed_times) < 2:
                return {"pattern": "insufficient_data"}
            
            # Calculate intervals
            intervals = []
            for i in range(1, len(parsed_times)):
                interval = (parsed_times[i] - parsed_times[i-1]).total_seconds()
                intervals.append(interval)
            
            avg_interval = sum(intervals) / len(intervals)
            
            return {
                "pattern": "periodic" if max(intervals) - min(intervals) < avg_interval * 0.5 else "irregular",
                "average_interval_seconds": avg_interval,
                "total_timespan_seconds": (parsed_times[-1] - parsed_times[0]).total_seconds()
            }
        except:
            return {"pattern": "analysis_failed"}
    
    def _classify_task(self, task: Dict[str, Any]) -> str:
        """Classify task type based on content"""
        task_text = f"{task.get('type', '')} {task.get('description', '')}"
        
        classifications = {
            "frontend": ["react", "ui", "component", "frontend", "styling"],
            "backend": ["api", "server", "database", "backend"],
            "ai_integration": ["ai", "ml", "model", "intelligence", "processing"],
            "infrastructure": ["docker", "deployment", "infrastructure", "devops"],
            "testing": ["test", "qa", "validation", "testing"],
            "debugging": ["debug", "fix", "error", "bug"]
        }
        
        for category, keywords in classifications.items():
            if any(keyword in task_text.lower() for keyword in keywords):
                return category
        
        return "general"
    
    def _extract_lessons(self, task: Dict[str, Any], approach: str, result: Dict[str, Any]) -> List[str]:
        """Extract lessons learned from task outcome"""
        lessons = []
        
        if result.get("success"):
            lessons.append(f"Successful approach: {approach}")
            if result.get("duration_minutes") and result["duration_minutes"] < 30:
                lessons.append("Completed efficiently within 30 minutes")
        else:
            lessons.append(f"Approach that failed: {approach}")
            if "error" in result:
                lessons.append(f"Error encountered: {result['error']}")
        
        # Add task-specific lessons
        task_type = self._classify_task(task)
        if task_type == "frontend" and result.get("success"):
            lessons.append("Frontend implementation successful with current stack")
        elif task_type == "ai_integration" and not result.get("success"):
            lessons.append("AI integration requires more careful resource management")
        
        return lessons
    
    def _load_knowledge_base(self) -> Dict[str, Any]:
        """Load knowledge base"""
        try:
            if self.knowledge_base.exists():
                with open(self.knowledge_base, 'r') as f:
                    return json.load(f)
            return {}
        except:
            return {}
    
    def _save_knowledge_base(self, knowledge: Dict[str, Any]) -> None:
        """Save knowledge base"""
        try:
            self.knowledge_base.parent.mkdir(parents=True, exist_ok=True)
            with open(self.knowledge_base, 'w') as f:
                json.dump(knowledge, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving knowledge base: {e}")
    
    def _update_success_rates(self, knowledge: Dict[str, Any], new_learning: Dict[str, Any]) -> None:
        """Update success rates for similar tasks"""
        task_type = new_learning["task_type"]
        success = new_learning["success"]
        
        # Find similar tasks
        similar_tasks = [l for l in knowledge.values() 
                        if isinstance(l, dict) and l.get("task_type") == task_type]
        
        if similar_tasks:
            total_attempts = len(similar_tasks) + 1  # Including current
            successful_attempts = sum(1 for t in similar_tasks if t.get("success")) + (1 if success else 0)
            success_rate = successful_attempts / total_attempts
            
            # Store aggregated metrics
            metrics_key = f"success_rates_{task_type}"
            knowledge[metrics_key] = {
                "task_type": task_type,
                "success_rate": success_rate,
                "total_attempts": total_attempts,
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
    
    def _store_recognized_pattern(self, pattern_result: Dict[str, Any]) -> None:
        """Store high-confidence recognized patterns"""
        try:
            pattern_id = f"pattern_{int(datetime.now().timestamp())}"
            
            # Determine storage file based on pattern content
            pattern_file = self.optimization_patterns  # Default
            
            # Load existing patterns
            patterns = self._load_memories(pattern_file)
            patterns[pattern_id] = pattern_result
            
            # Save updated patterns
            self._save_memories(pattern_file, patterns)
            
            logger.info(f"High-confidence pattern stored: {pattern_id}")
            
        except Exception as e:
            logger.error(f"Error storing recognized pattern: {e}")

def main():
    """Test the memory pattern system"""
    memory_system = MemoryPatternSystem()
    
    # Test memory storage
    memory_system.store_memory(
        "react_component_pattern",
        "Use functional components with hooks for state management",
        "frontend",
        "frontend-specialist"
    )
    
    # Test memory recall
    memories = memory_system.recall_memory("react component", "frontend")
    print(f"Recalled memories: {len(memories)}")
    
    # Test pattern recognition
    test_events = [
        {"type": "task_start", "timestamp": datetime.now().isoformat(), "agent": "frontend-specialist"},
        {"type": "handoff", "timestamp": datetime.now().isoformat(), "details": {"from_agent": "frontend-specialist", "to_agent": "backend-specialist"}},
        {"type": "task_complete", "timestamp": datetime.now().isoformat(), "agent": "backend-specialist"}
    ]
    
    patterns = memory_system.recognize_pattern(test_events)
    print(f"Pattern recognition confidence: {patterns['confidence']:.2%}")
    
    return memory_system

if __name__ == "__main__":
    memory_system = main()