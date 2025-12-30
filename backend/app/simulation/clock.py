"""
Simulation clock for discrete event simulation.

Manages simulation time progression and provides utilities
for time-based calculations.
"""

from dataclasses import dataclass, field
from typing import Optional
import time as real_time


@dataclass
class SimulationClock:
    """
    Manages simulation time.

    Supports both fast (as-fast-as-possible) and real-time modes.
    In real-time mode, simulation time progresses at a configurable
    speed relative to wall clock time.

    Attributes:
        current_time: Current simulation time
        start_time: When simulation started
        end_time: When simulation ended
        speed_factor: How fast simulation runs vs real time (1.0 = real time)
        is_real_time: Whether to synchronize with wall clock
    """
    current_time: float = 0.0
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    speed_factor: float = 1.0
    is_real_time: bool = False

    # Internal tracking
    _wall_start: Optional[float] = field(default=None, repr=False)
    _pause_start: Optional[float] = field(default=None, repr=False)
    _total_pause_time: float = field(default=0.0, repr=False)
    _is_paused: bool = field(default=False, repr=False)

    def reset(self) -> None:
        """Reset clock to initial state."""
        self.current_time = 0.0
        self.start_time = None
        self.end_time = None
        self._wall_start = None
        self._pause_start = None
        self._total_pause_time = 0.0
        self._is_paused = False

    def start(self) -> None:
        """Start the simulation clock."""
        self.start_time = self.current_time
        self._wall_start = real_time.time()
        self._is_paused = False

    def stop(self) -> None:
        """Stop the simulation clock."""
        self.end_time = self.current_time

    def pause(self) -> None:
        """Pause the clock (for real-time mode)."""
        if not self._is_paused:
            self._pause_start = real_time.time()
            self._is_paused = True

    def resume(self) -> None:
        """Resume the clock after pause."""
        if self._is_paused and self._pause_start is not None:
            self._total_pause_time += real_time.time() - self._pause_start
            self._pause_start = None
            self._is_paused = False

    @property
    def is_paused(self) -> bool:
        """Check if clock is paused."""
        return self._is_paused

    def advance_to(self, new_time: float) -> None:
        """
        Advance clock to a specific time.

        Args:
            new_time: Target simulation time

        Raises:
            ValueError: If new_time is before current_time
        """
        if new_time < self.current_time:
            raise ValueError(
                f"Cannot move time backwards: {new_time} < {self.current_time}"
            )
        self.current_time = new_time

    def advance_by(self, delta: float) -> None:
        """
        Advance clock by a duration.

        Args:
            delta: Time to add (must be non-negative)

        Raises:
            ValueError: If delta is negative
        """
        if delta < 0:
            raise ValueError(f"Cannot advance by negative amount: {delta}")
        self.current_time += delta

    def get_elapsed_simulation_time(self) -> float:
        """Get time elapsed since simulation start."""
        if self.start_time is None:
            return 0.0
        return self.current_time - self.start_time

    def get_elapsed_wall_time(self) -> float:
        """Get real wall clock time elapsed."""
        if self._wall_start is None:
            return 0.0
        total = real_time.time() - self._wall_start - self._total_pause_time
        if self._is_paused and self._pause_start is not None:
            total -= real_time.time() - self._pause_start
        return max(0.0, total)

    def get_simulation_speed(self) -> float:
        """
        Calculate actual simulation speed.

        Returns:
            Ratio of simulation time to wall time
        """
        wall_time = self.get_elapsed_wall_time()
        if wall_time <= 0:
            return 0.0
        return self.get_elapsed_simulation_time() / wall_time

    async def wait_for_real_time(self, target_time: float) -> None:
        """
        Wait until target simulation time in real-time mode.

        In real-time mode, this introduces delay to match simulation
        time to wall clock time (adjusted by speed_factor).

        Args:
            target_time: Target simulation time to wait for
        """
        if not self.is_real_time or self._wall_start is None:
            return

        import asyncio

        # Calculate expected wall time for target
        simulation_elapsed = target_time - (self.start_time or 0.0)
        expected_wall_elapsed = simulation_elapsed / self.speed_factor

        # Calculate actual wall time elapsed
        actual_wall_elapsed = self.get_elapsed_wall_time()

        # Wait if we're ahead
        if expected_wall_elapsed > actual_wall_elapsed:
            delay = expected_wall_elapsed - actual_wall_elapsed
            await asyncio.sleep(delay)

    def format_time(self, time_value: Optional[float] = None) -> str:
        """
        Format a time value for display.

        Args:
            time_value: Time to format (default: current_time)

        Returns:
            Formatted time string
        """
        if time_value is None:
            time_value = self.current_time

        # Format as HH:MM:SS.ss for times under 24 hours
        if time_value < 86400:
            hours = int(time_value // 3600)
            minutes = int((time_value % 3600) // 60)
            seconds = time_value % 60
            return f"{hours:02d}:{minutes:02d}:{seconds:05.2f}"

        # For longer times, show days
        days = int(time_value // 86400)
        remainder = time_value % 86400
        hours = int(remainder // 3600)
        minutes = int((remainder % 3600) // 60)
        return f"{days}d {hours:02d}:{minutes:02d}"

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "current_time": self.current_time,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "speed_factor": self.speed_factor,
            "is_real_time": self.is_real_time,
            "elapsed_simulation": self.get_elapsed_simulation_time(),
            "elapsed_wall": self.get_elapsed_wall_time(),
            "is_paused": self._is_paused
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SimulationClock":
        """Create from dictionary."""
        return cls(
            current_time=data.get("current_time", 0.0),
            start_time=data.get("start_time"),
            end_time=data.get("end_time"),
            speed_factor=data.get("speed_factor", 1.0),
            is_real_time=data.get("is_real_time", False)
        )


class TimeUtils:
    """Utility functions for time calculations."""

    @staticmethod
    def time_to_minutes(time_value: float) -> float:
        """Convert time units to minutes."""
        return time_value / 60.0

    @staticmethod
    def minutes_to_time(minutes: float) -> float:
        """Convert minutes to time units."""
        return minutes * 60.0

    @staticmethod
    def time_to_hours(time_value: float) -> float:
        """Convert time units to hours."""
        return time_value / 3600.0

    @staticmethod
    def hours_to_time(hours: float) -> float:
        """Convert hours to time units."""
        return hours * 3600.0

    @staticmethod
    def calculate_due_date(
        arrival_time: float,
        total_processing_time: float,
        tightness_factor: float = 1.5
    ) -> float:
        """
        Calculate a due date for a product.

        Args:
            arrival_time: When product arrives
            total_processing_time: Sum of all task processing times
            tightness_factor: Multiplier for slack time (1.0 = tight, 2.0 = loose)

        Returns:
            Due date time
        """
        return arrival_time + total_processing_time * tightness_factor

    @staticmethod
    def calculate_tardiness(
        completion_time: float,
        due_date: Optional[float]
    ) -> float:
        """
        Calculate tardiness.

        Args:
            completion_time: When product completed
            due_date: Target completion time

        Returns:
            Tardiness (0 if on time or no due date)
        """
        if due_date is None:
            return 0.0
        return max(0.0, completion_time - due_date)

    @staticmethod
    def calculate_lateness(
        completion_time: float,
        due_date: Optional[float]
    ) -> float:
        """
        Calculate lateness (can be negative if early).

        Args:
            completion_time: When product completed
            due_date: Target completion time

        Returns:
            Lateness (negative if early)
        """
        if due_date is None:
            return 0.0
        return completion_time - due_date
