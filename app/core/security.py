from fastapi.security import OAuth2PasswordBearer

auth2_scheme_seller = OAuth2PasswordBearer(tokenUrl="/seller/login")

auth2_scheme_partner = OAuth2PasswordBearer(tokenUrl="/delivery-partner/login")
