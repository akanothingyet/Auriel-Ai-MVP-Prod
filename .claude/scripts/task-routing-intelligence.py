#!/usr/bin/env python3
"""
Intelligent Task Routing System
Automatically routes tasks to optimal terminals and agents based on specialization and load
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

logger = logging.getLogger(__name__)

class TaskRoutingIntelligence:
    """Intelligent task routing with load balancing and specialization matching"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.memory_path = self.base_path / ".claude" / "memory"
        self.coordination_file = self.memory_path / "terminal-coordination" / "coordination-state.json"
        self.agent_efficiency_file = self.memory_path / "workflow-metrics" / "agent-efficiency.json"
        self.routing_patterns_file = self.memory_path / "learned-patterns" / "routing-patterns.json"
        
        # Agent specialization matrix
        self.agent_specializations = {
            "devops-engineer": {
                "keywords": ["docker", "infrastructure", "deployment", "monitoring", "devops"],
                "complexity_preference": "medium",
                "terminal": "terminal_1"
            },
            "database-architect": {
                "keywords": ["database", "schema", "postgresql", "migration", "sql"],
                "complexity_preference": "high",
                "terminal": "terminal_1"
            },
            "ai-ml-engineer": {
                "keywords": ["ai", "ml", "model", "intelligence", "processing", "machine_learning"],
                "complexity_preference": "high",
                "terminal": "terminal_2"
            },
            "video-processor": {
                "keywords": ["video", "ffmpeg", "encoding", "clips", "processing"],
                "complexity_preference": "medium",
                "terminal": "terminal_2"
            },
            "test-qa-specialist": {
                "keywords": ["test", "testing", "qa", "validation", "quality"],
                "complexity_preference": "medium",
                "terminal": "terminal_3"
            },
            "security-officer": {
                "keywords": ["security", "audit", "vulnerability", "compliance", "auth"],
                "complexity_preference": "high",
                "terminal": "terminal_3"
            },
            "frontend-specialist": {
                "keywords": ["react", "frontend", "ui", "component", "nextjs"],
                "complexity_preference": "medium",
                "terminal": "terminal_4"
            },
            "ui-ux-design-expert": {
                "keywords": ["design", "ux", "ui", "user", "interface", "styling"],
                "complexity_preference": "low",
                "terminal": "terminal_4"
            },
            "directus-specialist": {
                "keywords": ["directus", "cms", "collections", "admin"],
                "complexity_preference": "medium",
                "terminal": "terminal_5"
            },
            "supabase-specialist": {
                "keywords": ["supabase", "realtime", "edge", "functions"],
                "complexity_preference": "medium",
                "terminal": "terminal_5"
            }
        }
    
    def analyze_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze task to determine optimal routing"""
        task_text = f"{task.get('type', '')} {task.get('description', '')} {task.get('requirements', '')}"
        
        # Determine task complexity
        complexity = self._assess_task_complexity(task)
        
        # Calculate agent match scores
        agent_scores = {}
        for agent, spec in self.agent_specializations.items():
            score = self._calculate_agent_match_score(task_text, spec, complexity)
            agent_scores[agent] = score
        
        # Get top 3 candidates
        top_agents = sorted(agent_scores.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Consider current load and availability
        load_adjusted_agents = self._adjust_for_load(top_agents)
        
        return {
            "task_analysis": {
                "complexity": complexity,
                "primary_keywords": self._extract_keywords(task_text),
                "estimated_duration_minutes": self._estimate_duration(task, complexity)
            },
            "routing_recommendations": load_adjusted_agents,
            "terminal_distribution": self._get_terminal_distribution(load_adjusted_agents),
            "routing_confidence": max([score for _, score in top_agents]) if top_agents else 0.0
        }
    
    def route_task(self, task: Dict[str, Any], prefer_agent: str = None) -> Dict[str, Any]:
        """Route task to optimal agent and terminal"""
        analysis = self.analyze_task(task)
        
        # Use preferred agent if specified and suitable
        if prefer_agent and prefer_agent in self.agent_specializations:
            agent_score = self._calculate_agent_match_score(
                f"{task.get('type', '')} {task.get('description', '')}",
                self.agent_specializations[prefer_agent],
                analysis["task_analysis"]["complexity"]
            )
            
            if agent_score > 0.6:  # Minimum suitability threshold
                selected_agent = prefer_agent
                confidence = agent_score
            else:
                selected_agent = analysis["routing_recommendations"][0]["agent"]
                confidence = analysis["routing_recommendations"][0]["adjusted_score"]
        else:
            selected_agent = analysis["routing_recommendations"][0]["agent"]
            confidence = analysis["routing_recommendations"][0]["adjusted_score"]
        
        terminal = self.agent_specializations[selected_agent]["terminal"]
        
        routing_decision = {
            "task_id": task.get("id", f"task_{int(datetime.now().timestamp())}"),
            "selected_agent": selected_agent,
            "terminal": terminal,
            "confidence": confidence,
            "routing_timestamp": datetime.now(timezone.utc).isoformat(),
            "alternative_agents": [
                r["agent"] for r in analysis["routing_recommendations"][1:3]
            ],
            "estimated_duration": analysis["task_analysis"]["estimated_duration_minutes"],
            "task_complexity": analysis["task_analysis"]["complexity"]
        }
        
        # Log routing decision
        self._log_routing_decision(routing_decision, task)
        
        return routing_decision
    
    def _assess_task_complexity(self, task: Dict[str, Any]) -> str:
        """Assess task complexity based on various factors"""
        complexity_score = 0
        
        # Keywords that indicate complexity
        high_complexity_keywords = [
            "architecture", "design", "integration", "migration", "optimization",
            "security", "performance", "scalability", "ai", "ml", "complex"
        ]
        
        medium_complexity_keywords = [
            "implement", "develop", "create", "build", "configure", "setup"
        ]
        
        task_text = f"{task.get('type', '')} {task.get('description', '')}".lower()
        
        # Check for complexity indicators
        for keyword in high_complexity_keywords:
            if keyword in task_text:
                complexity_score += 2
        
        for keyword in medium_complexity_keywords:
            if keyword in task_text:
                complexity_score += 1
        
        # Consider estimated hours
        estimated_hours = task.get("estimated_hours", 0)
        if estimated_hours > 8:
            complexity_score += 3
        elif estimated_hours > 4:
            complexity_score += 2
        elif estimated_hours > 2:
            complexity_score += 1
        
        # Consider dependencies
        dependencies = task.get("dependencies", [])
        if len(dependencies) > 3:
            complexity_score += 2
        elif len(dependencies) > 1:
            complexity_score += 1
        
        # Determine complexity level
        if complexity_score >= 6:
            return "high"
        elif complexity_score >= 3:
            return "medium"
        else:
            return "low"
    
    def _calculate_agent_match_score(self, task_text: str, agent_spec: Dict[str, Any], complexity: str) -> float:
        """Calculate how well an agent matches a task"""
        score = 0.0
        task_lower = task_text.lower()
        
        # Keyword matching
        keyword_matches = 0
        for keyword in agent_spec["keywords"]:
            if keyword in task_lower:
                keyword_matches += 1
        
        # Keyword score (0-0.6)
        if agent_spec["keywords"]:
            keyword_score = min(keyword_matches / len(agent_spec["keywords"]), 0.6)
            score += keyword_score
        
        # Complexity preference matching (0-0.3)
        complexity_preference = agent_spec.get("complexity_preference", "medium")
        if complexity_preference == complexity:
            score += 0.3
        elif (complexity_preference == "medium" and complexity in ["low", "high"]) or \
             (complexity_preference in ["low", "high"] and complexity == "medium"):
            score += 0.15
        
        # Agent efficiency boost (0-0.1)
        agent_efficiency = self._get_agent_efficiency(agent_spec.get("terminal", ""))
        score += agent_efficiency * 0.1
        
        return min(score, 1.0)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract relevant keywords from task text"""
        words = text.lower().split()
        
        # Common technical keywords
        technical_keywords = [
            "react", "nextjs", "database", "postgresql", "docker", "ai", "ml",
            "video", "frontend", "backend", "api", "security", "test", "ui"
        ]
        
        found_keywords = [word for word in words if word in technical_keywords]
        return list(set(found_keywords))
    
    def _estimate_duration(self, task: Dict[str, Any], complexity: str) -> int:
        """Estimate task duration in minutes"""
        # Base estimates by complexity
        base_duration = {
            "low": 30,
            "medium": 90,
            "high": 180
        }
        
        duration = base_duration.get(complexity, 90)
        
        # Adjust based on explicit estimates
        if "estimated_hours" in task:
            duration = task["estimated_hours"] * 60
        elif "estimated_minutes" in task:
            duration = task["estimated_minutes"]
        
        return duration
    
    def _adjust_for_load(self, top_agents: List[Tuple[str, float]]) -> List[Dict[str, Any]]:
        """Adjust agent scores based on current load"""
        adjusted_agents = []
        
        # Load current agent efficiency data
        agent_loads = self._get_current_agent_loads()
        
        for agent, score in top_agents:
            # Get current load factor (0.0 = no load, 1.0 = high load)
            load_factor = agent_loads.get(agent, 0.5)
            
            # Reduce score based on load
            load_penalty = load_factor * 0.3
            adjusted_score = max(score - load_penalty, 0.0)
            
            adjusted_agents.append({
                "agent": agent,
                "base_score": score,
                "load_factor": load_factor,
                "adjusted_score": adjusted_score,
                "terminal": self.agent_specializations[agent]["terminal"]
            })
        
        # Resort by adjusted score
        adjusted_agents.sort(key=lambda x: x["adjusted_score"], reverse=True)
        return adjusted_agents
    
    def _get_terminal_distribution(self, agents: List[Dict[str, Any]]) -> Dict[str, int]:
        """Get distribution of recommendations across terminals"""
        distribution = {}
        for agent_info in agents:
            terminal = agent_info["terminal"]
            distribution[terminal] = distribution.get(terminal, 0) + 1
        return distribution
    
    def _get_agent_efficiency(self, terminal: str) -> float:
        """Get agent efficiency score for terminal"""
        try:
            if self.agent_efficiency_file.exists():
                with open(self.agent_efficiency_file, 'r') as f:
                    efficiency_data = json.load(f)
                
                # Calculate average efficiency for terminal
                terminal_agents = [
                    agent for agent, data in efficiency_data.get("agents", {}).items()
                    if data.get("terminal") == terminal
                ]
                
                if terminal_agents:
                    success_rates = []
                    for agent in terminal_agents:
                        success_rate = efficiency_data["agents"][agent].get("success_rate")
                        if success_rate is not None:
                            success_rates.append(success_rate)
                    
                    if success_rates:
                        return sum(success_rates) / len(success_rates)
            
            return 0.7  # Default efficiency
            
        except Exception:
            return 0.7
    
    def _get_current_agent_loads(self) -> Dict[str, float]:
        """Get current load factors for all agents"""
        try:
            if self.coordination_file.exists():
                with open(self.coordination_file, 'r') as f:
                    coordination_data = json.load(f)
                
                # Calculate load based on pending handoffs and terminal activity
                pending_handoffs = coordination_data.get("handoff_queue", [])
                active_terminals = coordination_data.get("active_terminals", {})
                
                loads = {}
                
                # Base load from active terminals
                for terminal_id, terminal_info in active_terminals.items():
                    terminal_agents = [
                        agent for agent, spec in self.agent_specializations.items()
                        if spec["terminal"] == terminal_id
                    ]
                    
                    # Higher load if terminal hasn't had recent heartbeat
                    last_heartbeat = terminal_info.get("last_heartbeat", "")
                    if last_heartbeat:
                        # This would normally calculate time since last heartbeat
                        base_load = 0.3
                    else:
                        base_load = 0.8  # Higher load for inactive terminals
                    
                    for agent in terminal_agents:
                        loads[agent] = base_load
                
                # Additional load from pending handoffs
                for handoff in pending_handoffs:
                    if handoff.get("status") == "pending":
                        to_agent = handoff.get("to_agent")
                        if to_agent:
                            loads[to_agent] = loads.get(to_agent, 0.3) + 0.2
                
                return loads
            
        except Exception as e:
            logger.error(f"Error getting agent loads: {e}")
        
        # Default loads
        return {agent: 0.5 for agent in self.agent_specializations.keys()}
    
    def _log_routing_decision(self, decision: Dict[str, Any], task: Dict[str, Any]) -> None:
        """Log routing decision for pattern learning"""
        try:
            # Load or create routing patterns
            patterns = {}
            if self.routing_patterns_file.exists():
                with open(self.routing_patterns_file, 'r') as f:
                    patterns = json.load(f)
            
            # Initialize structure
            if "routing_history" not in patterns:
                patterns["routing_history"] = []
            
            # Add routing decision
            routing_record = {
                "timestamp": decision["routing_timestamp"],
                "task_type": task.get("type", "unknown"),
                "selected_agent": decision["selected_agent"],
                "terminal": decision["terminal"],
                "confidence": decision["confidence"],
                "complexity": decision["task_complexity"],
                "alternatives": decision["alternative_agents"]
            }
            
            patterns["routing_history"].append(routing_record)
            
            # Keep only last 100 routing decisions
            if len(patterns["routing_history"]) > 100:
                patterns["routing_history"] = patterns["routing_history"][-100:]
            
            # Update patterns
            patterns["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            # Save patterns
            self.routing_patterns_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.routing_patterns_file, 'w') as f:
                json.dump(patterns, f, indent=2)
            
        except Exception as e:
            logger.error(f"Error logging routing decision: {e}")
    
    def get_routing_analytics(self) -> Dict[str, Any]:
        """Get routing analytics and patterns"""
        try:
            if not self.routing_patterns_file.exists():
                return {"status": "no_data"}
            
            with open(self.routing_patterns_file, 'r') as f:
                patterns = json.load(f)
            
            routing_history = patterns.get("routing_history", [])
            
            if not routing_history:
                return {"status": "no_routing_data"}
            
            # Analyze routing patterns
            agent_usage = {}
            terminal_usage = {}
            complexity_distribution = {}
            
            for record in routing_history:
                # Agent usage
                agent = record.get("selected_agent", "unknown")
                agent_usage[agent] = agent_usage.get(agent, 0) + 1
                
                # Terminal usage
                terminal = record.get("terminal", "unknown")
                terminal_usage[terminal] = terminal_usage.get(terminal, 0) + 1
                
                # Complexity distribution
                complexity = record.get("complexity", "unknown")
                complexity_distribution[complexity] = complexity_distribution.get(complexity, 0) + 1
            
            return {
                "total_routed_tasks": len(routing_history),
                "agent_usage": agent_usage,
                "terminal_usage": terminal_usage,
                "complexity_distribution": complexity_distribution,
                "average_confidence": sum(r.get("confidence", 0) for r in routing_history) / len(routing_history),
                "last_updated": patterns.get("last_updated")
            }
            
        except Exception as e:
            logger.error(f"Error getting routing analytics: {e}")
            return {"status": "error", "error": str(e)}

