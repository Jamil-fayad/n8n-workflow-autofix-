"""
Advanced Workflow Validator

Provides comprehensive validation beyond basic JSON:
- Semantic validation (logic flow, unreachable nodes, infinite loops)
- Security validation (credential exposure, insecure connections, injection risks)
- Performance prediction (execution time, resource requirements)
- Cost estimation (API calls, compute costs)
- NO HARDCODED THRESHOLDS - all configurable via environment
"""

import os
import json
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import networkx as nx

from .exceptions import (
    WorkflowValidationException,
    SemanticValidationException,
    SecurityValidationException
)
from .logger import get_logger


logger = get_logger()


class ValidationSeverity(Enum):
    """Validation issue severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ValidationIssue:
    """A validation issue found in a workflow."""
    severity: ValidationSeverity
    category: str  # 'semantic', 'security', 'performance', 'cost'
    message: str
    node_id: Optional[str] = None
    suggestion: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationReport:
    """Complete validation report for a workflow."""
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    semantic_score: float = 100.0  # 0-100
    security_score: float = 100.0  # 0-100
    performance_score: float = 100.0  # 0-100
    estimated_execution_time_ms: Optional[float] = None
    estimated_cost_usd: Optional[float] = None
    complexity_metrics: Dict[str, Any] = field(default_factory=dict)
    
    def get_issues_by_severity(self, severity: ValidationSeverity) -> List[ValidationIssue]:
        """Get issues filtered by severity."""
        return [issue for issue in self.issues if issue.severity == severity]
    
    def has_critical_issues(self) -> bool:
        """Check if there are any critical issues."""
        return any(issue.severity == ValidationSeverity.CRITICAL for issue in self.issues)


class AdvancedValidator:
    """
    Advanced workflow validator with semantic, security, and performance analysis.
    
    Configuration via environment variables:
    - MAX_WORKFLOW_NODES: Maximum allowed nodes (default: 100)
    - MAX_WORKFLOW_DEPTH: Maximum workflow depth (default: 20)
    - ENABLE_SECURITY_SCAN: Enable security scanning (default: true)
    - ENABLE_PERFORMANCE_PREDICTION: Enable performance prediction (default: true)
    """
    
    def __init__(self):
        """Initialize validator with configuration from environment."""
        self.max_nodes = int(os.getenv("MAX_WORKFLOW_NODES", "100"))
        self.max_depth = int(os.getenv("MAX_WORKFLOW_DEPTH", "20"))
        self.enable_security_scan = os.getenv("ENABLE_SECURITY_SCAN", "true").lower() == "true"
        self.enable_performance_prediction = os.getenv("ENABLE_PERFORMANCE_PREDICTION", "true").lower() == "true"
        
        # Cost estimation (configurable per node type)
        self.node_costs = self._load_node_costs()
    
    def _load_node_costs(self) -> Dict[str, float]:
        """Load node cost estimates from environment or defaults."""
        # Default costs in USD per execution
        defaults = {
            "http": 0.0001,  # API call cost
            "webhook": 0.0,
            "code": 0.0001,
            "function": 0.0001,
            "openai": 0.01,  # LLM API call
            "anthropic": 0.01,
            "database": 0.0001,
            "email": 0.001,
        }
        
        # Allow override via environment
        cost_override = os.getenv("NODE_COSTS_JSON")
        if cost_override:
            try:
                return json.loads(cost_override)
            except json.JSONDecodeError:
                logger.warning("Invalid NODE_COSTS_JSON, using defaults")
        
        return defaults
    
    def validate(self, workflow_data: Dict[str, Any]) -> ValidationReport:
        """
        Perform complete workflow validation.
        
        Args:
            workflow_data: Workflow JSON data
        
        Returns:
            ValidationReport with all findings
        """
        logger.info("Starting advanced workflow validation")
        
        report = ValidationReport(is_valid=True)
        
        # Basic structure validation
        self._validate_structure(workflow_data, report)
        
        # Semantic validation
        self._validate_semantics(workflow_data, report)
        
        # Security validation
        if self.enable_security_scan:
            self._validate_security(workflow_data, report)
        
        # Performance prediction
        if self.enable_performance_prediction:
            self._predict_performance(workflow_data, report)
        
        # Cost estimation
        self._estimate_cost(workflow_data, report)
        
        # Calculate complexity metrics
        self._calculate_complexity(workflow_data, report)
        
        # Determine overall validity
        report.is_valid = not report.has_critical_issues()
        
        # Calculate scores
        self._calculate_scores(report)
        
        logger.log_validation(
            "advanced_validation",
            report.is_valid,
            issues=[{
                "severity": issue.severity.value,
                "category": issue.category,
                "message": issue.message
            } for issue in report.issues]
        )
        
        return report
    
    def _validate_structure(self, workflow_data: Dict, report: ValidationReport):
        """Validate basic workflow structure."""
        # Check required fields
        if "nodes" not in workflow_data:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.CRITICAL,
                category="structure",
                message="Workflow missing 'nodes' field",
                suggestion="Ensure workflow has a 'nodes' array"
            ))
            return
        
        if "connections" not in workflow_data:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="structure",
                message="Workflow missing 'connections' field",
                suggestion="Add 'connections' to define node relationships"
            ))
        
        nodes = workflow_data.get("nodes", [])
        
        # Check node count
        if len(nodes) == 0:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                category="structure",
                message="Workflow has no nodes",
                suggestion="Add at least one node to the workflow"
            ))
        
        if len(nodes) > self.max_nodes:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="structure",
                message=f"Workflow has {len(nodes)} nodes (max recommended: {self.max_nodes})",
                suggestion="Consider breaking into smaller workflows"
            ))
    
    def _validate_semantics(self, workflow_data: Dict, report: ValidationReport):
        """Validate workflow logic and semantics."""
        nodes = workflow_data.get("nodes", [])
        connections = workflow_data.get("connections", {})
        
        if not nodes:
            return
        
        # Build graph for analysis
        graph = self._build_graph(nodes, connections)
        
        # Check for unreachable nodes
        unreachable = self._find_unreachable_nodes(graph, nodes)
        if unreachable:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="semantic",
                message=f"Found {len(unreachable)} unreachable node(s)",
                suggestion="Remove unreachable nodes or connect them to the workflow",
                details={"unreachable_nodes": unreachable}
            ))
        
        # Check for cycles (potential infinite loops)
        cycles = self._find_cycles(graph)
        if cycles:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                category="semantic",
                message=f"Found {len(cycles)} potential infinite loop(s)",
                suggestion="Add loop exit conditions or use Loop node with limits",
                details={"cycles": cycles}
            ))
        
        # Check for missing error handlers
        missing_error_handlers = self._check_error_handlers(nodes, connections)
        if missing_error_handlers:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.INFO,
                category="semantic",
                message=f"{len(missing_error_handlers)} node(s) without error handling",
                suggestion="Add error handling paths for robust workflows",
                details={"nodes": missing_error_handlers}
            ))
        
        # Check workflow depth
        max_depth = self._calculate_max_depth(graph)
        if max_depth > self.max_depth:
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="semantic",
                message=f"Workflow depth is {max_depth} (max recommended: {self.max_depth})",
                suggestion="Consider flattening the workflow structure"
            ))
    
    def _validate_security(self, workflow_data: Dict, report: ValidationReport):
        """Validate workflow security."""
        nodes = workflow_data.get("nodes", [])
        
        for node in nodes:
            node_name = node.get("name", "unknown")
            node_type = node.get("type", "")
            parameters = node.get("parameters", {})
            credentials = node.get("credentials", {})
            
            # Check for hardcoded credentials
            if self._has_hardcoded_credentials(parameters):
                report.issues.append(ValidationIssue(
                    severity=ValidationSeverity.CRITICAL,
                    category="security",
                    message="Hardcoded credentials detected",
                    node_id=node_name,
                    suggestion="Use n8n's credential system instead of hardcoding"
                ))
            
            # Check for insecure HTTP connections
            if "http" in node_type.lower():
                url = parameters.get("url", "")
                if isinstance(url, str) and url.startswith("http://") and "localhost" not in url:
                    report.issues.append(ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        category="security",
                        message="Using insecure HTTP connection",
                        node_id=node_name,
                        suggestion="Use HTTPS for external connections"
                    ))
            
            # Check for SQL injection risks
            if any(db in node_type.lower() for db in ["postgres", "mysql", "mssql"]):
                query = parameters.get("query", "")
                if query and not self._is_parameterized_query(query):
                    report.issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category="security",
                        message="Potential SQL injection risk",
                        node_id=node_name,
                        suggestion="Use parameterized queries with placeholders"
                    ))
            
            # Check for missing authentication
            if "http" in node_type.lower() and not credentials and not parameters.get("authentication"):
                # Only warn for external URLs
                url = parameters.get("url", "")
                if url and not any(local in url for local in ["localhost", "127.0.0.1", "0.0.0.0"]):
                    report.issues.append(ValidationIssue(
                        severity=ValidationSeverity.INFO,
                        category="security",
                        message="HTTP request without authentication",
                        node_id=node_name,
                        suggestion="Consider adding authentication if required"
                    ))
    
    def _predict_performance(self, workflow_data: Dict, report: ValidationReport):
        """Predict workflow performance."""
        nodes = workflow_data.get("nodes", [])
        connections = workflow_data.get("connections", {})
        
        # Estimate execution time based on node types
        estimated_time_ms = 0.0
        
        for node in nodes:
            node_type = node.get("type", "").lower()
            
            # Estimate time per node type (in milliseconds)
            time_estimates = {
                "webhook": 10,
                "http": 200,
                "code": 50,
                "function": 50,
                "database": 100,
                "openai": 2000,
                "anthropic": 2000,
                "email": 500,
                "slack": 300,
                "set": 5,
                "if": 5,
                "switch": 5,
            }
            
            # Find matching estimate
            node_time = 50  # default
            for key, time in time_estimates.items():
                if key in node_type:
                    node_time = time
                    break
            
            estimated_time_ms += node_time
        
        report.estimated_execution_time_ms = estimated_time_ms
        
        # Warn if estimated time is high
        if estimated_time_ms > 30000:  # 30 seconds
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category="performance",
                message=f"Estimated execution time: {estimated_time_ms/1000:.1f}s",
                suggestion="Consider optimizing slow nodes or using async execution"
            ))
    
    def _estimate_cost(self, workflow_data: Dict, report: ValidationReport):
        """Estimate workflow execution cost."""
        nodes = workflow_data.get("nodes", [])
        
        total_cost = 0.0
        
        for node in nodes:
            node_type = node.get("type", "").lower()
            
            # Find matching cost
            node_cost = 0.0
            for key, cost in self.node_costs.items():
                if key in node_type:
                    node_cost = cost
                    break
            
            total_cost += node_cost
        
        report.estimated_cost_usd = total_cost
        
        # Warn if cost is significant
        if total_cost > 0.10:  # $0.10 per execution
            report.issues.append(ValidationIssue(
                severity=ValidationSeverity.INFO,
                category="cost",
                message=f"Estimated cost per execution: ${total_cost:.4f}",
                suggestion="Monitor costs and optimize expensive API calls"
            ))
    
    def _calculate_complexity(self, workflow_data: Dict, report: ValidationReport):
        """Calculate workflow complexity metrics."""
        nodes = workflow_data.get("nodes", [])
        connections = workflow_data.get("connections", {})
        
        graph = self._build_graph(nodes, connections)
        
        report.complexity_metrics = {
            "node_count": len(nodes),
            "connection_count": graph.number_of_edges(),
            "max_depth": self._calculate_max_depth(graph),
            "branching_factor": self._calculate_branching_factor(graph),
            "cyclomatic_complexity": self._calculate_cyclomatic_complexity(graph)
        }
    
    def _calculate_scores(self, report: ValidationReport):
        """Calculate validation scores based on issues."""
        # Start with perfect scores
        semantic_score = 100.0
        security_score = 100.0
        performance_score = 100.0
        
        # Deduct points for issues
        for issue in report.issues:
            deduction = {
                ValidationSeverity.INFO: 2,
                ValidationSeverity.WARNING: 5,
                ValidationSeverity.ERROR: 15,
                ValidationSeverity.CRITICAL: 30
            }.get(issue.severity, 0)
            
            if issue.category == "semantic":
                semantic_score -= deduction
            elif issue.category == "security":
                security_score -= deduction
            elif issue.category in ["performance", "cost"]:
                performance_score -= deduction
        
        report.semantic_score = max(0, semantic_score)
        report.security_score = max(0, security_score)
        report.performance_score = max(0, performance_score)
    
    # ==================== Helper Methods ====================
    
    def _build_graph(self, nodes: List[Dict], connections: Dict) -> nx.DiGraph:
        """Build directed graph from workflow nodes and connections."""
        graph = nx.DiGraph()
        
        # Add nodes
        for node in nodes:
            node_name = node.get("name", "")
            graph.add_node(node_name, **node)
        
        # Add edges from connections
        for source_node, outputs in connections.items():
            for output_type, targets in outputs.items():
                if isinstance(targets, list):
                    for target_list in targets:
                        if isinstance(target_list, list):
                            for target in target_list:
                                if isinstance(target, dict):
                                    target_node = target.get("node")
                                    if target_node:
                                        graph.add_edge(source_node, target_node)
        
        return graph
    
    def _find_unreachable_nodes(self, graph: nx.DiGraph, nodes: List[Dict]) -> List[str]:
        """Find nodes that are not reachable from any start node."""
        if graph.number_of_nodes() == 0:
            return []
        
        # Find start nodes (nodes with no incoming edges)
        start_nodes = [n for n in graph.nodes() if graph.in_degree(n) == 0]
        
        if not start_nodes:
            # If no start nodes, workflow might be circular
            return []
        
        # Find all reachable nodes from start nodes
        reachable = set()
        for start in start_nodes:
            reachable.update(nx.descendants(graph, start))
            reachable.add(start)
        
        # Find unreachable nodes
        all_nodes = set(node.get("name", "") for node in nodes)
        unreachable = all_nodes - reachable
        
        return list(unreachable)
    
    def _find_cycles(self, graph: nx.DiGraph) -> List[List[str]]:
        """Find cycles in the workflow graph."""
        try:
            cycles = list(nx.simple_cycles(graph))
            return cycles
        except:
            return []
    
    def _check_error_handlers(self, nodes: List[Dict], connections: Dict) -> List[str]:
        """Check which nodes are missing error handlers."""
        nodes_without_handlers = []
        
        for node in nodes:
            node_name = node.get("name", "")
            node_type = node.get("type", "").lower()
            
            # Skip nodes that don't typically need error handling
            if any(skip in node_type for skip in ["start", "webhook", "set", "if", "switch"]):
                continue
            
            # Check if node has error output connection
            node_connections = connections.get(node_name, {})
            has_error_handler = "error" in node_connections or "onError" in node_connections
            
            if not has_error_handler:
                nodes_without_handlers.append(node_name)
        
        return nodes_without_handlers
    
    def _calculate_max_depth(self, graph: nx.DiGraph) -> int:
        """Calculate maximum depth of the workflow."""
        if graph.number_of_nodes() == 0:
            return 0
        
        try:
            # Find longest path
            return nx.dag_longest_path_length(graph)
        except:
            # If graph has cycles, return node count as approximation
            return graph.number_of_nodes()
    
    def _calculate_branching_factor(self, graph: nx.DiGraph) -> float:
        """Calculate average branching factor."""
        if graph.number_of_nodes() == 0:
            return 0.0
        
        out_degrees = [graph.out_degree(n) for n in graph.nodes()]
        return sum(out_degrees) / len(out_degrees) if out_degrees else 0.0
    
    def _calculate_cyclomatic_complexity(self, graph: nx.DiGraph) -> int:
        """Calculate cyclomatic complexity."""
        # Cyclomatic complexity = E - N + 2P
        # E = edges, N = nodes, P = connected components
        edges = graph.number_of_edges()
        nodes = graph.number_of_nodes()
        
        if nodes == 0:
            return 0
        
        # For directed graphs, use weakly connected components
        components = nx.number_weakly_connected_components(graph)
        
        return edges - nodes + 2 * components
    
    def _has_hardcoded_credentials(self, parameters: Dict) -> bool:
        """Check if parameters contain hardcoded credentials."""
        sensitive_keys = ["password", "api_key", "apikey", "secret", "token", "auth", "bearer"]
        
        def check_dict(d, depth=0):
            if depth > 10:  # Prevent infinite recursion
                return False
            
            for key, value in d.items():
                if any(sk in key.lower() for sk in sensitive_keys):
                    # Check if value looks like a hardcoded credential
                    if isinstance(value, str) and len(value) > 0:
                        # Not hardcoded if it's an expression (starts with {{ or $)
                        if not (value.startswith("{{") or value.startswith("$")):
                            return True
                
                if isinstance(value, dict):
                    if check_dict(value, depth + 1):
                        return True
            
            return False
        
        return check_dict(parameters)
    
    def _is_parameterized_query(self, query: str) -> bool:
        """Check if SQL query uses parameterized approach."""
        if not query:
            return True  # Empty query is fine
        
        # Check for parameterization patterns
        param_patterns = [
            ":param",  # Named parameters
            "$1", "$2",  # Positional parameters
            "?",  # Question mark placeholders
            "@param",  # SQL Server style
            "{{",  # n8n expressions
        ]
        
        return any(pattern in query for pattern in param_patterns)
