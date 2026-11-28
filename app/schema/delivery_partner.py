from pydantic import BaseModel, EmailStr

class BaseDeliveryPartner(BaseModel):
    name:str
    email : EmailStr
    serviceable_zip_code : list[int]
    max_handling_capacity:int

class DeliveryPartner_create(BaseDeliveryPartner):
    password:str

class DeliveryPartnerRead(BaseDeliveryPartner):
    pass

class DeliveryPartnerUPdate(BaseModel):
    serviceable_zip_code:list[int] | None = None
    max_handling_capacity:int | None = None