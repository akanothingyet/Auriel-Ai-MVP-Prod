"""
Question Identifier

Identifies and analyzes questions in transcripts for engagement optimization.
"""

from typing import List, Dict, Any
import re
import logging

from ..core.base_model import BaseModel

logger = logging.getLogger(__name__)


class QuestionIdentifier(BaseModel):
    """Identifies engaging questions in transcripts"""
    
    def identify_questions(self, transcript: str) -> Dict[str, Any]:
        """Identify questions in transcript"""
        # Basic implementation - would be expanded with ML
        questions = []
        sentences = re.split(r'[.!?]+', transcript)
        
        for i, sentence in enumerate(sentences):
            if '?' in sentence or any(q in sentence.lower() for q in 
                                    ['what', 'why', 'how', 'when', 'where', 'who']):
                questions.append({
                    'text': sentence.strip(),
                    'position': i,
                    'type': self._classify_question(sentence)
                })
                
        return {
            'questions_found': questions,
            'question_count': len(questions),
            'question_density': len(questions) / max(len(sentences), 1)
        }
        
    def _classify_question(self, question: str) -> str:
        """Classify question type"""
        q_lower = question.lower()
        
        if 'what do you think' in q_lower or 'your opinion' in q_lower:
            return 'engagement'
        elif 'how to' in q_lower or 'how do' in q_lower:
            return 'instructional'
        elif 'why' in q_lower:
            return 'explanatory'
        elif 'what if' in q_lower:
            return 'hypothetical'
        else:
            return 'general'