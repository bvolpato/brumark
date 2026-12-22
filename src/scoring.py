"""Scoring utilities for benchmark results."""

from typing import Dict, List, Any


class BenchmarkScorer:
    """Calculates scores and rankings for benchmark results."""

    def __init__(self):
        """Initialize scorer."""
        pass

    def calculate_score(self, results: List[Dict[str, Any]]) -> float:
        """Calculate overall score from results.
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Score as percentage (0-100)
        """
        if not results:
            return 0.0
        
        passed = sum(1 for r in results if r.get('passed', False))
        total = len(results)
        
        return (passed / total) * 100

    def calculate_weighted_score(
        self,
        results: List[Dict[str, Any]],
        weights: Dict[str, float] = None
    ) -> float:
        """Calculate weighted score based on problem types.
        
        Args:
            results: List of result dictionaries
            weights: Dictionary of weights per problem type (default: equal weights)
            
        Returns:
            Weighted score as percentage (0-100)
        """
        if not results:
            return 0.0
        
        # Default weights (equal)
        if weights is None:
            weights = {
                'qa': 1.0,
                'coding': 1.0,
                'analysis': 1.0
            }
        
        # Group by type
        by_type = {}
        for result in results:
            ptype = result.get('problem_type', 'unknown')
            if ptype not in by_type:
                by_type[ptype] = []
            by_type[ptype].append(result)
        
        # Calculate weighted score
        total_weight = 0.0
        weighted_sum = 0.0
        
        for ptype, type_results in by_type.items():
            weight = weights.get(ptype, 1.0)
            type_passed = sum(1 for r in type_results if r.get('passed', False))
            type_total = len(type_results)
            type_score = (type_passed / type_total) if type_total > 0 else 0.0
            
            weighted_sum += type_score * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return (weighted_sum / total_weight) * 100

    def get_category_scores(self, results: List[Dict[str, Any]]) -> Dict[str, float]:
        """Get scores broken down by category.
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Dictionary mapping category to score percentage
        """
        by_category = {}
        
        for result in results:
            category = result.get('category', 'unknown')
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(result)
        
        scores = {}
        for category, cat_results in by_category.items():
            passed = sum(1 for r in cat_results if r.get('passed', False))
            total = len(cat_results)
            scores[category] = (passed / total) * 100 if total > 0 else 0.0
        
        return scores

    def get_type_scores(self, results: List[Dict[str, Any]]) -> Dict[str, float]:
        """Get scores broken down by problem type.
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Dictionary mapping problem type to score percentage
        """
        by_type = {}
        
        for result in results:
            ptype = result.get('problem_type', 'unknown')
            if ptype not in by_type:
                by_type[ptype] = []
            by_type[ptype].append(result)
        
        scores = {}
        for ptype, type_results in by_type.items():
            passed = sum(1 for r in type_results if r.get('passed', False))
            total = len(type_results)
            scores[ptype] = (passed / total) * 100 if total > 0 else 0.0
        
        return scores

    def rank_models(self, model_results: Dict[str, List[Dict[str, Any]]]) -> List[tuple]:
        """Rank models by their scores.
        
        Args:
            model_results: Dictionary mapping model name to list of results
            
        Returns:
            List of (model_name, score) tuples, sorted by score descending
        """
        rankings = []
        
        for model, results in model_results.items():
            score = self.calculate_score(results)
            rankings.append((model, score))
        
        # Sort by score descending
        rankings.sort(key=lambda x: x[1], reverse=True)
        
        return rankings

    def get_difficulty_analysis(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze problem difficulty based on pass rates.
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Dictionary with difficulty analysis
        """
        by_problem = {}
        
        for result in results:
            problem = result.get('problem_name', 'unknown')
            if problem not in by_problem:
                by_problem[problem] = []
            by_problem[problem].append(result)
        
        # Calculate pass rate per problem
        problem_stats = []
        for problem, prob_results in by_problem.items():
            passed = sum(1 for r in prob_results if r.get('passed', False))
            total = len(prob_results)
            pass_rate = (passed / total) * 100 if total > 0 else 0.0
            
            problem_stats.append({
                'problem': problem,
                'pass_rate': pass_rate,
                'attempts': total
            })
        
        # Sort by pass rate
        problem_stats.sort(key=lambda x: x['pass_rate'])
        
        # Categorize difficulty
        easiest = [p for p in problem_stats if p['pass_rate'] >= 80]
        medium = [p for p in problem_stats if 40 <= p['pass_rate'] < 80]
        hardest = [p for p in problem_stats if p['pass_rate'] < 40]
        
        return {
            'easiest': easiest[-5:] if len(easiest) > 5 else easiest,  # Top 5
            'medium': medium[:5] if len(medium) > 5 else medium,  # Sample 5
            'hardest': hardest[:5] if len(hardest) > 5 else hardest,  # Bottom 5
            'all_problems': problem_stats
        }

