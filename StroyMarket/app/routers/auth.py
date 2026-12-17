from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserRead, Token, PasswordChange
from app.security import hash_password, verify_password, make_token, current_user
router = APIRouter(prefix='/api/auth',tags=['Аутентификация'])

@router.post('/register',response_model=UserRead,status_code=201)
def register(data: UserCreate, db=Depends(get_db)):
    user = User(name=data.name,email=data.email,password_hash=hash_password(data.password),role='buyer')
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'Этот email уже зарегистрирован')
    return user

@router.post('/token',response_model=Token)
def login(response: Response, data: OAuth2PasswordRequestForm=Depends(), db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email==data.username.lower().strip()))
    if not user or not verify_password(data.password,user.password_hash):
        raise HTTPException(401,'Неверный email или пароль',headers={'WWW-Authenticate':'Bearer'})
    token = make_token(user)
    response.set_cookie('access_token',token,httponly=True,samesite='strict',max_age=28800)
    return Token(access_token=token)

@router.post('/logout')
def logout(response: Response):
    response.delete_cookie('access_token')
    return {'message':'Вы вышли из аккаунта'}

@router.get('/me',response_model=UserRead)
def me(user=Depends(current_user)):
    return user


@router.post('/change-password')
def change_password(data: PasswordChange, response: Response, user=Depends(current_user), db=Depends(get_db)):
    old_hash = user.password_hash
    if not verify_password(data.current_password, old_hash):
        raise HTTPException(400, 'Неверный текущий пароль')
    new_hash = hash_password(data.new_password)
    # Conditional update prevents concurrent changes from overwriting each other.
    changed = db.execute(update(User).where(User.id == user.id, User.password_hash == old_hash).values(password_hash=new_hash))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, 'Пароль уже изменён. Войдите в аккаунт повторно.')
    db.commit()
    response.delete_cookie('access_token')
    response.headers['Cache-Control'] = 'no-store'
    return {'message': 'Пароль успешно изменён. Войдите с новым паролем.'}
