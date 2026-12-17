from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.models import CartItem, Product
from app.schemas import CartAdd, CartUpdate, CartRead
from app.security import current_user
router = APIRouter(prefix='/api/cart',tags=['Корзина'])

def items_for(db,user):
    return db.scalars(select(CartItem).where(CartItem.user_id==user.id).order_by(CartItem.id)).all()

def owned(db,user,id):
    item=db.get(CartItem,id)
    if not item or item.user_id!=user.id: raise HTTPException(404,'Позиция не найдена')
    return item

def check_stock(product,quantity):
    if quantity>product.stock: raise HTTPException(409,f'В наличии только {product.stock} {product.unit}')
    if quantity>10000: raise HTTPException(422,'Максимум 10000 единиц на позицию')

@router.get('',response_model=list[CartRead])
def cart(db=Depends(get_db),user=Depends(current_user)):
    return items_for(db,user)

@router.post('',response_model=CartRead,status_code=201)
def add(data:CartAdd,db=Depends(get_db),user=Depends(current_user)):
    product=db.get(Product,data.product_id)
    if not product: raise HTTPException(404,'Товар не найден')
    item=db.scalar(select(CartItem).where(CartItem.user_id==user.id,CartItem.product_id==product.id))
    quantity=data.quantity+(item.quantity if item else 0)
    check_stock(product,quantity)
    if item: item.quantity=quantity
    else: item=CartItem(user_id=user.id,product_id=product.id,quantity=quantity);db.add(item)
    try: db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Корзина изменилась, повторите действие')
    return item

@router.put('/{id}',response_model=CartRead)
def update(id:int,data:CartUpdate,db=Depends(get_db),user=Depends(current_user)):
    item=owned(db,user,id);check_stock(item.product,data.quantity);item.quantity=data.quantity;db.commit();return item

@router.delete('/{id}',status_code=204)
def delete(id:int,db=Depends(get_db),user=Depends(current_user)):
    db.delete(owned(db,user,id));db.commit()
