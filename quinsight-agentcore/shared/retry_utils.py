"""
Centralized Retry and Circuit Breaker Utility

This module provides a unified retry mechanism with circuit breaker pattern for all
components in the system. It ensures consistent retry behavior, exponential backoff,
and prevents cascading failures through circuit breaker implementation.

Features:
- Configurable retry logic with exponential backoff
- Circuit breaker pattern to prevent cascading failures
- Timeout handling for long-running operations
- Comprehensive logging and metrics
- Thread-safe implementation

Usage:
    from shared.retry_utils import retry_with_backoff, CircuitBreaker
    
    # Simple retry
    @retry_with_backoff(max_retries=3, initial_delay=1.0)
    def my_function():
        # Your code here
        pass
    
    # With circuit breaker
    circuit_breaker = CircuitBreaker(name="my_service", failure_threshold=5, timeout=60)
    
    @circuit_breaker.call
    @retry_with_backoff(max_retries=3)
    def protected_function():
        # Your code here
        pass
"""

import time
import logging
import functools
from typing import Callable, Optional, Type, Tuple, Any
from enum import Enum
from datetime import datetime, timedelta
import threading

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open"""
    pass


class CircuitBreaker:
    """
    Circuit breaker pattern implementation to prevent cascading failures.
    
    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, reject all requests immediately
    - HALF_OPEN: Testing phase, allow limited requests to test recovery
    
    Args:
        name: Identifier for this circuit breaker
        failure_threshold: Number of failures before opening circuit
        timeout: Seconds to wait before attempting recovery (moving to HALF_OPEN)
        success_threshold: Number of successes in HALF_OPEN to close circuit
    """
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        timeout: int = 60,
        success_threshold: int = 2
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.success_threshold = success_threshold
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        
        # Thread safety
        self._lock = threading.Lock()
        
        logger.info(
            "CircuitBreaker initialized: name=%s, failure_threshold=%d, timeout=%d, success_threshold=%d",
            name, failure_threshold, timeout, success_threshold
        )
    
    def call(self, func: Callable) -> Callable:
        """
        Decorator to protect a function with circuit breaker.
        
        Usage:
            circuit_breaker = CircuitBreaker(name="my_service")
            
            @circuit_breaker.call
            def my_function():
                # Your code here
                pass
        """
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return self._call_with_circuit_breaker(func, *args, **kwargs)
        return wrapper
    
    def _call_with_circuit_breaker(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        with self._lock:
            # Check if we should transition from OPEN to HALF_OPEN
            if self.state == CircuitState.OPEN:
                if self._should_attempt_reset():
                    logger.info("CircuitBreaker %s: Transitioning to HALF_OPEN state", self.name)
                    self.state = CircuitState.HALF_OPEN
                    self.success_count = 0
                else:
                    logger.warning("CircuitBreaker %s: Circuit is OPEN, rejecting request", self.name)
                    raise CircuitBreakerError(
                        f"Circuit breaker '{self.name}' is OPEN. Service is temporarily unavailable."
                    )
        
        # Execute the function
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt recovery"""
        if self.last_failure_time is None:
            return True
        return datetime.now() - self.last_failure_time > timedelta(seconds=self.timeout)
    
    def _on_success(self):
        """Handle successful execution"""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                logger.info(
                    "CircuitBreaker %s: Success in HALF_OPEN state (%d/%d)",
                    self.name, self.success_count, self.success_threshold
                )
                
                if self.success_count >= self.success_threshold:
                    logger.info("CircuitBreaker %s: Transitioning to CLOSED state", self.name)
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.success_count = 0
            elif self.state == CircuitState.CLOSED:
                # Reset failure count on success
                self.failure_count = 0
    
    def _on_failure(self):
        """Handle failed execution"""
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            
            logger.warning(
                "CircuitBreaker %s: Failure recorded (%d/%d) in state %s",
                self.name, self.failure_count, self.failure_threshold, self.state.value
            )
            
            if self.state == CircuitState.HALF_OPEN:
                # Any failure in HALF_OPEN immediately opens circuit
                logger.warning("CircuitBreaker %s: Failure in HALF_OPEN, opening circuit", self.name)
                self.state = CircuitState.OPEN
                self.success_count = 0
            elif self.state == CircuitState.CLOSED:
                if self.failure_count >= self.failure_threshold:
                    logger.warning(
                        "CircuitBreaker %s: Failure threshold reached, opening circuit",
                        self.name
                    )
                    self.state = CircuitState.OPEN
    
    def get_state(self) -> CircuitState:
        """Get current circuit breaker state"""
        with self._lock:
            return self.state
    
    def reset(self):
        """Manually reset circuit breaker to CLOSED state"""
        with self._lock:
            logger.info("CircuitBreaker %s: Manual reset to CLOSED state", self.name)
            self.state = CircuitState.CLOSED
            self.failure_count = 0
            self.success_count = 0
            self.last_failure_time = None


