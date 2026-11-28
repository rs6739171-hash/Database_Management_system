from pydantic import BaseModel, EmailStr

class BaseSeller(BaseModel):
    name:str
    email : EmailStr
    address: str = ""

class SellerCreate(BaseSeller):
    password:str

class SellerRead(BaseSeller):
    pass