def main():
    """Test the task routing intelligence"""
    router = TaskRoutingIntelligence()
    
    # Test task analysis
    test_task = {
        "id": "test_task_1",
        "type": "frontend_development",
        "description": "Create React component for video upload with drag-and-drop functionality",
        "estimated_hours": 3,
        "requirements": "React, TypeScript, file upload, UI components"
    }
    
    print("🧠 Analyzing test task...")
    analysis = router.analyze_task(test_task)
    print(f"   Task Complexity: {analysis['task_analysis']['complexity']}")
    print(f"   Routing Confidence: {analysis['routing_confidence']:.2%}")
    
    print("\n🎯 Routing task...")
    routing = router.route_task(test_task)
    print(f"   Selected Agent: {routing['selected_agent']}")
    print(f"   Terminal: {routing['terminal']}")
    print(f"   Confidence: {routing['confidence']:.2%}")
    print(f"   Estimated Duration: {routing['estimated_duration']} minutes")
    
    print("\n📊 Routing Analytics:")
    analytics = router.get_routing_analytics()
    if analytics.get("status") != "no_data":
        print(f"   Total Routed Tasks: {analytics.get('total_routed_tasks', 0)}")
        print(f"   Average Confidence: {analytics.get('average_confidence', 0):.2%}")
    
    return router

if __name__ == "__main__":
    router = main()