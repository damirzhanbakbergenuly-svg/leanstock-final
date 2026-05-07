from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.core.db import get_session
from app.routes.deps import require_roles
from app.models.user import User
from app.models.inventory import Product, Stock
from app.workers.queue import enqueue_email

router = APIRouter(prefix="/jobs", tags=["Background Jobs"])

@router.post("/send-test-email")
def send_test_email(user: User = Depends(require_roles("admin", "manager"))):
    job = enqueue_email(user.email, "LeanStock test email", "Background email job works successfully.")
    return {"message": "Email job triggered", "job": str(job)}

@router.post("/low-stock-alerts")
def trigger_low_stock_alerts(session: Session = Depends(get_session), user: User = Depends(require_roles("admin", "manager"))):
    count = 0
    for stock in session.exec(select(Stock)).all():
        product = session.get(Product, stock.product_id)
        if product and stock.quantity <= product.reorder_level:
            enqueue_email(user.email, "Low stock alert", f"{product.name} ({product.sku}) qty={stock.quantity}, reorder={product.reorder_level}")
            count += 1
    return {"message": "Low stock alert job triggered", "alerts": count}
