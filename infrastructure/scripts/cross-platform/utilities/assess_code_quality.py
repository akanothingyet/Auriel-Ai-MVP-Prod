#!/usr/bin/env python3
"""
Terminal 6 Code Quality Assessment
Automated code quality analysis for Auriel AI system
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Tuple
from datetime import datetime
import ast
import re

class CodeQualityAssessor:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'project_root': str(project_root),
            'summary': {},
            'detailed_analysis': {},
            'recommendations': []
        }
    
    def count_lines_of_code(self, file_path: Path) -> Dict[str, int]:
        """Count lines of code, comments, and blanks"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            total = len(lines)
            blank = sum(1 for line in lines if not line.strip())
            comments = sum(1 for line in lines if line.strip().startswith('#'))
            code = total - blank - comments
            
            return {
                'total': total,
                'code': code,
                'comments': comments,
                'blank': blank
            }
        except Exception:
            return {'total': 0, 'code': 0, 'comments': 0, 'blank': 0}
    
    def analyze_python_complexity(self, file_path: Path) -> Dict[str, Any]:
        """Analyze Python file complexity using AST"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            # Count different node types
            functions = sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))
            classes = sum(1 for node in ast.walk(tree) if isinstance(node, ast.ClassDef))
            imports = sum(1 for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom)))
            
            # Estimate cyclomatic complexity (simplified)
            complexity_nodes = [
                ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler,
                ast.With, ast.BoolOp, ast.Compare
            ]
            complexity = sum(
                1 for node in ast.walk(tree) 
                if any(isinstance(node, t) for t in complexity_nodes)
            )
            
            return {
                'functions': functions,
                'classes': classes,
                'imports': imports,
                'estimated_complexity': complexity
            }
        except Exception as e:
            return {
                'functions': 0,
                'classes': 0,
                'imports': 0,
                'estimated_complexity': 0,
                'error': str(e)
            }
    
    def check_code_patterns(self, file_path: Path) -> Dict[str, int]:
        """Check for common code patterns and issues"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            patterns = {
                'todo_comments': len(re.findall(r'#\s*TODO', content, re.IGNORECASE)),
                'fixme_comments': len(re.findall(r'#\s*FIXME', content, re.IGNORECASE)),
                'print_statements': len(re.findall(r'\bprint\s*\(', content)),
                'long_lines': len([line for line in content.split('\n') if len(line) > 120]),
                'docstrings': len(re.findall(r'""".*?"""', content, re.DOTALL)),
                'type_hints': len(re.findall(r':\s*\w+', content)),
                'except_bare': len(re.findall(r'except\s*:', content)),
                'magic_numbers': len(re.findall(r'\b\d{2,}\b', content))
            }
            
            return patterns
        except Exception:
            return {k: 0 for k in [
                'todo_comments', 'fixme_comments', 'print_statements', 
                'long_lines', 'docstrings', 'type_hints', 'except_bare', 'magic_numbers'
            ]}
    
    def analyze_file_structure(self) -> Dict[str, Any]:
        """Analyze overall project file structure"""
        python_files = list(self.project_root.rglob('*.py'))
        js_files = list(self.project_root.rglob('*.js')) + list(self.project_root.rglob('*.ts'))
        test_files = [f for f in python_files if 'test' in f.name.lower()]
        
        # Exclude common non-source directories
        exclude_patterns = {'__pycache__', '.git', 'node_modules', '.env', 'venv', 'env'}
        python_files = [f for f in python_files if not any(part in exclude_patterns for part in f.parts)]
        
        structure = {
            'total_python_files': len(python_files),
            'total_js_ts_files': len(js_files),
            'test_files': len(test_files),
            'test_coverage_ratio': len(test_files) / len(python_files) if python_files else 0,
            'directories': len(set(f.parent for f in python_files)),
            'avg_files_per_dir': len(python_files) / len(set(f.parent for f in python_files)) if python_files else 0
        }
        
        return structure
    
    def analyze_python_files(self) -> Dict[str, Any]:
        """Comprehensive analysis of Python files"""
        python_files = list(self.project_root.rglob('*.py'))
        exclude_patterns = {'__pycache__', '.git', 'node_modules', '.env', 'venv', 'env'}
        python_files = [f for f in python_files if not any(part in exclude_patterns for part in f.parts)]
        
        total_stats = {
            'total_lines': 0,
            'total_code': 0,
            'total_comments': 0,
            'total_blank': 0,
            'total_functions': 0,
            'total_classes': 0,
            'total_imports': 0,
            'total_complexity': 0,
            'files_analyzed': 0,
            'issues': {}
        }
        
        issue_counts = {
            'todo_comments': 0,
            'fixme_comments': 0,
            'print_statements': 0,
            'long_lines': 0,
            'docstrings': 0,
            'type_hints': 0,
            'except_bare': 0,
            'magic_numbers': 0
        }
        
        detailed_files = {}
        
        for file_path in python_files:
            try:
                # Line analysis
                line_stats = self.count_lines_of_code(file_path)
                
                # Complexity analysis
                complexity_stats = self.analyze_python_complexity(file_path)
                
                # Pattern analysis
                pattern_stats = self.check_code_patterns(file_path)
                
                # Aggregate totals
                total_stats['total_lines'] += line_stats['total']
                total_stats['total_code'] += line_stats['code']
                total_stats['total_comments'] += line_stats['comments']
                total_stats['total_blank'] += line_stats['blank']
                total_stats['total_functions'] += complexity_stats['functions']
                total_stats['total_classes'] += complexity_stats['classes']
                total_stats['total_imports'] += complexity_stats['imports']
                total_stats['total_complexity'] += complexity_stats['estimated_complexity']
                total_stats['files_analyzed'] += 1
                
                for key in issue_counts:
                    issue_counts[key] += pattern_stats.get(key, 0)
                
                # Store detailed file analysis
                relative_path = str(file_path.relative_to(self.project_root))
                detailed_files[relative_path] = {
                    'lines': line_stats,
                    'complexity': complexity_stats,
                    'patterns': pattern_stats
                }
                
            except Exception as e:
                print(f"Error analyzing {file_path}: {e}")
        
        total_stats['issues'] = issue_counts
        
        return {
            'summary': total_stats,
            'detailed_files': detailed_files
        }
    
    def calculate_quality_score(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall quality score"""
        summary = analysis['summary']
        
        if summary['files_analyzed'] == 0:
            return {'score': 0, 'grade': 'F', 'factors': {}}
        
        # Quality factors (0-100 each)
        factors = {}
        
        # Documentation factor (comments + docstrings)
        comment_ratio = summary['total_comments'] / summary['total_lines'] if summary['total_lines'] > 0 else 0
        docstring_ratio = summary['issues']['docstrings'] / summary['files_analyzed']
        factors['documentation'] = min(100, (comment_ratio * 50 + docstring_ratio * 10) * 100)
        
        # Code quality factor (low issues = high score)
        issue_penalty = (
            summary['issues']['todo_comments'] * 2 +
            summary['issues']['fixme_comments'] * 3 +
            summary['issues']['print_statements'] * 1 +
            summary['issues']['long_lines'] * 0.5 +
            summary['issues']['except_bare'] * 5 +
            summary['issues']['magic_numbers'] * 0.5
        )
        factors['code_quality'] = max(0, 100 - (issue_penalty / summary['files_analyzed']))
        
        # Complexity factor (moderate complexity is good)
        avg_complexity = summary['total_complexity'] / summary['files_analyzed']
        if avg_complexity < 5:
            factors['complexity'] = 100
        elif avg_complexity < 10:
            factors['complexity'] = 90
        elif avg_complexity < 20:
            factors['complexity'] = 70
        else:
            factors['complexity'] = max(0, 100 - (avg_complexity - 20) * 2)
        
        # Structure factor
        avg_functions_per_file = summary['total_functions'] / summary['files_analyzed']
        avg_classes_per_file = summary['total_classes'] / summary['files_analyzed']
        
        if 2 <= avg_functions_per_file <= 10 and avg_classes_per_file <= 3:
            factors['structure'] = 100
        else:
            factors['structure'] = 75
        
        # Type hints factor
        type_hint_ratio = summary['issues']['type_hints'] / (summary['total_functions'] + 1)
        factors['type_hints'] = min(100, type_hint_ratio * 100)
        
        # Overall score (weighted average)
        weights = {
            'documentation': 0.2,
            'code_quality': 0.3,
            'complexity': 0.2,
            'structure': 0.15,
            'type_hints': 0.15
        }
        
        overall_score = sum(factors[key] * weights[key] for key in factors)
        
        # Grade calculation
        if overall_score >= 90:
            grade = 'A+'
        elif overall_score >= 85:
            grade = 'A'
        elif overall_score >= 80:
            grade = 'A-'
        elif overall_score >= 75:
            grade = 'B+'
        elif overall_score >= 70:
            grade = 'B'
        elif overall_score >= 65:
            grade = 'B-'
        elif overall_score >= 60:
            grade = 'C+'
        elif overall_score >= 55:
            grade = 'C'
        elif overall_score >= 50:
            grade = 'C-'
        else:
            grade = 'D' if overall_score >= 40 else 'F'
        
        return {
            'score': round(overall_score, 1),
            'grade': grade,
            'factors': {k: round(v, 1) for k, v in factors.items()}
        }
    
    def generate_recommendations(self, analysis: Dict[str, Any], quality_score: Dict[str, Any]) -> List[str]:
        """Generate specific recommendations for improvement"""
        recommendations = []
        summary = analysis['summary']
        factors = quality_score['factors']
        
        # Documentation recommendations
        if factors['documentation'] < 70:
            recommendations.append("📝 Improve documentation: Add more comments and docstrings to functions and classes")
        
        # Code quality recommendations
        if summary['issues']['todo_comments'] > 10:
            recommendations.append(f"✅ Resolve {summary['issues']['todo_comments']} TODO comments")
        
        if summary['issues']['fixme_comments'] > 0:
            recommendations.append(f"🔧 Address {summary['issues']['fixme_comments']} FIXME comments")
        
        if summary['issues']['print_statements'] > 5:
            recommendations.append(f"🖨️ Remove {summary['issues']['print_statements']} print statements (use logging)")
        
        if summary['issues']['long_lines'] > 20:
            recommendations.append(f"📏 Fix {summary['issues']['long_lines']} lines longer than 120 characters")
        
        if summary['issues']['except_bare'] > 0:
            recommendations.append(f"🚫 Replace {summary['issues']['except_bare']} bare except clauses with specific exceptions")
        
        # Type hints recommendations
        if factors['type_hints'] < 50:
            recommendations.append("🎯 Add type hints to improve code clarity and IDE support")
        
        # Complexity recommendations
        if factors['complexity'] < 70:
            recommendations.append("🔄 Refactor complex functions to reduce cyclomatic complexity")
        
        # General recommendations
        if quality_score['score'] < 80:
            recommendations.append("🏗️ Consider implementing code formatting tools (black, isort)")
            recommendations.append("🔍 Set up automated code quality checks (flake8, pylint)")
        
        return recommendations
    
    def run_assessment(self) -> Dict[str, Any]:
        """Run complete code quality assessment"""
        print("🔍 Running Terminal 6 Code Quality Assessment...")
        
        # File structure analysis
        print("📁 Analyzing file structure...")
        structure = self.analyze_file_structure()
        self.results['detailed_analysis']['structure'] = structure
        
        # Python code analysis
        print("🐍 Analyzing Python code...")
        python_analysis = self.analyze_python_files()
        self.results['detailed_analysis']['python'] = python_analysis
        
        # Quality score calculation
        print("📊 Calculating quality score...")
        quality_score = self.calculate_quality_score(python_analysis)
        self.results['summary']['quality_score'] = quality_score
        
        # Generate recommendations
        print("💡 Generating recommendations...")
        recommendations = self.generate_recommendations(python_analysis, quality_score)
        self.results['recommendations'] = recommendations
        
        # Summary statistics
        self.results['summary']['file_statistics'] = {
            'python_files': structure['total_python_files'],
            'test_files': structure['test_files'],
            'test_coverage_ratio': round(structure['test_coverage_ratio'] * 100, 1),
            'total_lines_of_code': python_analysis['summary']['total_code'],
            'total_files_analyzed': python_analysis['summary']['files_analyzed']
        }
        
        return self.results

def main():
    """Main entry point"""
    project_root = Path(__file__).parent
    assessor = CodeQualityAssessor(str(project_root))
    
    results = assessor.run_assessment()
    
    # Display results
    print("\n" + "="*80)
    print("🎯 TERMINAL 6 CODE QUALITY ASSESSMENT RESULTS")
    print("="*80)
    
    quality = results['summary']['quality_score']
    stats = results['summary']['file_statistics']
    
    print(f"📊 Overall Quality Score: {quality['score']}/100 ({quality['grade']})")
    print(f"📁 Files Analyzed: {stats['total_files_analyzed']} Python files")
    print(f"📝 Lines of Code: {stats['total_lines_of_code']:,}")
    print(f"🧪 Test Coverage Ratio: {stats['test_coverage_ratio']}%")
    
    print("\n🎯 Quality Factor Breakdown:")
    for factor, score in quality['factors'].items():
        status = "✅" if score >= 80 else "⚠️" if score >= 60 else "❌"
        print(f"  {status} {factor.replace('_', ' ').title()}: {score}/100")
    
    print(f"\n💡 Recommendations ({len(results['recommendations'])}):")
    for i, rec in enumerate(results['recommendations'][:10], 1):
        print(f"  {i}. {rec}")
    
    if len(results['recommendations']) > 10:
        print(f"  ... and {len(results['recommendations']) - 10} more")
    
    # Save detailed results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"code_quality_assessment_{timestamp}.json"
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Detailed results saved to: {output_file}")
    
    # Return appropriate exit code
    return 0 if quality['score'] >= 70 else 1

if __name__ == "__main__":
    sys.exit(main())