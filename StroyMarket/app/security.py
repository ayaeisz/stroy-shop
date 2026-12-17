import os, secrets, hashlib, hmac
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
import jwt
from app.database import get_db, ROOT
from app.models import User
try:
    from passlib.context import CryptContext
    passwords = CryptContext(schemes=['bcrypt'], deprecated='auto')
except ImportError:
    passwords = None

def get_secret():
    if os.getenv('JWT_SECRET'):
        return os.environ['JWT_SECRET']
    path = ROOT / '.jwt_secret'
    if not path.exists():
        try:
            with path.open('x') as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
    return path.read_text().strip()
SECRET = get_secret()
oauth2 = OAuth2PasswordBearer(tokenUrl='/api/auth/token', auto_error=False)

def hash_password(password):
    if passwords:
        return passwords.hash(password)
    # Local testing fallback when optional bcrypt package cannot be installed.
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384,r=8,p=1).hex()
    return f'scrypt${salt}${digest}'

def verify_password(password, encoded):
    try:
        if encoded.startswith('scrypt$'):
            _,salt,digest = encoded.split('$')
            actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384,r=8,p=1).hex()
            return hmac.compare_digest(actual,digest)
        return bool(passwords and passwords.verify(password, encoded))
    except (ValueError, TypeError):
        return False

def password_version(user):
    # A keyed fingerprint ties the session to the current password hash without exposing it.
    return hmac.new(SECRET.encode(), user.password_hash.encode(), hashlib.sha256).hexdigest()

def make_token(user):
    return jwt.encode({'sub':str(user.id),'pwd':password_version(user),'exp':datetime.now(timezone.utc)+timedelta(hours=8)},SECRET,algorithm='HS256')

def optional_user(request: Request, token=Depends(oauth2), db=Depends(get_db)):
    token = token or request.cookies.get('access_token')
    if not token:
        return None
    try:
        data = jwt.decode(token, SECRET, algorithms=['HS256'], options={'require':['exp','sub','pwd']})
        user = db.get(User,int(data['sub']))
        if user and isinstance(data['pwd'], str) and hmac.compare_digest(password_version(user), data['pwd']):
            return user
        return None
    except (jwt.InvalidTokenError, ValueError, KeyError):
        return None

def current_user(user=Depends(optional_user)):
    if user is None:
        raise HTTPException(401,'Войдите в аккаунт',headers={'WWW-Authenticate':'Bearer'})
    return user

def admin_user(user=Depends(current_user)):
    if user.role != 'admin':
        raise HTTPException(403,'Доступ только для администратора')
    return user
