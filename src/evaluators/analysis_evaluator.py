"""Analysis evaluator for testing data analysis and reasoning capabilities."""

import re
from typing import Tuple, Optional, List
from ..problem_loader import Problem


class AnalysisEvaluator:
    """Evaluates analysis problems (data analysis, reasoning, etc.)."""

    def __init__(self):
        """Initialize analysis evaluator."""
        pass

    def get_system_prompt(self) -> str:
        """Get the system prompt for analysis problems.
        
        Returns:
            System prompt string
        """
        return """You are a helpful assistant skilled in data analysis, logical reasoning, and problem-solving.

Provide clear, accurate answers with your reasoning. Be concise but thorough."""

    def evaluate(self, problem: Problem, response: str) -> Tuple[bool, Optional[str], float, None]:
        """Evaluate an analysis response.
        
        Args:
            problem: Problem object
            response: Model's response
            
        Returns:
            Tuple of (passed, error_message, score, test_case_details)
            - passed: True if answer contains expected patterns
            - error_message: Error description if any
            - score: 1.0 if correct, 0.0 if not
            - test_case_details: None (analysis doesn't have test cases)
        """
        # Parse expected answers/patterns from solution
        expected_patterns = self._parse_expected_patterns(problem.solution or "")
        
        if not expected_patterns:
            return False, "No expected patterns found in solution", 0.0, None
        
        # Check if response contains expected patterns
        response_lower = response.lower()
        matches = []
        
        for pattern in expected_patterns:
            if self._matches_pattern(response_lower, pattern):
                matches.append(pattern)
        
        # Require at least one match
        if matches:
            return True, None, 1.0, None
        else:
            return False, f"Expected to find one of: {expected_patterns}", 0.0, None

    def _parse_expected_patterns(self, solution: str) -> List[str]:
        """Parse expected patterns from solution text.
        
        Args:
            solution: Solution text
            
        Returns:
            List of expected patterns/keywords
        """
        patterns = []
        
        for line in solution.split('\n'):
            line = line.strip()
            
            # Match list items
            if line.startswith('- '):
                patterns.append(line[2:].strip().lower())
            elif re.match(r'^\d+\.\s+', line):
                patterns.append(re.sub(r'^\d+\.\s+', '', line).strip().lower())
        
        # If no list found, use whole solution
        if not patterns and solution.strip():
            patterns.append(solution.strip().lower())
        
        return patterns

    def _matches_pattern(self, response: str, pattern: str) -> bool:
        """Check if response matches a pattern.
        
        Args:
            response: Model's response (lowercase)
            pattern: Expected pattern (lowercase)
            
        Returns:
            True if matches
        """
        # Direct substring match
        if pattern in response:
            return True
        
        # Check for word boundaries
        pattern_words = set(pattern.split())
        response_words = set(response.split())
        
        # Check if all pattern words are in response
        if pattern_words.issubset(response_words):
            return True
        
        # Try fuzzy matching - at least 70% of words match
        matching_words = pattern_words.intersection(response_words)
        if len(matching_words) >= len(pattern_words) * 0.7:
            return True
        
        return False

