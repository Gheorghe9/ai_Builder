"""
Error handling system for AI Mentor Pro.

Provides decorators and utilities for consistent error handling across the application.
"""

import asyncio
import functools
import logging
import sys
import traceback
from typing import Any, Callable, Optional, Type, TypeVar, cast, Dict, Tuple

from fastapi import HTTPException, status
from pydantic import BaseModel

# Type variable for generic function typing
F = TypeVar('F', bound=Callable[..., Any])

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class ErrorResponse(BaseModel):
    """Standard error response format."""
    success: bool = False
    error: str
    details: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None

class DatabaseError(Exception):
    """Base exception for database-related errors."""
    def __init__(self, message: str, error_code: str = "database_error", details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)

class ValidationError(Exception):
    """Raised when input validation fails."""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)

class NotFoundError(Exception):
    """Raised when a requested resource is not found."""
    def __init__(self, resource: str, identifier: Any):
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} with id {identifier} not found")

def handle_errors(
    log_errors: bool = True,
    return_response: bool = False,
    default_error_message: str = "An unexpected error occurred",
    handled_exceptions: Tuple[Type[Exception], ...] = (Exception,),
):
    """
    Decorator to handle errors and log them appropriately.
    
    Args:
        log_errors: Whether to log errors
        return_response: If True, returns an ErrorResponse object instead of raising
        default_error_message: Default error message if none is provided
        handled_exceptions: Exceptions to catch and handle
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await func(*args, **kwargs)
            except handled_exceptions as e:
                return handle_exception(
                    e,
                    log_errors=log_errors,
                    return_response=return_response,
                    default_error_message=default_error_message
                )
            
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except handled_exceptions as e:
                return handle_exception(
                    e,
                    log_errors=log_errors,
                    return_response=return_response,
                    default_error_message=default_error_message
                )
                
        if asyncio.iscoroutinefunction(func):
            return cast(F, async_wrapper)
        return cast(F, sync_wrapper)
    return decorator

def handle_exception(
    exc: Exception,
    log_errors: bool = True,
    return_response: bool = False,
    default_error_message: str = "An unexpected error occurred",
) -> Any:
    """Handle an exception and return an appropriate response or raise it."""
    # Log the error if needed
    if log_errors:
        logger.error(
            f"Error: {str(exc)}\n"
            f"Type: {type(exc).__name__}\n"
            f"Traceback: {''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))}"
        )
    
    # Create error response
    error_code = getattr(exc, 'error_code', 'internal_error')
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    details: Dict[str, Any] = {}
    
    if isinstance(exc, HTTPException):
        status_code = exc.status_code
        error_message = str(exc.detail) if hasattr(exc, 'detail') else str(exc)
    elif isinstance(exc, DatabaseError):
        status_code = status.HTTP_400_BAD_REQUEST
        error_message = str(exc)
        details = getattr(exc, 'details', {})
    elif isinstance(exc, ValidationError):
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
        error_message = str(exc)
        if exc.field:
            details = {"field": exc.field}
    elif isinstance(exc, NotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
        error_message = str(exc)
    else:
        error_message = default_error_message
    
    error_response = ErrorResponse(
        error=error_message,
        details=details,
        error_code=error_code
    )
    
    if return_response:
        return error_response
    
    raise HTTPException(
        status_code=status_code,
        detail=error_response.dict()
    )

def setup_global_exception_handler() -> None:
    """Set up global exception handling for the application."""
    def exception_handler(loop: asyncio.AbstractEventLoop, context: Dict[str, Any]) -> None:
        # Log all unhandled exceptions
        exception = context.get('exception')
        if exception:
            logger.critical(
                f"Unhandled exception: {exception}\n"
                f"Message: {context.get('message', 'No message')}\n"
                f"Traceback: {''.join(traceback.format_exception(type(exception), exception, exception.__traceback__))}"
            )
        
        # Call the default exception handler if it exists
        current_handler = loop.get_exception_handler()
        if current_handler:
            current_handler(loop, context)
    
    # Set the exception handler
    loop = asyncio.get_event_loop()
    loop.set_exception_handler(exception_handler)

# Initialize global exception handling when module is imported
setup_global_exception_handler()
