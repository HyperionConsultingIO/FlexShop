"""
Event system for discrete event simulation.

Defines event types, event data structures, and the event queue
for managing simulation events in chronological order.
"""

import heapq
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Optional
import itertools


class EventType(Enum):
    """
    Types of events that can occur in the simulation.

    Events are processed in order of time, with priority for ties.
    """
    # Product lifecycle events
    PRODUCT_ARRIVAL = auto()       # Product enters the system
    PRODUCT_DEPARTURE = auto()     # Product leaves (completed)
    PRODUCT_ENTERS_QUEUE = auto()  # Product joins machine queue

    # Task lifecycle events
    TASK_START = auto()            # Task begins processing
    TASK_COMPLETE = auto()         # Task finishes processing
    TASK_ASSIGNED = auto()         # Task assigned to machine

    # Machine events
    MACHINE_IDLE = auto()          # Machine becomes idle
    MACHINE_BREAKDOWN = auto()     # Machine fails
    MACHINE_REPAIR = auto()        # Machine repaired

    # Learning events
    LEARNING_UPDATE = auto()       # Trigger learning update
    GENERATION_COMPLETE = auto()   # Genetic generation finished

    # Simulation control
    SIMULATION_START = auto()      # Simulation begins
    SIMULATION_END = auto()        # Simulation ends
    CHECKPOINT = auto()            # Save checkpoint
    BATCH_ARRIVAL = auto()         # Batch of products arrive


# Event priority (lower = higher priority, processed first)
EVENT_PRIORITY = {
    EventType.SIMULATION_END: 0,
    EventType.TASK_COMPLETE: 1,
    EventType.MACHINE_REPAIR: 2,
    EventType.PRODUCT_DEPARTURE: 3,
    EventType.MACHINE_IDLE: 4,
    EventType.LEARNING_UPDATE: 5,
    EventType.TASK_START: 6,
    EventType.TASK_ASSIGNED: 7,
    EventType.PRODUCT_ENTERS_QUEUE: 8,
    EventType.PRODUCT_ARRIVAL: 9,
    EventType.BATCH_ARRIVAL: 10,
    EventType.MACHINE_BREAKDOWN: 11,
    EventType.GENERATION_COMPLETE: 12,
    EventType.CHECKPOINT: 13,
    EventType.SIMULATION_START: 14,
}


@dataclass(order=False)
class Event:
    """
    A simulation event.

    Events are ordered by (time, priority, sequence) for processing.

    Attributes:
        time: When the event occurs
        event_type: Type of event
        entity_id: ID of the entity involved (product, machine, task)
        data: Additional event data
        sequence: Insertion order for tie-breaking
    """
    time: float
    event_type: EventType
    entity_id: Optional[int] = None
    data: dict[str, Any] = field(default_factory=dict)
    sequence: int = field(default=0, compare=False)

    def __lt__(self, other: "Event") -> bool:
        """Compare events for priority queue ordering."""
        if self.time != other.time:
            return self.time < other.time
        # Same time: use event priority
        self_priority = EVENT_PRIORITY.get(self.event_type, 99)
        other_priority = EVENT_PRIORITY.get(other.event_type, 99)
        if self_priority != other_priority:
            return self_priority < other_priority
        # Same priority: use insertion order
        return self.sequence < other.sequence

    def __le__(self, other: "Event") -> bool:
        return self == other or self < other

    def __gt__(self, other: "Event") -> bool:
        return not self <= other

    def __ge__(self, other: "Event") -> bool:
        return not self < other

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "time": self.time,
            "event_type": self.event_type.name,
            "entity_id": self.entity_id,
            "data": self.data
        }

    @classmethod
    def from_dict(cls, data: dict, sequence: int = 0) -> "Event":
        """Create from dictionary."""
        return cls(
            time=data["time"],
            event_type=EventType[data["event_type"]],
            entity_id=data.get("entity_id"),
            data=data.get("data", {}),
            sequence=sequence
        )