def retry_with_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[Exception, int], None]] = None
) -> Callable:
    """
    Decorator to retry a function with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        initial_delay: Initial delay in seconds (default: 1.0)
        max_delay: Maximum delay in seconds (default: 60.0)
        backoff_factor: Multiplier for delay on each retry (default: 2.0)
        exceptions: Tuple of exception types to retry on (default: all exceptions)
        on_retry: Optional callback function called on each retry: (exception, attempt_number)
    
    Returns:
        Decorated function with retry logic
    
    Example:
        @retry_with_backoff(max_retries=3, initial_delay=1.0, backoff_factor=2.0)
        def my_function():
            # Your code here that might fail
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries + 1):  # +1 for initial attempt
                try:
                    # Log attempt
                    if attempt > 0:
                        logger.info(
                            "Retry attempt %d/%d for %s (delay: %.2fs)",
                            attempt, max_retries, func.__name__, delay
                        )
                    
                    # Execute function
                    result = func(*args, **kwargs)
                    
                    # Log success if this was a retry
                    if attempt > 0:
                        logger.info(
                            "Retry successful for %s after %d attempts",
                            func.__name__, attempt
                        )
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    
                    # Check if this is the last attempt
                    if attempt >= max_retries:
                        logger.error(
                            "All retry attempts exhausted for %s after %d attempts. Last error: %s",
                            func.__name__, max_retries, str(e)
                        )
                        raise
                    
                    # Log retry
                    logger.warning(
                        "Attempt %d/%d failed for %s: %s. Retrying in %.2fs...",
                        attempt + 1, max_retries + 1, func.__name__, str(e), delay
                    )
                    
                    # Call retry callback if provided
                    if on_retry:
                        try:
                            on_retry(e, attempt + 1)
                        except Exception as callback_error:
                            logger.warning(
                                "Retry callback failed: %s",
                                str(callback_error)
                            )
                    
                    # Sleep before retry
                    time.sleep(delay)
                    
                    # Calculate next delay with exponential backoff
                    delay = min(delay * backoff_factor, max_delay)
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
                
        return wrapper
    return decorator


def retry_async_with_backoff(
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[Exception, int], None]] = None
) -> Callable:
    """
    Decorator to retry an async function with exponential backoff.
    
    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        initial_delay: Initial delay in seconds (default: 1.0)
        max_delay: Maximum delay in seconds (default: 60.0)
        backoff_factor: Multiplier for delay on each retry (default: 2.0)
        exceptions: Tuple of exception types to retry on (default: all exceptions)
        on_retry: Optional callback function called on each retry: (exception, attempt_number)
    
    Returns:
        Decorated async function with retry logic
    
    Example:
        @retry_async_with_backoff(max_retries=3, initial_delay=1.0)
        async def my_async_function():
            # Your async code here that might fail
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            import asyncio
            
            delay = initial_delay
            last_exception = None
            
            for attempt in range(max_retries + 1):  # +1 for initial attempt
                try:
                    # Log attempt
                    if attempt > 0:
                        logger.info(
                            "Async retry attempt %d/%d for %s (delay: %.2fs)",
                            attempt, max_retries, func.__name__, delay
                        )
                    
                    # Execute async function
                    result = await func(*args, **kwargs)
                    
                    # Log success if this was a retry
                    if attempt > 0:
                        logger.info(
                            "Async retry successful for %s after %d attempts",
                            func.__name__, attempt
                        )
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    
                    # Check if this is the last attempt
                    if attempt >= max_retries:
                        logger.error(
                            "All async retry attempts exhausted for %s after %d attempts. Last error: %s",
                            func.__name__, max_retries, str(e)
                        )
                        raise
                    
                    # Log retry
                    logger.warning(
                        "Async attempt %d/%d failed for %s: %s. Retrying in %.2fs...",
                        attempt + 1, max_retries + 1, func.__name__, str(e), delay
                    )
                    
                    # Call retry callback if provided
                    if on_retry:
                        try:
                            on_retry(e, attempt + 1)
                        except Exception as callback_error:
                            logger.warning(
                                "Async retry callback failed: %s",
                                str(callback_error)
                            )
                    
                    # Sleep before retry (async)
                    await asyncio.sleep(delay)
                    
                    # Calculate next delay with exponential backoff
                    delay = min(delay * backoff_factor, max_delay)
            
            # This should never be reached, but just in case
            if last_exception:
                raise last_exception
                
        return wrapper
    return decorator


