from contextlib import asynccontextmanager
from pathlib import Path
import json
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select
from app.database import get_db
from app.models import Category, Product
from app.schemas import CatalogQuery
from app.security import optional_user
from app.routers import auth, products, cart, orders
from app.seed import init
BASE=Path(__file__).resolve().parent
@asynccontextmanager
async def lifespan(app):
    init();yield
app=FastAPI(title='СтройМаркет — API интернет-магазина',version='1.0.0',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
for r in (auth,products,cart,orders): app.include_router(r.router)
templates=Jinja2Templates(directory=BASE/'templates')
PHOTO_SOURCES=json.loads((BASE/'photo_sources.json').read_text(encoding='utf-8'))
@app.get('/photos/{key}',include_in_schema=False)
def photo(key:str):
    if key not in PHOTO_SOURCES:
        icon=key if key in ('generic','mix') else 'generic'
        return FileResponse(BASE/'static'/'img'/(icon+'.svg'))
    for ext in ('jpg','png','webp','gif'):
        local=BASE/'static'/'photos'/(key+'.'+ext)
        if local.is_file(): return FileResponse(local)
    return RedirectResponse(PHOTO_SOURCES[key]['url'],302)

@app.get('/photo-sources',include_in_schema=False)
def photo_sources():
    return PHOTO_SOURCES

templates.env.globals['photo_fallback']=lambda key: PHOTO_SOURCES.get(key,{}).get('fallback',key if key in ('generic','mix') else 'generic')
templates.env.filters['money']=lambda v:f'{v:,}'.replace(',',' ')+' ₸'
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    errors=[{'field':'.'.join(map(str,e['loc'])),'message':e['msg'],'type':e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422,content={'detail':errors})

def page(request,name,user,**context):
    return templates.TemplateResponse(request=request,name=name+'.html',context={'user':user,**context})
@app.get('/',response_class=HTMLResponse,include_in_schema=False)
def home(request:Request,user=Depends(optional_user),db=Depends(get_db)):
    return page(request,'home',user,categories=db.scalars(select(Category)).all(),items=products.catalog(db,CatalogQuery(per_page=8))['items'])
@app.get('/catalog',response_class=HTMLResponse,include_in_schema=False)
def catalog_page(request:Request,user=Depends(optional_user),db=Depends(get_db)):
    return page(request,'catalog',user,categories=db.scalars(select(Category)).all())
@app.get('/product/{id}',response_class=HTMLResponse,include_in_schema=False)
def product_page(id:int,request:Request,user=Depends(optional_user),db=Depends(get_db)):
    p=db.get(Product,id)
    if not p: return templates.TemplateResponse(request=request,name='error.html',context={'user':user,'message':'Товар не найден'},status_code=404)
    return page(request,'product',user,p=p)
@app.get('/login',response_class=HTMLResponse,include_in_schema=False)
def login_page(request:Request,user=Depends(optional_user)):
    return RedirectResponse('/account',303) if user else page(request,'auth',user,register=False)
@app.get('/register',response_class=HTMLResponse,include_in_schema=False)
def register_page(request:Request,user=Depends(optional_user)):
    return RedirectResponse('/account',303) if user else page(request,'auth',user,register=True)
@app.get('/cart',response_class=HTMLResponse,include_in_schema=False)
def cart_page(request:Request,user=Depends(optional_user)):
    return page(request,'cart',user) if user else RedirectResponse('/login?next=/cart',303)
@app.get('/account',response_class=HTMLResponse,include_in_schema=False)
def account_page(request:Request,user=Depends(optional_user)):
    if not user:
        return RedirectResponse('/login?next=/account',303)
    response = page(request,'account',user)
    response.headers['Cache-Control'] = 'no-store'
    return response
@app.get('/admin',response_class=HTMLResponse,include_in_schema=False)
def admin_page(request:Request,user=Depends(optional_user)):
    if not user: return RedirectResponse('/login?next=/admin',303)
    if user.role!='admin': return templates.TemplateResponse(request=request,name='error.html',context={'user':user,'message':'Доступ разрешён только администратору'},status_code=403)
    return page(request,'admin',user)

@app.get('/admin/orders', response_class=HTMLResponse, include_in_schema=False)
def admin_orders_page(request: Request, user=Depends(optional_user), db=Depends(get_db)):
    if not user:
        return RedirectResponse('/login?next=/admin/orders', 303)
    if user.role != 'admin':
        return templates.TemplateResponse(request=request, name='error.html', context={'user': user, 'message': 'Доступ разрешён только администратору'}, status_code=403)
    response = page(request, 'admin_orders', user, orders=orders.all_orders(db))
    response.headers['Cache-Control'] = 'no-store'
    return response
