import os

AUTH_JWT_SECRET = os.environ.get("AUTH_JWT_SECRET", "dev-secret")
AUTH_JWT_ALGORITHM = "HS256"
AUTH_JWT_ISSUER = "hexapp"
