"""
Event Queue for Discrete Event Simulation.

Priority queue that manages simulation events ordered by time.
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Callable
from uuid import UUID, uuid4
from enum import Enum
import heapq


class EventType(Enum):
    """Types of simulation events."""
    # Product events
    PRODUCT_ARRIVAL = "product_arrival"
    PRODUCT_COMPLETED = "product_completed"

    # Task events
    TASK_START = "task_start"
    TASK_COMPLETE = "task_complete"
    TASK_QUEUE = "task_queue"

    # Machine events
    MACHINE_IDLE = "machine_idle"
    MACHINE_BREAKDOWN = "machine_breakdown"
    MACHINE_RESTORE = "machine_restore"

    # Decision events
    MACHINE_SELECTION = "machine_selection"
    TASK_SELECTION = "task_selection"

    # Control events
    SIMULATION_END = "simulation_end"
    CHECKPOINT = "checkpoint"
    CUSTOM = "custom"


@dataclass(order=True)
class SimulationEvent:
    """
    A discrete event in the simulation.

    Events are ordered by time, with ties broken by priority and sequence.

    Attributes:
        time: When the event occurs (simulation time)
        priority: Lower priority is processed first (for same time)
        event_type: Type of event
        entity_id: ID of the entity involved
        data: Additional event data
        callback: Optional callback function
    """
    time: float
    priority: int = field(compare=True, default=0)
    sequence: int = field(compare=True, default=0)
    event_type: EventType = field(compare=False, default=EventType.CUSTOM)
    entity_id: Optional[UUID] = field(compare=False, default=None)
    data: dict = field(compare=False, default_factory=dict)
    callback: Optional[Callable] = field(compare=False, default=None, repr=False)
    event_id: UUID = field(compare=False, default_factory=uuid4)

    def __post_init__(self):
        """Validate event."""
        if self.time < 0:
            raise ValueError(f"Event time cannot be negative: {self.time}")

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "event_id": str(self.event_id),
            "time": self.time,
            "priority": self.priority,
            "event_type": self.event_type.value,
            "entity_id": str(self.entity_id) if self.entity_id else None,
            "data": self.data
        }


class EventQueue:
    """
    Priority queue for simulation events.

    Uses a heap to maintain events in time order.
    Supports scheduling, cancellation, and peeking.
    """

    def __init__(self):
        self._heap: List[SimulationEvent] = []
        self._sequence: int = 0
        self._cancelled: set = set()  # Set of cancelled event IDs
        self._event_count: int = 0

    def schedule(
        self,
        time: float,
        event_type: EventType,
        entity_id: Optional[UUID] = None,
        data: Optional[dict] = None,
        priority: int = 0,
        callback: Optional[Callable] = None
    ) -> SimulationEvent:
        """
        Schedule a new event.

        Args:
            time: When event should occur
            event_type: Type of event
            entity_id: Related entity ID
            data: Additional event data
            priority: Lower values processed first (for same time)
            callback: Function to call when event is processed

        Returns:
            Created SimulationEvent
        """
        self._sequence += 1
        event = SimulationEvent(
            time=time,
            priority=priority,
            sequence=self._sequence,
            event_type=event_type,
            entity_id=entity_id,
            data=data or {},
            callback=callback
        )
        heapq.heappush(self._heap, event)
        self._event_count += 1
        return event

    def pop(self) -> Optional[SimulationEvent]:
        """
        Get and remove the next event.

        Skips cancelled events.

        Returns:
            Next event or None if queue is empty
        """
        while self._heap:
            event = heapq.heappop(self._heap)
            if event.event_id not in self._cancelled:
                return event
            # Remove from cancelled set
            self._cancelled.discard(event.event_id)
        return None

    def peek(self) -> Optional[SimulationEvent]:
        """
        Look at the next event without removing it.

        Returns:
            Next event or None if queue is empty
        """
        while self._heap:
            if self._heap[0].event_id not in self._cancelled:
                return self._heap[0]
            # Remove cancelled event
            heapq.heappop(self._heap)
            self._cancelled.discard(self._heap[0].event_id if self._heap else None)
        return None

    def cancel(self, event_id: UUID) -> bool:
        """
        Cancel a scheduled event.

        Args:
            event_id: ID of event to cancel

        Returns:
            True if event was found and cancelled
        """
        # Add to cancelled set; actual removal happens lazily
        self._cancelled.add(event_id)
        return True

    def cancel_for_entity(self, entity_id: UUID) -> int:
        """
        Cancel all events for a specific entity.

        Args:
            entity_id: Entity whose events to cancel

        Returns:
            Number of events cancelled
        """
        cancelled_count = 0
        for event in self._heap:
            if event.entity_id == entity_id and event.event_id not in self._cancelled:
                self._cancelled.add(event.event_id)
                cancelled_count += 1
        return cancelled_count

    def cancel_by_type(self, event_type: EventType) -> int:
        """
        Cancel all events of a specific type.

        Args:
            event_type: Type of events to cancel

        Returns:
            Number of events cancelled
        """
        cancelled_count = 0
        for event in self._heap:
            if event.event_type == event_type and event.event_id not in self._cancelled:
                self._cancelled.add(event.event_id)
                cancelled_count += 1
        return cancelled_count

    def reschedule(self, event_id: UUID, new_time: float) -> Optional[SimulationEvent]:
        """
        Reschedule an event to a new time.

        Args:
            event_id: Event to reschedule
            new_time: New event time

        Returns:
            New event or None if original not found
        """
        # Find the event
        for event in self._heap:
            if event.event_id == event_id and event.event_id not in self._cancelled:
                # Cancel old event and create new one
                self.cancel(event_id)
                return self.schedule(
                    time=new_time,
                    event_type=event.event_type,
                    entity_id=event.entity_id,
                    data=event.data,
                    priority=event.priority,
                    callback=event.callback
                )
        return None

    def get_events_at_time(self, time: float) -> List[SimulationEvent]:
        """Get all events scheduled at a specific time."""
        return [
            e for e in self._heap
            if e.time == time and e.event_id not in self._cancelled
        ]

    def get_events_before(self, time: float) -> List[SimulationEvent]:
        """Get all events scheduled before a specific time."""
        return [
            e for e in self._heap
            if e.time < time and e.event_id not in self._cancelled
        ]

    def get_next_event_time(self) -> Optional[float]:
        """Get time of next event."""
        event = self.peek()
        return event.time if event else None

    def clear(self) -> None:
        """Clear all events."""
        self._heap.clear()
        self._cancelled.clear()
        self._sequence = 0

    def is_empty(self) -> bool:
        """Check if queue has no pending events."""
        # Account for cancelled events
        active_count = sum(
            1 for e in self._heap
            if e.event_id not in self._cancelled
        )
        return active_count == 0

    def __len__(self) -> int:
        """Get number of pending events (excluding cancelled)."""
        return sum(
            1 for e in self._heap
            if e.event_id not in self._cancelled
        )

    @property
    def pending_count(self) -> int:
        """Get count of pending events."""
        return len(self)

    @property
    def total_scheduled(self) -> int:
        """Get total events ever scheduled."""
        return self._event_count

    def to_list(self) -> List[dict]:
        """Convert pending events to list of dictionaries."""
        events = [
            e for e in sorted(self._heap)
            if e.event_id not in self._cancelled
        ]
        return [e.to_dict() for e in events]
