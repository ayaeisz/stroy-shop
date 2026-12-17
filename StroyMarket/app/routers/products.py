from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Annotated
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.models import Product, Category
from app.schemas import ProductCreate, ProductRead, ProductPage, CategoryCreate, CategoryRead, CatalogQuery
from app.security import admin_user
router = APIRouter(prefix='/api',tags=['Каталог'])

def require(db, model, id):
    item = db.get(model,id)
    if item is None:
        raise HTTPException(404,'Запись не найдена')
    return item

def catalog(db, filters):
    stmt = select(Product)
    if filters.q:
        # SQLite lower() does not support Cyrillic; casefold in Python for this small demo catalog.
        ids = [p.id for p in db.scalars(select(Product)) if filters.q.casefold() in p.name.casefold()]
        stmt = stmt.where(Product.id.in_(ids))
    if filters.category_id is not None:
        stmt = stmt.where(Product.category_id==filters.category_id)
    if filters.min_price is not None:
        stmt = stmt.where(Product.price>=filters.min_price)
    if filters.max_price is not None:
        stmt = stmt.where(Product.price<=filters.max_price)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    sorts = {'default':Product.id,'price_asc':Product.price.asc(),'price_desc':Product.price.desc(),'name':Product.name.asc()}
    rows = db.scalars(stmt.order_by(sorts[filters.sort],Product.id).offset((filters.page-1)*filters.per_page).limit(filters.per_page)).all()
    return dict(items=rows,total=total,page=filters.page,per_page=filters.per_page,pages=max(1,(total+filters.per_page-1)//filters.per_page))

@router.get('/products',response_model=ProductPage)
def products(filters: Annotated[CatalogQuery, Query()],db=Depends(get_db)):
    return catalog(db,filters)

@router.get('/products/{id}',response_model=ProductRead)
def product(id:int,db=Depends(get_db)):
    return require(db,Product,id)

@router.post('/products',response_model=ProductRead,status_code=201,dependencies=[Depends(admin_user)])
def create_product(data:ProductCreate,db=Depends(get_db)):
    require(db,Category,data.category_id)
    item=Product(**data.model_dump());db.add(item);db.commit();return item

@router.put('/products/{id}',response_model=ProductRead,dependencies=[Depends(admin_user)])
def update_product(id:int,data:ProductCreate,db=Depends(get_db)):
    item=require(db,Product,id);require(db,Category,data.category_id)
    for key,value in data.model_dump().items(): setattr(item,key,value)
    db.commit();db.refresh(item);return item

@router.delete('/products/{id}',status_code=204,dependencies=[Depends(admin_user)])
def delete_product(id:int,db=Depends(get_db)):
    db.delete(require(db,Product,id));db.commit()

@router.get('/categories',response_model=list[CategoryRead])
def categories(db=Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.id)).all()

def commit_category(db):
    try: db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Категория с таким названием уже существует или содержит товары')

@router.post('/categories',response_model=CategoryRead,status_code=201,dependencies=[Depends(admin_user)])
def create_category(data:CategoryCreate,db=Depends(get_db)):
    item=Category(name=data.name);db.add(item);commit_category(db);return item

@router.put('/categories/{id}',response_model=CategoryRead,dependencies=[Depends(admin_user)])
def update_category(id:int,data:CategoryCreate,db=Depends(get_db)):
    item=require(db,Category,id);item.name=data.name;commit_category(db);return item

@router.delete('/categories/{id}',status_code=204,dependencies=[Depends(admin_user)])
def delete_category(id:int,db=Depends(get_db)):
    db.delete(require(db,Category,id));commit_category(db)
