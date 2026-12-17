import re
from datetime import datetime
from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator, StringConstraints

class Schema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
class CategoryCreate(Schema):
    name: str = Field(min_length=2, max_length=80)
class CategoryRead(ReadModel):
    id: int
    name: str
class ProductCreate(Schema):
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(min_length=5, max_length=3000)
    price: int = Field(gt=0, le=100_000_000)
    stock: int = Field(ge=0, le=1_000_000)
    unit: str = Field(min_length=1, max_length=30)
    image: Literal['generic','cement','brick','block','wood','board','insulation','paint','tile','tools','fastener','pipe','mix','plaster','adhesive','putty','facing_brick','beam','foam','primer','drywall','tape','coupling'] = 'generic'
    category_id: int = Field(gt=0)
class ProductRead(ReadModel):
    id: int
    name: str
    description: str
    price: int
    stock: int
    unit: str
    image: str
    category_id: int
    category: CategoryRead
class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    page: int
    per_page: int
    pages: int
class CatalogQuery(Schema):
    q: str = Field(default='', max_length=150)
    category_id: int | None = Field(default=None, gt=0)
    min_price: int | None = Field(default=None, ge=0)
    max_price: int | None = Field(default=None, ge=0)
    sort: Literal['default','price_asc','price_desc','name'] = 'default'
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=8, ge=1, le=100)
    @model_validator(mode='after')
    def range_valid(self):
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError('Минимальная цена не может превышать максимальную')
        return self
class UserCreate(Schema):
    name: str = Field(min_length=2,max_length=80)
    email: str = Field(min_length=5,max_length=254)
    password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=8, max_length=72)]
    @field_validator('email')
    @classmethod
    def email_valid(cls, v):
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', v):
            raise ValueError('Укажите корректный email')
        return v.lower()
    @field_validator('password')
    @classmethod
    def password_bytes(cls, v):
        if len(v.encode()) > 72:
            raise ValueError('Пароль не должен превышать 72 байта')
        return v
class PasswordChange(Schema):
    current_password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=1, max_length=72)]
    new_password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=8, max_length=72)]
    confirm_password: Annotated[str, StringConstraints(strip_whitespace=False, min_length=8, max_length=72)]

    @field_validator('current_password', 'new_password', 'confirm_password')
    @classmethod
    def password_bytes(cls, v):
        if len(v.encode()) > 72:
            raise ValueError('Пароль не должен превышать 72 байта')
        return v

    @model_validator(mode='after')
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError('Новые пароли не совпадают')
        if self.current_password == self.new_password:
            raise ValueError('Новый пароль должен отличаться от текущего')
        return self

class UserRead(ReadModel):
    id: int
    name: str
    email: str
    role: str
class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'
class CartAdd(Schema):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, gt=0, le=10000)
class CartUpdate(Schema):
    quantity: int = Field(gt=0, le=10000)
class CartRead(ReadModel):
    id: int
    product: ProductRead
    quantity: int
class OrderCreate(Schema):
    recipient: str = Field(min_length=2,max_length=100)
    phone: str = Field(min_length=7,max_length=30, pattern=r'^[+0-9 ()-]+$')
    address: str = Field(min_length=5,max_length=300)
class OrderItemRead(ReadModel):
    name: str
    unit: str
    price: int
    quantity: int
class OrderRead(ReadModel):
    id: int
    created_at: datetime
    status: str
    recipient: str
    phone: str
    address: str
    total: int
    items: list[OrderItemRead]

class AdminOrderRead(OrderRead):
    user_id: int
    user: UserRead
