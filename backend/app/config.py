"""
Configuration management for the Job Shop Scheduling System.
"""

import json
from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class SimulationMode(str, Enum):
    """Simulation execution mode."""

    REALTIME = "realtime"  # With visual delays
    FAST = "fast"  # As fast as possible
    STEP = "step"  # Step-by-step execution


class ProductEntryMode(str, Enum):
    """How products enter the system."""

    ONE_BY_ONE = "one_by_one"  # Manual single product entry
    BATCH = "batch"  # Enter N products at once
    CONSTANT = "constant"  # Continuous arrival with interval
    RANDOM = "random"  # Poisson arrival process


def _as_sent_by_a_browser(origin: str) -> str:
    """Lower case, no final slash, and no port when it is the default for the scheme."""
    origin = origin.strip().rstrip("/").lower()
    for scheme, default_port in (("https://", ":443"), ("http://", ":80")):
        if origin.startswith(scheme):
            return origin.removesuffix(default_port)
    return origin


class Settings(BaseSettings):
    """Application settings."""

    # API Settings
    app_name: str = "Job Shop Scheduler"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    # Websites that may call the API from a browser: a comma-separated or JSON list of
    # complete origins. Port 8000 is the server itself, for /docs.
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8000,http://127.0.0.1:8000"
    )

    # Simulation Defaults
    default_simulation_mode: SimulationMode = SimulationMode.REALTIME
    default_realtime_speed: float = 1.0  # 1x, 2x, 10x etc.
    max_simulation_time: float = 10000.0

    # Learning Parameters (from thesis)
    default_forgetting_factor: float = Field(
        default=0.9, ge=0.0, le=1.0, description="λ - Forgetting factor for old decisions"
    )
    default_performance_threshold: float = Field(
        default=0.8, ge=0.0, le=1.0, description="θ - Threshold for positive reinforcement"
    )
    default_reinforcement_signal: float = Field(
        default=0.1, ge=0.0, le=1.0, description="σ - Reinforcement signal strength"
    )
    default_mutation_rate: float = Field(
        default=0.05, ge=0.0, le=1.0, description="μ - Genetic mutation rate"
    )
    default_crossover_rate: float = Field(
        default=0.7, ge=0.0, le=1.0, description="Genetic crossover rate"
    )

    # Perturbation Defaults
    default_failure_rate: float = 0.01  # Probability of failure per time unit
    default_min_repair_time: float = 5.0
    default_max_repair_time: float = 20.0

    # Database (optional)
    database_url: Optional[str] = None

    @property
    def allowed_origins(self) -> list[str]:
        """The configured origins as a list."""
        value = self.cors_origins.strip()
        entries = json.loads(value) if value.startswith("[") else value.split(",")
        origins = (_as_sent_by_a_browser(entry) for entry in entries)
        return [origin for origin in origins if origin]

    class Config:
        # The repository's .env, then one in the working directory, which wins.
        env_file = (Path(__file__).resolve().parents[2] / ".env", ".env")
        # .env also holds settings for the database, Redis and the frontend.
        extra = "ignore"
        env_file_encoding = "utf-8"


class LearningConfig:
    """Configuration for the learning system."""

    def __init__(
        self,
        forgetting_factor: float = 0.9,
        performance_threshold: float = 0.8,
        reinforcement_signal: float = 0.1,
        mutation_rate: float = 0.05,
        crossover_rate: float = 0.7,
        enabled: bool = True,
        memory_size: int = 100,
    ):
        self.forgetting_factor = forgetting_factor  # λ
        self.performance_threshold = performance_threshold  # θ
        self.reinforcement_signal = reinforcement_signal  # σ
        self.mutation_rate = mutation_rate  # μ
        self.crossover_rate = crossover_rate
        self.enabled = enabled
        self.memory_size = memory_size

    def to_dict(self) -> dict:
        return {
            "forgetting_factor": self.forgetting_factor,
            "performance_threshold": self.performance_threshold,
            "reinforcement_signal": self.reinforcement_signal,
            "mutation_rate": self.mutation_rate,
            "crossover_rate": self.crossover_rate,
            "enabled": self.enabled,
            "memory_size": self.memory_size,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LearningConfig":
        return cls(**data)


class PerturbationConfig:
    """Configuration for perturbations/disturbances."""

    def __init__(
        self,
        enabled: bool = True,
        failure_rate: float = 0.01,
        min_repair_time: float = 5.0,
        max_repair_time: float = 20.0,
        delay_probability: float = 0.05,
        max_delay_factor: float = 1.5,
    ):
        self.enabled = enabled
        self.failure_rate = failure_rate
        self.min_repair_time = min_repair_time
        self.max_repair_time = max_repair_time
        self.delay_probability = delay_probability
        self.max_delay_factor = max_delay_factor

    def to_dict(self) -> dict:
        return {
            "enabled": self.enabled,
            "failure_rate": self.failure_rate,
            "min_repair_time": self.min_repair_time,
            "max_repair_time": self.max_repair_time,
            "delay_probability": self.delay_probability,
            "max_delay_factor": self.max_delay_factor,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PerturbationConfig":
        return cls(**data)


class SimulationConfig:
    """Complete simulation configuration."""

    def __init__(
        self,
        mode: SimulationMode = SimulationMode.REALTIME,
        realtime_speed: float = 1.0,
        max_time: float = 10000.0,
        product_entry_mode: ProductEntryMode = ProductEntryMode.ONE_BY_ONE,
        batch_size: int = 5,
        arrival_interval: float = 10.0,
        learning: LearningConfig = None,
        perturbation: PerturbationConfig = None,
    ):
        self.mode = mode
        self.realtime_speed = realtime_speed
        self.max_time = max_time
        self.product_entry_mode = product_entry_mode
        self.batch_size = batch_size
        self.arrival_interval = arrival_interval
        self.learning = learning or LearningConfig()
        self.perturbation = perturbation or PerturbationConfig()

    def to_dict(self) -> dict:
        return {
            "mode": self.mode.value,
            "realtime_speed": self.realtime_speed,
            "max_time": self.max_time,
            "product_entry_mode": self.product_entry_mode.value,
            "batch_size": self.batch_size,
            "arrival_interval": self.arrival_interval,
            "learning": self.learning.to_dict(),
            "perturbation": self.perturbation.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SimulationConfig":
        return cls(
            mode=SimulationMode(data.get("mode", "realtime")),
            realtime_speed=data.get("realtime_speed", 1.0),
            max_time=data.get("max_time", 10000.0),
            product_entry_mode=ProductEntryMode(data.get("product_entry_mode", "one_by_one")),
            batch_size=data.get("batch_size", 5),
            arrival_interval=data.get("arrival_interval", 10.0),
            learning=LearningConfig.from_dict(data.get("learning", {})),
            perturbation=PerturbationConfig.from_dict(data.get("perturbation", {})),
        )


# Global settings instance
settings = Settings()
