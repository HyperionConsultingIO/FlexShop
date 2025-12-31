"""
Configuration Management.

Load and validate configuration from YAML files.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
import yaml


@dataclass
class FlexShopConfig:
    """FlexShop configuration container."""
    simulation: Dict[str, Any] = field(default_factory=dict)
    workshop: Dict[str, Any] = field(default_factory=dict)
    jobs: List[Dict[str, Any]] = field(default_factory=list)
    learning: Optional[Dict[str, Any]] = None
    strategies: Optional[Dict[str, Any]] = None
    products: Optional[Dict[str, Any]] = None
    logging: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    database: Optional[Dict[str, Any]] = None
    redis: Optional[Dict[str, Any]] = None
    celery: Optional[Dict[str, Any]] = None
    monitoring: Optional[Dict[str, Any]] = None
    security: Optional[Dict[str, Any]] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FlexShopConfig":
        """Create config from dictionary."""
        return cls(
            simulation=data.get("simulation", {}),
            workshop=data.get("workshop", {}),
            jobs=data.get("jobs", []),
            learning=data.get("learning"),
            strategies=data.get("strategies"),
            products=data.get("products"),
            logging=data.get("logging"),
            metrics=data.get("metrics"),
            database=data.get("database"),
            redis=data.get("redis"),
            celery=data.get("celery"),
            monitoring=data.get("monitoring"),
            security=data.get("security"),
        )


def load_yaml(path: Path) -> Dict[str, Any]:
    """Load a YAML file."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Deep merge two dictionaries."""
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value

    return result


def load_config(path: Path) -> FlexShopConfig:
    """
    Load configuration from a YAML file.

    Supports 'extends' directive for config inheritance.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    data = load_yaml(path)

    # Handle extends directive
    if "extends" in data:
        parent_path = path.parent / data.pop("extends")
        parent_config = load_config(parent_path)
        parent_dict = {
            "simulation": parent_config.simulation,
            "workshop": parent_config.workshop,
            "jobs": parent_config.jobs,
            "learning": parent_config.learning,
            "strategies": parent_config.strategies,
            "products": parent_config.products,
            "logging": parent_config.logging,
            "metrics": parent_config.metrics,
            "database": parent_config.database,
            "redis": parent_config.redis,
            "celery": parent_config.celery,
            "monitoring": parent_config.monitoring,
            "security": parent_config.security,
        }
        data = deep_merge(parent_dict, data)

    return FlexShopConfig.from_dict(data)


def get_default_config() -> FlexShopConfig:
    """Get default configuration."""
    return FlexShopConfig(
        simulation={
            "name": "FlexShop Demo",
            "mode": "fast",
            "max_simulation_time": 3600,
        },
        workshop={
            "machines": [
                {"id": "M1", "name": "Machine 1", "capabilities": [1, 2, 3]},
                {"id": "M2", "name": "Machine 2", "capabilities": [1, 2]},
                {"id": "M3", "name": "Machine 3", "capabilities": [2, 3]},
            ]
        },
        jobs=[
            {
                "id": "J1",
                "name": "Simple Job",
                "tasks": [
                    {
                        "operation_type": 1,
                        "compatible_machines": ["M1", "M2"],
                        "processing_times": {"M1": 10.0, "M2": 12.0}
                    },
                    {
                        "operation_type": 2,
                        "compatible_machines": ["M1", "M2", "M3"],
                        "processing_times": {"M1": 8.0, "M2": 9.0, "M3": 7.0}
                    }
                ]
            }
        ],
        learning={
            "enabled": True,
            "reinforcement": {
                "forgetting_factor": 0.9,
                "performance_threshold": 0.7,
                "reinforcement_signal": 0.1
            },
            "genetic": {
                "enabled": True,
                "mutation_rate": 0.05
            }
        },
        products={
            "initial_batch": 5,
            "interval": 30.0
        }
    )
