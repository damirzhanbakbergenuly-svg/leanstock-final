from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class Warehouse(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    location: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sku: str = Field(index=True, unique=True)
    name: str = Field(index=True)
    category: str
    reorder_level: int = 10
    price: float = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Stock(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(index=True)
    warehouse_id: int = Field(index=True)
    quantity: int = 0
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class StockTransfer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: int
    status: str = Field(default="completed")
    created_by: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    actor_id: int | None = None
    action: str
    entity: str
    entity_id: int | None = None
    details: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
