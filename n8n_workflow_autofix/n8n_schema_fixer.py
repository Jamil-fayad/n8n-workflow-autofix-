"""
n8n Schema Fixer

Automatically fixes common n8n workflow JSON schema issues to ensure
compatibility with n8n API import requirements.

This module addresses:
- Invalid top-level properties
- Incorrect node structures (Set, Switch, etc.)
- Invalid typeVersion values
- Non-existent node types
- Forbidden node-level properties
"""

import json
import logging
from typing import Dict, List, Any, Optional
from copy import deepcopy

logger = logging.getLogger(__name__)


class N8nSchemaFixer:
    """
    Fixes n8n workflow JSON schema issues for API compatibility.
    """
    
    # Valid n8n node types (core nodes)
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
    
    # Forbidden workflow-level properties
    FORBIDDEN_WORKFLOW_PROPS = {
        "id", "active", "versionId", "createdAt", "updatedAt", "tags"
    }
    
    # Forbidden node-level properties
    FORBIDDEN_NODE_PROPS = {
        "credentials", "nodeVersion", "webhookId", "disabled", "notes",
        "notesInFlow", "color", "continueOnFail", "alwaysOutputData",
        "executeOnce", "retryOnFail", "maxTries", "waitBetweenTries"
    }
    
    # Required workflow properties
    REQUIRED_WORKFLOW_PROPS = {"name", "nodes", "connections", "settings", "pinData"}
    
    # Required node properties
    REQUIRED_NODE_PROPS = {"parameters", "name", "type", "typeVersion", "position"}
    
    def __init__(self):
        """Initialize the schema fixer."""
        self.fixes_applied = []
    
    def fix_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fix all schema issues in a workflow.
        
        Args:
            workflow: Workflow JSON dict
        
        Returns:
            Fixed workflow JSON dict
        """
        self.fixes_applied = []
        workflow = deepcopy(workflow)
        
        # Fix workflow-level issues
        workflow = self._fix_workflow_level(workflow)
        
        # Fix node-level issues
        if "nodes" in workflow:
            workflow["nodes"] = [self._fix_node(node) for node in workflow["nodes"]]
        
        # Ensure required properties exist
        workflow = self._ensure_required_properties(workflow)
        
        if self.fixes_applied:
            logger.info(f"Applied {len(self.fixes_applied)} schema fixes")
            for fix in self.fixes_applied:
                logger.debug(f"  - {fix}")
        
        return workflow
    
    def _fix_workflow_level(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Remove forbidden workflow-level properties."""
        for prop in list(workflow.keys()):
            if prop in self.FORBIDDEN_WORKFLOW_PROPS:
                del workflow[prop]
                self.fixes_applied.append(f"Removed forbidden workflow property: {prop}")
        
        return workflow
    
    def _fix_node(self, node: Dict[str, Any]) -> Dict[str, Any]:
        """Fix a single node's schema issues."""
        # Remove 'id' field if present (n8n generates these)
        if "id" in node:
            del node["id"]
            self.fixes_applied.append(f"Removed node 'id' field from: {node.get('name', 'unknown')}")
        
        # Fix typeVersion
        if "typeVersion" in node:
            if node["typeVersion"] not in [1, 2, 3]:
                old_version = node["typeVersion"]
                node["typeVersion"] = 1
                self.fixes_applied.append(
                    f"Fixed typeVersion {old_version} → 1 for node: {node.get('name', 'unknown')}"
                )
        
        # Remove forbidden node properties
        for prop in list(node.keys()):
            if prop in self.FORBIDDEN_NODE_PROPS:
                del node[prop]
                self.fixes_applied.append(
                    f"Removed forbidden node property '{prop}' from: {node.get('name', 'unknown')}"
                )
        
        # Fix node-specific parameter structures
        node_type = node.get("type", "")
        
        if node_type == "n8n-nodes-base.set":
            node = self._fix_set_node(node)
        elif node_type == "n8n-nodes-base.switch":
            node = self._fix_switch_node(node)
        
        # Warn about non-existent node types
        if node_type and node_type not in self.VALID_NODE_TYPES:
            logger.warning(f"Unknown node type: {node_type} (node: {node.get('name', 'unknown')})")
            self.fixes_applied.append(f"WARNING: Unknown node type: {node_type}")
        
        return node
    
    def _fix_set_node(self, node: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fix Set node parameter structure.
        
        Converts from incorrect format to correct n8n format.
        """
        params = node.get("parameters", {})
        
        # Check if using incorrect 'assignments' structure
        if "assignments" in params and isinstance(params["assignments"], dict):
            if "assignments" in params["assignments"]:
                # This is the incorrect nested structure
                assignments = params["assignments"]["assignments"]
                
                # Convert to correct 'values' structure
                values = {"string": [], "number": [], "boolean": []}
                
                for assignment in assignments:
                    value_type = assignment.get("type", "string")
                    if value_type not in values:
                        values[value_type] = []
                    
                    values[value_type].append({
                        "name": assignment.get("name", ""),
                        "value": assignment.get("value", "")
                    })
                
                node["parameters"] = {"values": values, "options": params.get("options", {})}
                self.fixes_applied.append(
                    f"Fixed Set node structure for: {node.get('name', 'unknown')}"
                )
        
        return node
    
    def _fix_switch_node(self, node: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fix Switch node parameter structure.
        
        Ensures correct n8n Switch node format.
        """
        params = node.get("parameters", {})
        
        # Check if using incorrect nested 'rules' structure
        if "rules" in params and isinstance(params["rules"], dict):
            if "rules" in params["rules"]:
                # This might be incorrectly nested
                rules = params["rules"]["rules"]
                
                # Validate structure - Switch node in n8n v1 uses 'conditions'
                # For typeVersion 1, we should use 'conditions' not 'rules'
                if node.get("typeVersion") == 1:
                    # Convert to IF node conditions format
                    if rules and len(rules) > 0:
                        first_rule = rules[0]
                        if "conditions" in first_rule:
                            node["parameters"] = first_rule
                            self.fixes_applied.append(
                                f"Fixed Switch node structure for: {node.get('name', 'unknown')}"
                            )
        
        return node
    
    def _ensure_required_properties(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure all required properties exist."""
        # Ensure workflow has required properties
        if "settings" not in workflow:
            workflow["settings"] = {}
            self.fixes_applied.append("Added missing 'settings' property")
        
        if "pinData" not in workflow:
            workflow["pinData"] = {}
            self.fixes_applied.append("Added missing 'pinData' property")
        
        if "connections" not in workflow:
            workflow["connections"] = {}
            self.fixes_applied.append("Added missing 'connections' property")
        
        return workflow
    
    def get_fixes_report(self) -> str:
        """Get a report of all fixes applied."""
        if not self.fixes_applied:
            return "No schema fixes needed - workflow is valid!"
        
        report = f"Applied {len(self.fixes_applied)} schema fixes:\n"
        for i, fix in enumerate(self.fixes_applied, 1):
            report += f"{i}. {fix}\n"
        
        return report


def fix_workflow_file(input_path: str, output_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Fix a workflow JSON file.
    
    Args:
        input_path: Path to input workflow JSON
        output_path: Path to save fixed workflow (optional, defaults to input_path)
    
    Returns:
        Fixed workflow dict
    """
    with open(input_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    fixer = N8nSchemaFixer()
    fixed_workflow = fixer.fix_workflow(workflow)
    
    output_path = output_path or input_path
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(fixed_workflow, f, indent=2)
    
    print(fixer.get_fixes_report())
    
    return fixed_workflow


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python n8n_schema_fixer.py <workflow.json> [output.json]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else input_file
    
    fix_workflow_file(input_file, output_file)
