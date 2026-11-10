"""
Workflow Analysis Agent

Analyzes generated n8n workflows for issues and errors, then either:
1. Applies safe automated schema fixes (using N8nSchemaFixer)
2. Generates detailed reports for manual fixes

This agent focuses on DETECTION and REPORTING, not manual fixing,
to avoid degrading workflow quality.
"""

import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from copy import deepcopy

from .advanced_validator import AdvancedValidator, ValidationReport, ValidationIssue, ValidationSeverity
from .workflow_schema_validator import WorkflowSchemaValidator
from .n8n_schema_fixer import N8nSchemaFixer
from .logger import get_logger

logger = get_logger()


class IssueCategory(Enum):
    """Categories of issues found in workflows."""
    SCHEMA = "schema"  # Schema compliance issues
    SEMANTIC = "semantic"  # Logic and flow issues
    SECURITY = "security"  # Security vulnerabilities
    PERFORMANCE = "performance"  # Performance concerns
    BEST_PRACTICE = "best_practice"  # Best practice violations


class FixStrategy(Enum):
    """How an issue can be fixed."""
    AUTO_SCHEMA_FIX = "auto_schema_fix"  # Can be auto-fixed by N8nSchemaFixer
    MANUAL_REQUIRED = "manual_required"  # Requires manual intervention
    SUGGESTION_ONLY = "suggestion_only"  # Just a suggestion, not critical


@dataclass
class AnalysisIssue:
    """Extended issue with analysis metadata."""
    category: IssueCategory
    severity: ValidationSeverity
    fix_strategy: FixStrategy
    message: str
    node_id: Optional[str] = None
    location: Optional[str] = None  # e.g., "nodes[0].parameters.value"
    suggestion: Optional[str] = None
    code_example: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisReport:
    """Comprehensive analysis report."""
    workflow_name: str
    total_issues: int = 0
    auto_fixable_count: int = 0
    manual_fix_count: int = 0
    suggestion_count: int = 0
    
    issues: List[AnalysisIssue] = field(default_factory=list)
    
    # Validation scores
    semantic_score: float = 100.0
    security_score: float = 100.0
    performance_score: float = 100.0
    
    # Schema fixes applied
    schema_fixes_applied: List[str] = field(default_factory=list)
    
    def get_issues_by_category(self, category: IssueCategory) -> List[AnalysisIssue]:
        """Get issues filtered by category."""
        return [issue for issue in self.issues if issue.category == category]
    
    def get_issues_by_severity(self, severity: ValidationSeverity) -> List[AnalysisIssue]:
        """Get issues filtered by severity."""
        return [issue for issue in self.issues if issue.severity == severity]
    
    def get_issues_by_fix_strategy(self, strategy: FixStrategy) -> List[AnalysisIssue]:
        """Get issues filtered by fix strategy."""
        return [issue for issue in self.issues if issue.fix_strategy == strategy]


