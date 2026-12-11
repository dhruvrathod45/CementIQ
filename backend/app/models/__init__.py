"""ORM model exports for SQLAlchemy metadata discovery and Alembic migrations."""

from app.models.alert import Alert
from app.models.analytics import EnergyRecord, ProductionRecord
from app.models.equipment import Equipment
from app.models.maintenance import MaintenanceOrder
from app.models.prediction import ModelMetadata, Prediction
from app.models.sensor import SensorReading
from app.models.user import Permission, Role, User, role_permissions

__all__ = [
    "Alert",
    "EnergyRecord",
    "Equipment",
    "MaintenanceOrder",
    "ModelMetadata",
    "Permission",
    "Prediction",
    "ProductionRecord",
    "Role",
    "SensorReading",
    "User",
    "role_permissions",
]

