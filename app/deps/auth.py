from typing import Any, Dict, List

import jwt
from jwt import PyJWKClient
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

security = HTTPBearer()
jwk_client = PyJWKClient(settings.jwks_url)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    token = credentials.credentials
    try:
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.entra_api_audience,
            issuer=settings.issuer,
        )
        return payload
    except Exception as ex:
        raise HTTPException(status_code=401, detail=f"Token validation failed: {str(ex)}")


def extract_roles(user_claims: Dict[str, Any]) -> List[str]:
    roles = user_claims.get("roles", [])
    if isinstance(roles, list):
        return roles
    return []