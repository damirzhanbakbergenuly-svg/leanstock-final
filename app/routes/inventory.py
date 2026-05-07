from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select
from datetime import datetime
from app.core.db import get_session
from app.routes.deps import get_current_user, require_roles
from app.models.user import User
from app.models.inventory import Product, Warehouse, Stock, StockTransfer, AuditLog
from app.workers.queue import enqueue_email

router = APIRouter(prefix="/inventory", tags=["Inventory"])

class WarehouseIn(BaseModel):
    name: str
    location: str

class ProductIn(BaseModel):
    sku: str
    name: str
    category: str
    reorder_level: int = 10
    price: float = 0

class StockIn(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(ge=0)

class TransferIn(BaseModel):
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: int = Field(gt=0)

def audit(session: Session, actor_id: int, action: str, entity: str, entity_id: int | None, details: str=""):
    session.add(AuditLog(actor_id=actor_id, action=action, entity=entity, entity_id=entity_id, details=details))

@router.post("/warehouses")
def create_warehouse(data: WarehouseIn, session: Session = Depends(get_session), user: User = Depends(require_roles("admin", "manager"))):
    wh = Warehouse(**data.model_dump())
    session.add(wh); session.commit(); session.refresh(wh)
    audit(session, user.id, "create", "warehouse", wh.id, wh.name); session.commit()
    return wh

@router.get("/warehouses")
def list_warehouses(offset: int = 0, limit: int = 20, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return session.exec(select(Warehouse).offset(offset).limit(limit)).all()

@router.post("/products")
def create_product(data: ProductIn, session: Session = Depends(get_session), user: User = Depends(require_roles("admin", "manager"))):
    if session.exec(select(Product).where(Product.sku == data.sku)).first():
        raise HTTPException(409, "SKU already exists")
    product = Product(**data.model_dump())
    session.add(product); session.commit(); session.refresh(product)
    audit(session, user.id, "create", "product", product.id, product.sku); session.commit()
    return product

@router.get("/products")
def list_products(offset: int = 0, limit: int = 20, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return session.exec(select(Product).offset(offset).limit(limit)).all()

@router.post("/stock")
def set_stock(data: StockIn, session: Session = Depends(get_session), user: User = Depends(require_roles("admin", "manager"))):
    if not session.get(Product, data.product_id) or not session.get(Warehouse, data.warehouse_id):
        raise HTTPException(404, "Product or warehouse not found")
    stock = session.exec(select(Stock).where(Stock.product_id == data.product_id, Stock.warehouse_id == data.warehouse_id)).first()
    if not stock:
        stock = Stock(product_id=data.product_id, warehouse_id=data.warehouse_id, quantity=data.quantity)
    else:
        stock.quantity = data.quantity; stock.updated_at = datetime.utcnow()
    session.add(stock); session.commit(); session.refresh(stock)
    audit(session, user.id, "set_stock", "stock", stock.id, str(data.quantity)); session.commit()
    return stock

@router.get("/stock")
def list_stock(offset: int = 0, limit: int = 50, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return session.exec(select(Stock).offset(offset).limit(limit)).all()

@router.post("/transfer")
def transfer_stock(data: TransferIn, session: Session = Depends(get_session), user: User = Depends(require_roles("admin", "manager", "staff"))):
    if data.from_warehouse_id == data.to_warehouse_id:
        raise HTTPException(400, "Warehouses must be different")
    product = session.get(Product, data.product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    source = session.exec(select(Stock).where(Stock.product_id == data.product_id, Stock.warehouse_id == data.from_warehouse_id)).first()
    target = session.exec(select(Stock).where(Stock.product_id == data.product_id, Stock.warehouse_id == data.to_warehouse_id)).first()
    if not source or source.quantity < data.quantity:
        raise HTTPException(409, "Not enough stock")
    if not target:
        target = Stock(product_id=data.product_id, warehouse_id=data.to_warehouse_id, quantity=0)
    source.quantity -= data.quantity
    target.quantity += data.quantity
    source.updated_at = target.updated_at = datetime.utcnow()
    transfer = StockTransfer(**data.model_dump(), created_by=user.id)
    session.add(source); session.add(target); session.add(transfer); session.commit(); session.refresh(transfer)
    audit(session, user.id, "transfer", "stock_transfer", transfer.id, f"qty={data.quantity}"); session.commit()
    if source.quantity <= product.reorder_level:
        enqueue_email(user.email, "Low stock alert", f"Product {product.name} is low in warehouse {data.from_warehouse_id}. Current qty: {source.quantity}")
    return transfer

@router.get("/low-stock")
def low_stock(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    rows = []
    for stock in session.exec(select(Stock)).all():
        product = session.get(Product, stock.product_id)
        if product and stock.quantity <= product.reorder_level:
            rows.append({"product": product.name, "sku": product.sku, "warehouse_id": stock.warehouse_id, "quantity": stock.quantity, "reorder_level": product.reorder_level})
    return rows
