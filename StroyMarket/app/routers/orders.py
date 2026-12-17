from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models import Order, OrderItem, Product
from app.schemas import OrderCreate, OrderRead, AdminOrderRead
from app.security import current_user, admin_user
from app.routers.cart import items_for
router=APIRouter(prefix='/api/orders',tags=['Заказы'])

@router.get('',response_model=list[OrderRead])
def history(db=Depends(get_db),user=Depends(current_user)):
    return db.scalars(select(Order).where(Order.user_id==user.id).order_by(Order.id.desc())).all()

def all_orders(db):
    return db.scalars(select(Order).options(selectinload(Order.user), selectinload(Order.items)).order_by(Order.id.desc())).all()

@router.get('/admin', response_model=list[AdminOrderRead], summary='Все заказы покупателей (администратор)')
def admin_history(response: Response, db=Depends(get_db), user=Depends(admin_user)):
    response.headers['Cache-Control'] = 'no-store'
    return all_orders(db)

@router.post('',response_model=OrderRead,status_code=201)
def checkout(data:OrderCreate,db=Depends(get_db),user=Depends(current_user)):
    rows=items_for(db,user)
    if not rows: raise HTTPException(400,'Корзина пуста')
    order=Order(user_id=user.id,**data.model_dump(),total=0)
    db.add(order)
    try:
        for row in rows:
            p=row.product
            changed=db.execute(update(Product).where(Product.id==p.id,Product.stock>=row.quantity).values(stock=Product.stock-row.quantity))
            if changed.rowcount!=1: raise HTTPException(409,f'Недостаточно товара: {p.name}')
            order.items.append(OrderItem(product_id=p.id,name=p.name,unit=p.unit,price=p.price,quantity=row.quantity))
            order.total+=p.price*row.quantity
            db.delete(row)
        db.commit()
    except HTTPException:
        db.rollback();raise
    except OperationalError:
        db.rollback();raise HTTPException(409,'Заказ не оформлен. Повторите попытку.')
    return order
