"""
Reusable RAII-style timer for measuring and logging the duration of a code block.
Extracted into its own package for reuse across projects.
"""

import time
import logging


class BlockTimer:
    """RAII timer that measures and logs execution time of a code block."""

    def __init__(self, block_name: str, logger: logging.Logger):
        """
        Initialize the timer with a name for the code block being timed.

        Args:
            block_name: Name to identify this timed block in logs.
            logger: Logger instance to use for output.
        """
        self.block_name = block_name
        self.logger = logger
        self._start_time_ns: int | None = None

    def __enter__(self):
        """Start timing when entering the context."""
        self._start_time_ns = time.perf_counter_ns()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Log the elapsed time when exiting the context."""
        if self._start_time_ns is None:
            return

        end_time = time.perf_counter_ns()
        duration_ms = (end_time - self._start_time_ns) / 1_000_000  # ns → ms
        self.logger.info("%s took %.2f ms to execute", self.block_name, duration_ms)

