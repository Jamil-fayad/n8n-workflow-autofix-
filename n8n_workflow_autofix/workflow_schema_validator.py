"""
n8n Workflow Schema Validator

Validates n8n workflow JSON against API requirements before deployment.
Provides detailed error messages for schema violations.
"""

import json
import logging
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    """Represents a schema validation error."""
    severity: str  # 'error' or 'warning'
    location: str  # Where the error occurred
    message: str  # Description of the error
    suggestion: Optional[str] = None  # How to fix it


class WorkflowSchemaValidator:
    """
    Validates n8n workflow JSON schema.
    """
    
    # Valid n8n node types
    VALID_NODE_TYPES = {
        "n8n-nodes-base.webhook",
        "n8n-nodes-base.httpRequest",
        "n8n-nodes-base.if",
        "n8n-nodes-base.switch",
        "n8n-nodes-base.set",
        "n8n-nodes-base.code",
        "n8n-nodes-base.merge",
        "n8n-nodes-base.splitInBatches",
        "n8n-nodes-base.errorTrigger",
        "n8n-nodes-base.scheduleTrigger",
        "n8n-nodes-base.postgres",
        "n8n-nodes-base.mysql",
        "n8n-nodes-base.mongodb",
        "n8n-nodes-base.redis",
        "n8n-nodes-base.slack",
        "n8n-nodes-base.discord",
        "n8n-nodes-base.telegram",
        "n8n-nodes-base.emailSend",
        "n8n-nodes-base.emailReadImap",
        "n8n-nodes-base.jira",
        "n8n-nodes-base.github",
        "n8n-nodes-base.gitlab",
        "n8n-nodes-base.googleSheets",
        "n8n-nodes-base.googleDrive",
        "n8n-nodes-base.aws",
        "n8n-nodes-base.azureBlob",
        "n8n-nodes-base.function",
        "n8n-nodes-base.functionItem",
        "n8n-nodes-base.wait",
        "n8n-nodes-base.noOp",
        "n8n-nodes-base.stickyNote",
    }
    
    # Forbidden properties
    FORBIDDEN_WORKFLOW_PROPS = {
        "id", "active", "versionId", "createdAt", "updatedAt", "tags"
    }
    
    FORBIDDEN_NODE_PROPS = {
        "credentials", "nodeVersion", "webhookId", "disabled", "notes",
        "notesInFlow", "color", "continueOnFail", "alwaysOutputData",
        "executeOnce", "retryOnFail", "maxTries", "waitBetweenTries"
    }
    
    # Required properties
    REQUIRED_WORKFLOW_PROPS = {"name", "nodes", "connections", "settings", "pinData"}
    REQUIRED_NODE_PROPS = {"parameters", "name", "type", "typeVersion", "position"}
    
    def __init__(self):
        """Initialize the validator."""
        self.errors: List[ValidationError] = []
    
    def validate(self, workflow: Dict[str, Any]) -> Tuple[bool, List[ValidationError]]:
        """
        Validate a workflow JSON.
        
        Args:
            workflow: Workflow JSON dict
        
        Returns:
            Tuple of (is_valid, list of errors)
        """
        self.errors = []
        
        # Validate workflow level
        self._validate_workflow_level(workflow)
        
        # Validate nodes
        if "nodes" in workflow:
            for i, node in enumerate(workflow["nodes"]):
                self._validate_node(node, i)
        
        # Validate connections
        if "connections" in workflow and "nodes" in workflow:
            self._validate_connections(workflow["connections"], workflow["nodes"])
        
        # Check for errors (not warnings)
        has_errors = any(e.severity == "error" for e in self.errors)
        
        return (not has_errors, self.errors)
    
    def _validate_workflow_level(self, workflow: Dict[str, Any]):
        """Validate workflow-level properties."""
        # Check for required properties
        for prop in self.REQUIRED_WORKFLOW_PROPS:
            if prop not in workflow:
                self.errors.append(ValidationError(
                    severity="error",
                    location="workflow",
                    message=f"Missing required property: '{prop}'",
                    suggestion=f"Add '{prop}' property to workflow"
                ))
        
        # Check for forbidden properties
        for prop in self.FORBIDDEN_WORKFLOW_PROPS:
            if prop in workflow:
                self.errors.append(ValidationError(
                    severity="error",
                    location="workflow",
                    message=f"Forbidden property: '{prop}'",
                    suggestion=f"Remove '{prop}' property (n8n generates this)"
                ))
        
        # Validate 'name' is a string
        if "name" in workflow and not isinstance(workflow["name"], str):
            self.errors.append(ValidationError(
                severity="error",
                location="workflow.name",
                message="Workflow name must be a string",
                suggestion="Set 'name' to a string value"
            ))
        
        # Validate 'nodes' is an array
        if "nodes" in workflow and not isinstance(workflow["nodes"], list):
            self.errors.append(ValidationError(
                severity="error",
                location="workflow.nodes",
                message="'nodes' must be an array",
                suggestion="Set 'nodes' to an array of node objects"
            ))
        
        # Validate 'connections' is an object
        if "connections" in workflow and not isinstance(workflow["connections"], dict):
            self.errors.append(ValidationError(
                severity="error",
                location="workflow.connections",
                message="'connections' must be an object",
                suggestion="Set 'connections' to an object"
            ))
    
    def _validate_node(self, node: Dict[str, Any], index: int):
        """Validate a single node."""
        node_name = node.get("name", f"node[{index}]")
        
        # Check for required properties
        for prop in self.REQUIRED_NODE_PROPS:
            if prop not in node:
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"nodes[{index}] ({node_name})",
                    message=f"Missing required property: '{prop}'",
                    suggestion=f"Add '{prop}' property to node"
                ))
        
        # Check for forbidden properties
        for prop in self.FORBIDDEN_NODE_PROPS:
            if prop in node:
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"nodes[{index}] ({node_name})",
                    message=f"Forbidden property: '{prop}'",
                    suggestion=f"Remove '{prop}' property from node"
                ))
        
        # Check for 'id' field
        if "id" in node:
            self.errors.append(ValidationError(
                severity="error",
                location=f"nodes[{index}] ({node_name})",
                message="Node has 'id' field",
                suggestion="Remove 'id' field (n8n generates node IDs)"
            ))
        
        # Validate typeVersion
        if "typeVersion" in node:
            if node["typeVersion"] not in [1, 2, 3]:
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"nodes[{index}] ({node_name})",
                    message=f"Invalid typeVersion: {node['typeVersion']}",
                    suggestion="Set typeVersion to 1, 2, or 3"
                ))
        
        # Validate node type
        if "type" in node:
            if node["type"] not in self.VALID_NODE_TYPES:
                self.errors.append(ValidationError(
                    severity="warning",
                    location=f"nodes[{index}] ({node_name})",
                    message=f"Unknown node type: {node['type']}",
                    suggestion="Verify this is a valid n8n node type"
                ))
        
        # Validate position is array of 2 numbers
        if "position" in node:
            if not isinstance(node["position"], list) or len(node["position"]) != 2:
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"nodes[{index}] ({node_name})",
                    message="'position' must be array of 2 numbers",
                    suggestion="Set 'position' to [x, y]"
                ))
        
        # Validate parameters is an object
        if "parameters" in node:
            if not isinstance(node["parameters"], dict):
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"nodes[{index}] ({node_name})",
                    message="'parameters' must be an object",
                    suggestion="Set 'parameters' to an object"
                ))
    
    def _validate_connections(self, connections: Dict[str, Any], nodes: List[Dict[str, Any]]):
        """Validate connections reference valid nodes."""
        node_names = {node.get("name") for node in nodes}
        
        for source_node, outputs in connections.items():
            if source_node not in node_names:
                self.errors.append(ValidationError(
                    severity="error",
                    location=f"connections.{source_node}",
                    message=f"Connection references non-existent node: {source_node}",
                    suggestion=f"Remove connection or add node '{source_node}'"
                ))
            
            if isinstance(outputs, dict):
                for output_type, connections_list in outputs.items():
                    if isinstance(connections_list, list):
                        for conn_group in connections_list:
                            if isinstance(conn_group, list):
                                for conn in conn_group:
                                    if isinstance(conn, dict):
                                        target_node = conn.get("node")
                                        if target_node and target_node not in node_names:
                                            self.errors.append(ValidationError(
                                                severity="error",
                                                location=f"connections.{source_node}",
                                                message=f"Connection references non-existent target: {target_node}",
                                                suggestion=f"Remove connection or add node '{target_node}'"
                                            ))
    
    def get_validation_report(self) -> str:
        """Get a formatted validation report."""
        if not self.errors:
            return "✅ Workflow schema is valid!"
        
        errors = [e for e in self.errors if e.severity == "error"]
        warnings = [e for e in self.errors if e.severity == "warning"]
        
        report = []
        
        if errors:
            report.append(f"❌ Found {len(errors)} error(s):\n")
            for i, error in enumerate(errors, 1):
                report.append(f"{i}. [{error.location}] {error.message}")
                if error.suggestion:
                    report.append(f"   → {error.suggestion}")
                report.append("")
        
        if warnings:
            report.append(f"⚠️  Found {len(warnings)} warning(s):\n")
            for i, warning in enumerate(warnings, 1):
                report.append(f"{i}. [{warning.location}] {warning.message}")
                if warning.suggestion:
                    report.append(f"   → {warning.suggestion}")
                report.append("")
        
        return "\n".join(report)


def validate_workflow_file(file_path: str) -> bool:
    """
    Validate a workflow JSON file.
    
    Args:
        file_path: Path to workflow JSON file
    
    Returns:
        True if valid, False otherwise
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    validator = WorkflowSchemaValidator()
    is_valid, errors = validator.validate(workflow)
    
    print(validator.get_validation_report())
    
    return is_valid


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python workflow_schema_validator.py <workflow.json>")
        sys.exit(1)
    
    is_valid = validate_workflow_file(sys.argv[1])
    sys.exit(0 if is_valid else 1)
