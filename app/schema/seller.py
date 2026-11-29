from pydantic import BaseModel, ConfigDict, EmailStr


class BaseSeller(BaseModel):
    name: str
    email: EmailStr
    address: str | None = ""
    zip_code: int | None = None


class SellerCreate(BaseSeller):
    password: str


class SellerRead(BaseSeller):
    model_config = ConfigDict(from_attributes=True)
