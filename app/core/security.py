from fastapi.security import OAuth2PasswordBearer

oauth2_scheme_seller = OAuth2PasswordBearer(tokenUrl="/seller/login")
oauth2_scheme_partner = OAuth2PasswordBearer(tokenUrl="/delivery-partner/login")

auth2_scheme_seller = oauth2_scheme_seller
auth2_scheme_partner = oauth2_scheme_partner