# Global circuit breakers for common services
_circuit_breakers = {}
_circuit_breakers_lock = threading.Lock()


def get_circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    timeout: int = 60,
    success_threshold: int = 2
) -> CircuitBreaker:
    """
    Get or create a circuit breaker instance.
    
    This function maintains a global registry of circuit breakers to ensure
    the same service uses the same circuit breaker instance across the application.
    
    Args:
        name: Identifier for the circuit breaker (e.g., "redshift", "lambda_faq")
        failure_threshold: Number of failures before opening circuit
        timeout: Seconds to wait before attempting recovery
        success_threshold: Number of successes needed to close circuit
    
    Returns:
        CircuitBreaker instance
    """
    with _circuit_breakers_lock:
        if name not in _circuit_breakers:
            _circuit_breakers[name] = CircuitBreaker(
                name=name,
                failure_threshold=failure_threshold,
                timeout=timeout,
                success_threshold=success_threshold
            )
            logger.info("Created new circuit breaker: %s", name)
        return _circuit_breakers[name]


class TimeoutError(Exception):
    """Raised when an operation times out"""
    pass


def with_timeout(timeout_seconds: float) -> Callable:
    """
    Decorator to add timeout to a function execution.
    
    Uses threading to implement timeout. If the function doesn't complete
    within the specified time, TimeoutError is raised.
    
    Args:
        timeout_seconds: Maximum execution time in seconds
    
    Returns:
        Decorated function with timeout
    
    Example:
        @with_timeout(timeout_seconds=30)
        def long_running_function():
            # Your code here
            pass
    
    Note:
        This uses threading and may not work perfectly with all async code.
        For async functions, use asyncio.wait_for() instead.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError(f"Function '{func.__name__}' timed out after {timeout_seconds} seconds")
            
            # Set the timeout handler
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(int(timeout_seconds))
            
            try:
                result = func(*args, **kwargs)
                signal.alarm(0)  # Cancel the alarm
                return result
            finally:
                signal.alarm(0)  # Ensure alarm is cancelled
                signal.signal(signal.SIGALRM, old_handler)  # Restore old handler
        
        return wrapper
    return decorator


def with_timeout_async(timeout_seconds: float) -> Callable:
    """
    Decorator to add timeout to an async function execution.
    
    Uses asyncio.wait_for() to implement timeout. If the function doesn't complete
    within the specified time, asyncio.TimeoutError is raised.
    
    Args:
        timeout_seconds: Maximum execution time in seconds
    
    Returns:
        Decorated async function with timeout
    
    Example:
        @with_timeout_async(timeout_seconds=30)
        async def long_running_async_function():
            # Your async code here
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            import asyncio
            
            try:
                result = await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=timeout_seconds
                )
                return result
            except asyncio.TimeoutError:
                raise TimeoutError(
                    f"Async function '{func.__name__}' timed out after {timeout_seconds} seconds"
                )
        
        return wrapper
    return decorator

