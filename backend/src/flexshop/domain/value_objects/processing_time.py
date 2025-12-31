"""
ProcessingTime Value Object - Represents task processing duration.

Encapsulates processing time with optional variance for stochastic simulations.
"""

from dataclasses import dataclass
from typing import Optional
import random
import math


@dataclass(frozen=True)
class ProcessingTime:
    """
    Immutable value object representing a processing duration.

    Supports both deterministic and stochastic processing times
    with various probability distributions.

    Attributes:
        base_time: Expected/base processing time
        variance: Variance for stochastic times (optional)
        min_time: Minimum possible time (optional)
        max_time: Maximum possible time (optional)
        distribution: Type of distribution ('normal', 'uniform', 'exponential')
    """
    base_time: float
    variance: float = 0.0
    min_time: Optional[float] = None
    max_time: Optional[float] = None
    distribution: str = "deterministic"

    def __post_init__(self):
        """Validate processing time parameters."""
        if self.base_time < 0:
            raise ValueError("Processing time cannot be negative")
        if self.variance < 0:
            raise ValueError("Variance cannot be negative")

    @classmethod
    def deterministic(cls, time: float) -> "ProcessingTime":
        """Create a deterministic (fixed) processing time."""
        return cls(base_time=time)

    @classmethod
    def normal(
        cls,
        mean: float,
        std_dev: float,
        min_time: Optional[float] = None
    ) -> "ProcessingTime":
        """
        Create normally distributed processing time.

        Args:
            mean: Mean processing time
            std_dev: Standard deviation
            min_time: Minimum (default: 0)
        """
        return cls(
            base_time=mean,
            variance=std_dev ** 2,
            min_time=min_time or 0.0,
            distribution="normal"
        )

    @classmethod
    def uniform(cls, min_time: float, max_time: float) -> "ProcessingTime":
        """
        Create uniformly distributed processing time.

        Args:
            min_time: Minimum time
            max_time: Maximum time
        """
        mean = (min_time + max_time) / 2
        variance = ((max_time - min_time) ** 2) / 12

        return cls(
            base_time=mean,
            variance=variance,
            min_time=min_time,
            max_time=max_time,
            distribution="uniform"
        )

    @classmethod
    def exponential(cls, mean: float) -> "ProcessingTime":
        """
        Create exponentially distributed processing time.

        Args:
            mean: Mean processing time
        """
        return cls(
            base_time=mean,
            variance=mean ** 2,
            min_time=0.0,
            distribution="exponential"
        )

    def sample(self, rng: Optional[random.Random] = None) -> float:
        """
        Sample a processing time from the distribution.

        Args:
            rng: Random number generator (optional)

        Returns:
            Sampled processing time
        """
        if rng is None:
            rng = random.Random()

        if self.distribution == "deterministic" or self.variance == 0:
            return self.base_time

        elif self.distribution == "normal":
            std_dev = math.sqrt(self.variance)
            sample = rng.gauss(self.base_time, std_dev)

        elif self.distribution == "uniform":
            if self.min_time is not None and self.max_time is not None:
                sample = rng.uniform(self.min_time, self.max_time)
            else:
                sample = self.base_time

        elif self.distribution == "exponential":
            sample = rng.expovariate(1.0 / self.base_time)

        else:
            sample = self.base_time

        # Apply bounds
        if self.min_time is not None:
            sample = max(sample, self.min_time)
        if self.max_time is not None:
            sample = min(sample, self.max_time)

        return max(0.0, sample)

    @property
    def expected_value(self) -> float:
        """Get expected (mean) processing time."""
        return self.base_time

    @property
    def std_dev(self) -> float:
        """Get standard deviation."""
        return math.sqrt(self.variance)

    @property
    def is_deterministic(self) -> bool:
        """Check if processing time is deterministic."""
        return self.distribution == "deterministic" or self.variance == 0

    def scale(self, factor: float) -> "ProcessingTime":
        """
        Scale processing time by a factor.

        Useful for learning rate adjustments or efficiency changes.
        """
        return ProcessingTime(
            base_time=self.base_time * factor,
            variance=self.variance * (factor ** 2),
            min_time=self.min_time * factor if self.min_time else None,
            max_time=self.max_time * factor if self.max_time else None,
            distribution=self.distribution
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "base_time": self.base_time,
            "variance": self.variance,
            "min_time": self.min_time,
            "max_time": self.max_time,
            "distribution": self.distribution,
            "expected_value": self.expected_value,
            "std_dev": self.std_dev
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ProcessingTime":
        """Create from dictionary."""
        return cls(
            base_time=data["base_time"],
            variance=data.get("variance", 0.0),
            min_time=data.get("min_time"),
            max_time=data.get("max_time"),
            distribution=data.get("distribution", "deterministic")
        )

    def __float__(self) -> float:
        """Return expected value as float."""
        return self.base_time

    def __repr__(self) -> str:
        if self.is_deterministic:
            return f"ProcessingTime({self.base_time:.2f})"
        return f"ProcessingTime({self.base_time:.2f} +/- {self.std_dev:.2f}, {self.distribution})"
