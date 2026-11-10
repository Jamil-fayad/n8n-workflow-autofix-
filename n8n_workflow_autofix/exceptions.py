"""
Custom Exception Hierarchy for n8n Workflow Builder

Provides detailed error messages and recovery suggestions.
NO HARDCODED DATA - all errors are contextual and informative.
"""

from typing import Optional, Dict, Any


class N8nBuilderException(Exception):
    """Base exception for all n8n builder errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None, suggestion: Optional[str] = None):
        """
        Initialize exception with detailed context.
        
        Args:
            message: Error message
            details: Additional error details (dict)
            suggestion: Recovery suggestion for the user
        """
        self.message = message
        self.details = details or {}
        self.suggestion = suggestion
        
        # Build full error message
        full_message = f"{message}"
        
        if self.details:
            full_message += f"\n\nDetails: {self._format_details()}"
        
        if self.suggestion:
            full_message += f"\n\n💡 Suggestion: {self.suggestion}"
        
        super().__init__(full_message)
    
    def _format_details(self) -> str:
        """Format details dictionary for display."""
        if not self.details:
            return ""
        
        lines = []
        for key, value in self.details.items():
            lines.append(f"  - {key}: {value}")
        return "\n" + "\n".join(lines)


class N8nAPIException(N8nBuilderException):
    """Exception for n8n API connection and communication errors."""
    
    def __init__(
        self, 
        message: str, 
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        endpoint: Optional[str] = None,
        **kwargs
    ):
        details = {
            "status_code": status_code,
            "endpoint": endpoint,
            "response": response_body[:200] if response_body else None  # Truncate long responses
        }
        details = {k: v for k, v in details.items() if v is not None}
        
        # Provide context-specific suggestions
        suggestion = self._get_suggestion(status_code)
        
        # Clean kwargs to avoid duplication
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)
    
    @staticmethod
    def _get_suggestion(status_code: Optional[int]) -> Optional[str]:
        """Get recovery suggestion based on status code."""
        suggestions = {
            401: "Check your N8N_API_KEY in the .env file. Ensure it's valid and has proper permissions.",
            403: "Your API key doesn't have permission for this operation. Check n8n user permissions.",
            404: "The requested resource was not found. Verify the workflow ID or endpoint URL.",
            429: "Rate limit exceeded. Wait a moment and try again, or reduce request frequency.",
            500: "n8n server error. Check your n8n instance logs for details.",
            503: "n8n service unavailable. Ensure your n8n instance is running and accessible."
        }
        return suggestions.get(status_code)



class N8nConnectionException(N8nAPIException):
    """Exception for n8n connection failures."""
    
    def __init__(self, message: str, instance_url: Optional[str] = None, **kwargs):
        details = {"instance_url": instance_url} if instance_url else {}
        suggestion = (
            "Ensure your n8n instance is running and accessible. "
            f"Check N8N_INSTANCE_URL in .env file. "
            "For local instances, verify: docker ps | grep n8n"
        )
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class WorkflowValidationException(N8nBuilderException):
    """Exception for workflow validation failures."""
    
    def __init__(
        self, 
        message: str, 
        validation_errors: Optional[list] = None,
        workflow_name: Optional[str] = None,
        **kwargs
    ):
        details = {}
        if workflow_name:
            details["workflow_name"] = workflow_name
        if validation_errors:
            details["errors"] = validation_errors
        
        suggestion = "Review the validation errors above and fix the workflow structure."
        
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class SemanticValidationException(WorkflowValidationException):
    """Exception for semantic/logic validation failures."""
    
    def __init__(self, message: str, issues: Optional[list] = None, **kwargs):
        details = {"semantic_issues": issues} if issues else {}
        suggestion = (
            "The workflow has logical issues that may cause runtime problems. "
            "Review the workflow logic and connections between nodes."
        )
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class SecurityValidationException(WorkflowValidationException):
    """Exception for security validation failures."""
    
    def __init__(self, message: str, vulnerabilities: Optional[list] = None, severity: str = "medium", **kwargs):
        details = {
            "vulnerabilities": vulnerabilities,
            "severity": severity.upper()
        }
        details = {k: v for k, v in details.items() if v is not None}
        
        suggestion = (
            "Security issues detected in the workflow. "
            "Never hardcode credentials - use n8n's credential system. "
            "Ensure all HTTP connections use HTTPS in production."
        )
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class TestExecutionException(N8nBuilderException):
    """Exception for test execution failures."""
    
    def __init__(
        self, 
        message: str, 
        test_name: Optional[str] = None,
        execution_id: Optional[str] = None,
        error_details: Optional[str] = None,
        **kwargs
    ):
        details = {
            "test_name": test_name,
            "execution_id": execution_id,
            "error": error_details
        }
        details = {k: v for k, v in details.items() if v is not None}
        
        suggestion = (
            "Test execution failed. Check the test data and workflow configuration. "
            "Review execution logs for detailed error information."
        )
        
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class ConfigurationException(N8nBuilderException):
    """Exception for configuration errors."""
    
    def __init__(
        self, 
        message: str, 
        missing_vars: Optional[list] = None,
        config_file: str = ".env",
        **kwargs
    ):
        details = {}
        if missing_vars:
            details["missing_variables"] = missing_vars
        details["config_file"] = config_file
        
        suggestion = self._get_config_suggestion(missing_vars)
        
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)
    
    @staticmethod
    def _get_config_suggestion(missing_vars: Optional[list]) -> str:
        """Generate suggestion based on missing variables."""
        base_suggestion = "Create or update your .env file with the required configuration."
        
        if not missing_vars:
            return base_suggestion
        
        examples = []
        var_examples = {
            "N8N_INSTANCE_URL": "N8N_INSTANCE_URL=http://localhost:5678",
            "N8N_API_KEY": "N8N_API_KEY=your-api-key-here",
            "MISTRAL_API_KEY": "MISTRAL_API_KEY=your-mistral-key",
            "OPENAI_API_KEY": "OPENAI_API_KEY=your-openai-key",
        }
        
        for var in missing_vars:
            if var in var_examples:
                examples.append(var_examples[var])
        
        if examples:
            return f"{base_suggestion}\n\nExample:\n" + "\n".join(examples)
        
        return base_suggestion


class WorkflowNotFoundException(N8nBuilderException):
    """Exception when a workflow cannot be found."""
    
    def __init__(self, workflow_id: Optional[str] = None, workflow_name: Optional[str] = None, **kwargs):
        details = {}
        if workflow_id:
            details["workflow_id"] = workflow_id
        if workflow_name:
            details["workflow_name"] = workflow_name
        
        message = "Workflow not found"
        suggestion = "Verify the workflow ID or name. Use list_workflows() to see available workflows."
        
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)


class RateLimitException(N8nAPIException):
    """Exception for API rate limiting."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        details = {}
        if retry_after:
            details["retry_after_seconds"] = retry_after
        
        suggestion = (
            f"Rate limit exceeded. "
            f"{'Wait ' + str(retry_after) + ' seconds before retrying.' if retry_after else 'Wait before retrying.'} "
            "Consider implementing request throttling or using caching."
        )
        
        # N8nAPIException already handles cleanup, but for safety:
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, status_code=429, details=details, suggestion=suggestion, **kwargs)


class WorkflowDatabaseException(N8nBuilderException):
    """Exception for workflow database operations."""
    
    def __init__(self, message: str, operation: Optional[str] = None, **kwargs):
        details = {"operation": operation} if operation else {}
        suggestion = (
            "Error accessing workflow database. "
            "Check your internet connection for GitHub access, or use cached workflows."
        )
        kwargs.pop('details', None)
        kwargs.pop('suggestion', None)
        super().__init__(message, details=details, suggestion=suggestion, **kwargs)

