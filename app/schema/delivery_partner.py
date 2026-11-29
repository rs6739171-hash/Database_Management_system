from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field


class BaseDeliveryPartner(BaseModel):
    name: str
    email: EmailStr
    serviceable_zip_codes: list[int] = Field(
        validation_alias=AliasChoices("serviceable_zip_codes", "serviceable_zip_code")
    )
    max_handling_capacity: int


class DeliveryPartnerCreate(BaseDeliveryPartner):
    password: str


class DeliveryPartnerRead(BaseDeliveryPartner):
    model_config = ConfigDict(from_attributes=True)


class DeliveryPartnerUpdate(BaseModel):
    serviceable_zip_codes: list[int] | None = Field(
        default=None,
        validation_alias=AliasChoices("serviceable_zip_codes", "serviceable_zip_code"),
    )
    max_handling_capacity: int | None = None


DeliveryPartnercreate = DeliveryPartnerCreate
DeliveryPartnerUPdate = DeliveryPartnerUpdate
