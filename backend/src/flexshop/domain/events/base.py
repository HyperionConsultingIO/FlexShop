"""
Base Domain Event - Foundation for all domain events.

Domain events represent significant occurrences in the business domain
that other parts of the system may need to react to.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Type
from uuid import UUID, uuid4
from abc import ABC


@dataclass
class DomainEvent(ABC):
    """
    Base class for all domain events.

    Domain events are immutable records of something that happened
    in the domain. They carry all information needed for subscribers
    to understand what occurred.

    Attributes:
        event_id: Unique identifier for this event
        timestamp: When the event was created (wall clock)
        simulation_time: Simulation time when event occurred
        aggregate_id: ID of the aggregate root that raised the event
    """
    event_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    simulation_time: float = 0.0
    aggregate_id: Optional[UUID] = None

    @property
    def event_type(self) -> str:
        """Get the event type name."""
        return self.__class__.__name__

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for serialization."""
        result = {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "simulation_time": self.simulation_time,
            "aggregate_id": str(self.aggregate_id) if self.aggregate_id else None
        }

        # Add all other fields from dataclass
        for field_name in self.__dataclass_fields__:
            if field_name not in result:
                value = getattr(self, field_name)
                if isinstance(value, UUID):
                    result[field_name] = str(value)
                elif hasattr(value, 'to_dict'):
                    result[field_name] = value.to_dict()
                else:
                    result[field_name] = value

        return result


# Type for event handlers
EventHandler = Callable[[DomainEvent], None]


class EventPublisher:
    """
    Simple in-memory event publisher.

    Manages subscriptions and publishes events to registered handlers.
    Supports both synchronous and async handlers.
    """

    def __init__(self):
        self._handlers: Dict[Type[DomainEvent], List[EventHandler]] = {}
        self._global_handlers: List[EventHandler] = []
        self._event_store: List[DomainEvent] = []
        self._store_events: bool = True

    def subscribe(
        self,
        event_type: Type[DomainEvent],
        handler: EventHandler
    ) -> None:
        """
        Subscribe a handler to an event type.

        Args:
            event_type: Type of event to subscribe to
            handler: Callable that handles the event
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        """
        Subscribe a handler to all events.

        Args:
            handler: Callable that handles any event
        """
        self._global_handlers.append(handler)

    def unsubscribe(
        self,
        event_type: Type[DomainEvent],
        handler: EventHandler
    ) -> None:
        """
        Unsubscribe a handler from an event type.

        Args:
            event_type: Type of event to unsubscribe from
            handler: Handler to remove
        """
        if event_type in self._handlers:
            try:
                self._handlers[event_type].remove(handler)
            except ValueError:
                pass

    def publish(self, event: DomainEvent) -> None:
        """
        Publish an event to all subscribed handlers.

        Args:
            event: Event to publish
        """
        # Store event if enabled
        if self._store_events:
            self._event_store.append(event)

        # Call type-specific handlers
        event_type = type(event)
        if event_type in self._handlers:
            for handler in self._handlers[event_type]:
                try:
                    handler(event)
                except Exception as e:
                    # Log but don't raise to allow other handlers to run
                    print(f"Error in event handler: {e}")

        # Call parent class handlers (for inheritance)
        for parent_type in event_type.__mro__:
            if parent_type != event_type and parent_type in self._handlers:
                for handler in self._handlers[parent_type]:
                    try:
                        handler(event)
                    except Exception as e:
                        print(f"Error in event handler: {e}")

        # Call global handlers
        for handler in self._global_handlers:
            try:
                handler(event)
            except Exception as e:
                print(f"Error in global event handler: {e}")

    def get_events(
        self,
        event_type: Optional[Type[DomainEvent]] = None,
        since: Optional[float] = None,
        until: Optional[float] = None,
        limit: Optional[int] = None
    ) -> List[DomainEvent]:
        """
        Get stored events matching criteria.

        Args:
            event_type: Filter by event type (optional)
            since: Filter events after this simulation time
            until: Filter events before this simulation time
            limit: Maximum number of events to return

        Returns:
            List of matching events
        """
        events = self._event_store

        if event_type:
            events = [e for e in events if isinstance(e, event_type)]

        if since is not None:
            events = [e for e in events if e.simulation_time >= since]

        if until is not None:
            events = [e for e in events if e.simulation_time <= until]

        if limit:
            events = events[-limit:]

        return events

    def clear_events(self) -> None:
        """Clear stored events."""
        self._event_store.clear()

    def enable_storage(self, enabled: bool = True) -> None:
        """Enable or disable event storage."""
        self._store_events = enabled


# Global event publisher instance
_event_publisher: Optional[EventPublisher] = None


def get_event_publisher() -> EventPublisher:
    """Get the global event publisher instance."""
    global _event_publisher
    if _event_publisher is None:
        _event_publisher = EventPublisher()
    return _event_publisher


def publish_event(event: DomainEvent) -> None:
    """Publish an event using the global publisher."""
    get_event_publisher().publish(event)