class EventQueue:
    """
    Priority queue for simulation events.

    Maintains events in chronological order with priority-based
    tie-breaking for events at the same time.

    Uses a heap for O(log n) insert and O(log n) pop operations.
    """

    def __init__(self):
        """Initialize empty event queue."""
        self._heap: list[Event] = []
        self._counter = itertools.count()  # For unique sequence numbers
        self._event_count = 0

    def push(self, event: Event) -> None:
        """
        Add an event to the queue.

        Args:
            event: Event to add
        """
        event.sequence = next(self._counter)
        heapq.heappush(self._heap, event)
        self._event_count += 1

    def pop(self) -> Event:
        """
        Remove and return the next event.

        Returns:
            The event with earliest time (or highest priority at same time)

        Raises:
            IndexError: If queue is empty
        """
        if not self._heap:
            raise IndexError("Event queue is empty")
        return heapq.heappop(self._heap)

    def peek(self) -> Optional[Event]:
        """
        Look at the next event without removing it.

        Returns:
            Next event, or None if queue is empty
        """
        return self._heap[0] if self._heap else None

    def is_empty(self) -> bool:
        """Check if queue is empty."""
        return len(self._heap) == 0

    def __len__(self) -> int:
        """Number of events in queue."""
        return len(self._heap)

    def __bool__(self) -> bool:
        """True if queue has events."""
        return len(self._heap) > 0

    @property
    def next_event_time(self) -> Optional[float]:
        """Time of next event, or None if empty."""
        return self._heap[0].time if self._heap else None

    @property
    def total_events_processed(self) -> int:
        """Total number of events ever added."""
        return self._event_count

    def clear(self) -> None:
        """Remove all events from queue."""
        self._heap.clear()

    def remove_events_for_entity(self, entity_id: int) -> int:
        """
        Remove all events for a specific entity.

        This is expensive O(n) operation, use sparingly.

        Args:
            entity_id: ID of entity whose events to remove

        Returns:
            Number of events removed
        """
        original_len = len(self._heap)
        self._heap = [e for e in self._heap if e.entity_id != entity_id]
        heapq.heapify(self._heap)
        return original_len - len(self._heap)

    def remove_events_of_type(
        self,
        event_type: EventType,
        entity_id: Optional[int] = None
    ) -> int:
        """
        Remove all events of a specific type.

        Args:
            event_type: Type of events to remove
            entity_id: If provided, only remove for this entity

        Returns:
            Number of events removed
        """
        original_len = len(self._heap)

        if entity_id is not None:
            self._heap = [
                e for e in self._heap
                if not (e.event_type == event_type and e.entity_id == entity_id)
            ]
        else:
            self._heap = [e for e in self._heap if e.event_type != event_type]

        heapq.heapify(self._heap)
        return original_len - len(self._heap)

    def get_events_in_range(
        self,
        start_time: float,
        end_time: float
    ) -> list[Event]:
        """
        Get all events within a time range (without removing).

        Args:
            start_time: Range start (inclusive)
            end_time: Range end (inclusive)

        Returns:
            List of events in range, sorted by time
        """
        events = [
            e for e in self._heap
            if start_time <= e.time <= end_time
        ]
        return sorted(events)

    def reschedule_event(
        self,
        entity_id: int,
        event_type: EventType,
        new_time: float
    ) -> bool:
        """
        Reschedule an event to a new time.

        Finds first matching event and updates its time.

        Args:
            entity_id: Entity ID
            event_type: Event type
            new_time: New event time

        Returns:
            True if event was found and rescheduled
        """
        for i, event in enumerate(self._heap):
            if event.entity_id == entity_id and event.event_type == event_type:
                # Create new event with updated time
                new_event = Event(
                    time=new_time,
                    event_type=event.event_type,
                    entity_id=event.entity_id,
                    data=event.data,
                    sequence=next(self._counter)
                )
                # Remove old and add new
                self._heap[i] = self._heap[-1]
                self._heap.pop()
                heapq.heapify(self._heap)
                heapq.heappush(self._heap, new_event)
                return True
        return False

    def to_list(self) -> list[dict]:
        """Convert queue to list of event dicts."""
        return sorted([e.to_dict() for e in self._heap], key=lambda x: x["time"])


def create_product_arrival_event(
    time: float,
    product_id: int,
    job_id: int
) -> Event:
    """Create a product arrival event."""
    return Event(
        time=time,
        event_type=EventType.PRODUCT_ARRIVAL,
        entity_id=product_id,
        data={"job_id": job_id}
    )


def create_task_complete_event(
    time: float,
    task_id: int,
    machine_id: int,
    product_id: int
) -> Event:
    """Create a task completion event."""
    return Event(
        time=time,
        event_type=EventType.TASK_COMPLETE,
        entity_id=task_id,
        data={"machine_id": machine_id, "product_id": product_id}
    )


def create_machine_breakdown_event(
    time: float,
    machine_id: int,
    repair_time: float
) -> Event:
    """Create a machine breakdown event."""
    return Event(
        time=time,
        event_type=EventType.MACHINE_BREAKDOWN,
        entity_id=machine_id,
        data={"repair_time": repair_time}
    )


def create_machine_repair_event(
    time: float,
    machine_id: int
) -> Event:
    """Create a machine repair event."""
    return Event(
        time=time,
        event_type=EventType.MACHINE_REPAIR,
        entity_id=machine_id
    )