class WorkflowAnalysisAgent:
    """
    Analyzes workflows and generates comprehensive reports.
    
    Only applies SAFE automated schema fixes via N8nSchemaFixer.
    All other issues are reported for manual review.
    """
    
    def __init__(self):
        """Initialize the analysis agent."""
        self.schema_validator = WorkflowSchemaValidator()
        self.advanced_validator = AdvancedValidator()
        self.schema_fixer = N8nSchemaFixer()
    
    def analyze_workflow(self, workflow_data: Dict[str, Any]) -> AnalysisReport:
        """
        Perform comprehensive workflow analysis.
        
        Args:
            workflow_data: Workflow JSON data
        
        Returns:
            AnalysisReport with all findings
        """
        workflow_name = workflow_data.get("name", "Untitled Workflow")
        report = AnalysisReport(workflow_name=workflow_name)
        
        logger.info(f"Analyzing workflow: {workflow_name}")
        
        # 1. Schema validation
        self._analyze_schema(workflow_data, report)
        
        # 2. Advanced validation (semantic, security, performance)
        self._analyze_advanced(workflow_data, report)
        
        # 3. Calculate totals
        report.total_issues = len(report.issues)
        report.auto_fixable_count = len(report.get_issues_by_fix_strategy(FixStrategy.AUTO_SCHEMA_FIX))
        report.manual_fix_count = len(report.get_issues_by_fix_strategy(FixStrategy.MANUAL_REQUIRED))
        report.suggestion_count = len(report.get_issues_by_fix_strategy(FixStrategy.SUGGESTION_ONLY))
        
        logger.info(f"Analysis complete: {report.total_issues} issues found")
        
        return report
    
    def apply_schema_fixes(self, workflow_data: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
        """
        Apply ONLY safe automated schema fixes.
        
        Args:
            workflow_data: Original workflow data
        
        Returns:
            Tuple of (fixed_workflow, list_of_fixes_applied)
        """
        logger.info("Applying automated schema fixes...")
        
        # Use existing N8nSchemaFixer - it's proven and safe
        fixed_workflow = self.schema_fixer.fix_workflow(workflow_data)
        fixes_applied = self.schema_fixer.fixes_applied.copy()
        
        logger.info(f"Applied {len(fixes_applied)} schema fixes")
        
        return fixed_workflow, fixes_applied
    
    def generate_markdown_report(self, report: AnalysisReport) -> str:
        """
        Generate a detailed markdown report.
        
        Args:
            report: Analysis report
        
        Returns:
            Markdown-formatted report string
        """
        lines = []
        
        # Header
        lines.append(f"# Workflow Analysis Report: {report.workflow_name}")
        lines.append("")
        lines.append(f"**Generated**: {self._get_timestamp()}")
        lines.append("")
        
        # Summary
        lines.append("## Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Total Issues | {report.total_issues} |")
        lines.append(f"| Auto-Fixable (Schema) | {report.auto_fixable_count} |")
        lines.append(f"| Manual Fix Required | {report.manual_fix_count} |")
        lines.append(f"| Suggestions | {report.suggestion_count} |")
        lines.append("")
        
        # Scores
        lines.append("## Validation Scores")
        lines.append("")
        lines.append("| Category | Score |")
        lines.append("|----------|-------|")
        lines.append(f"| Semantic | {report.semantic_score:.1f}/100 |")
        lines.append(f"| Security | {report.security_score:.1f}/100 |")
        lines.append(f"| Performance | {report.performance_score:.1f}/100 |")
        lines.append("")
        
        # Schema fixes applied
        if report.schema_fixes_applied:
            lines.append("## Schema Fixes Applied")
            lines.append("")
            for fix in report.schema_fixes_applied:
                lines.append(f"- ✅ {fix}")
            lines.append("")
        
        # Issues by category
        if report.issues:
            lines.append("## Issues Found")
            lines.append("")
            
            # Group by category
            for category in IssueCategory:
                category_issues = report.get_issues_by_category(category)
                if category_issues:
                    lines.append(f"### {category.value.replace('_', ' ').title()}")
                    lines.append("")
                    
                    for issue in category_issues:
                        # Icon based on severity
                        icon = self._get_severity_icon(issue.severity)
                        
                        # Issue header
                        lines.append(f"#### {icon} {issue.message}")
                        lines.append("")
                        
                        # Details
                        if issue.node_id:
                            lines.append(f"**Node**: `{issue.node_id}`")
                        if issue.location:
                            lines.append(f"**Location**: `{issue.location}`")
                        lines.append(f"**Severity**: {issue.severity.value.upper()}")
                        lines.append(f"**Fix Strategy**: {issue.fix_strategy.value.replace('_', ' ').title()}")
                        lines.append("")
                        
                        # Suggestion
                        if issue.suggestion:
                            lines.append(f"**💡 Suggestion**: {issue.suggestion}")
                            lines.append("")
                        
                        # Code example
                        if issue.code_example:
                            lines.append("**Example**:")
                            lines.append("```json")
                            lines.append(issue.code_example)
                            lines.append("```")
                            lines.append("")
                        
                        lines.append("---")
                        lines.append("")
        else:
            lines.append("## ✅ No Issues Found!")
            lines.append("")
            lines.append("The workflow passed all validation checks.")
            lines.append("")
        
        return "\n".join(lines)
    
    def _analyze_schema(self, workflow_data: Dict[str, Any], report: AnalysisReport):
        """Analyze schema compliance."""
        is_valid, errors = self.schema_validator.validate(workflow_data)
        
        if not is_valid:
            # Schema errors are auto-fixable
            for error in errors:
                issue = AnalysisIssue(
                    category=IssueCategory.SCHEMA,
                    severity=ValidationSeverity.ERROR,
                    fix_strategy=FixStrategy.AUTO_SCHEMA_FIX,
                    message=error,
                    suggestion="Run schema auto-fix to resolve this issue"
                )
                report.issues.append(issue)
    
    def _analyze_advanced(self, workflow_data: Dict[str, Any], report: AnalysisReport):
        """Analyze semantic, security, and performance."""
        validation_report = self.advanced_validator.validate(workflow_data)
        
        # Copy scores
        report.semantic_score = validation_report.semantic_score
        report.security_score = validation_report.security_score
        report.performance_score = validation_report.performance_score
        
        # Convert validation issues to analysis issues
        for val_issue in validation_report.issues:
            # Determine category
            category = self._categorize_issue(val_issue)
            
            # Determine fix strategy
            fix_strategy = self._determine_fix_strategy(val_issue)
            
            issue = AnalysisIssue(
                category=category,
                severity=val_issue.severity,
                fix_strategy=fix_strategy,
                message=val_issue.message,
                node_id=val_issue.node_id,
                suggestion=val_issue.suggestion,
                details=val_issue.details
            )
            
            report.issues.append(issue)
    
    def _categorize_issue(self, val_issue: ValidationIssue) -> IssueCategory:
        """Categorize a validation issue."""
        category_map = {
            "semantic": IssueCategory.SEMANTIC,
            "security": IssueCategory.SECURITY,
            "performance": IssueCategory.PERFORMANCE,
            "structure": IssueCategory.SCHEMA,
        }
        
        return category_map.get(val_issue.category, IssueCategory.BEST_PRACTICE)
    
    def _determine_fix_strategy(self, val_issue: ValidationIssue) -> FixStrategy:
        """Determine how an issue should be fixed."""
        # Only schema/structure issues can be auto-fixed
        if val_issue.category == "structure":
            return FixStrategy.AUTO_SCHEMA_FIX
        
        # Critical and error severity require manual fixes
        if val_issue.severity in [ValidationSeverity.CRITICAL, ValidationSeverity.ERROR]:
            return FixStrategy.MANUAL_REQUIRED
        
        # Warnings and info are suggestions
        return FixStrategy.SUGGESTION_ONLY
    
    def _get_severity_icon(self, severity: ValidationSeverity) -> str:
        """Get icon for severity level."""
        icons = {
            ValidationSeverity.CRITICAL: "🚨",
            ValidationSeverity.ERROR: "❌",
            ValidationSeverity.WARNING: "⚠️",
            ValidationSeverity.INFO: "ℹ️"
        }
        return icons.get(severity, "•")
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def analyze_workflow_file(
    input_path: str,
    output_report_path: Optional[str] = None,
    apply_schema_fixes: bool = False,
    fixed_workflow_path: Optional[str] = None
) -> AnalysisReport:
    """
    Analyze a workflow file and optionally apply schema fixes.
    
    Args:
        input_path: Path to workflow JSON file
        output_report_path: Path to save markdown report (optional)
        apply_schema_fixes: Whether to apply automated schema fixes
        fixed_workflow_path: Path to save fixed workflow (if apply_schema_fixes=True)
    
    Returns:
        AnalysisReport
    """
    # Load workflow
    with open(input_path, 'r') as f:
        workflow_data = json.load(f)
    
    # Create agent and analyze
    agent = WorkflowAnalysisAgent()
    report = agent.analyze_workflow(workflow_data)
    
    # Apply schema fixes if requested
    if apply_schema_fixes and report.auto_fixable_count > 0:
        fixed_workflow, fixes = agent.apply_schema_fixes(workflow_data)
        report.schema_fixes_applied = fixes
        
        # Save fixed workflow
        if fixed_workflow_path:
            with open(fixed_workflow_path, 'w') as f:
                json.dump(fixed_workflow, f, indent=2)
            logger.info(f"Fixed workflow saved to: {fixed_workflow_path}")
    
    # Generate and save report
    if output_report_path:
        markdown_report = agent.generate_markdown_report(report)
        with open(output_report_path, 'w', encoding='utf-8') as f:
            f.write(markdown_report)
        logger.info(f"Analysis report saved to: {output_report_path}")
    
    return report
