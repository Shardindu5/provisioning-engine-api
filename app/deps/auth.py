from typing import Any, Dict, List

import jwt
from jwt import PyJWKClient, InvalidTokenError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

security = HTTPBearer()

MSA_TENANT_ID = "9188040d-6c67-4c5b-b112-36a304b66dad"

COMMON_JWKS_URL = "https://login.microsoftonline.com/common/discovery/v2.0/keys"
jwk_client = PyJWKClient(COMMON_JWKS_URL)


def _expected_audiences():
    """
    Acceptable audience values for the incoming SPA token.
    Returns list of strings.
    """
    auds = []
    if settings.entra_api_audience:
        auds.append(settings.entra_api_audience)
    if settings.entra_backend_client_id:
        auds.append(settings.entra_backend_client_id)
        auds.append("api://" + settings.entra_backend_client_id)

    seen = set()
    result = []
    for a in auds:
        if a and a not in seen:
            seen.add(a)
            result.append(a)
    return result


def _validate_tenant(payload):
    tid = payload.get("tid")
    if not tid:
        raise HTTPException(status_code=401, detail="Token missing 'tid' claim")

    if not settings.allow_personal_accounts and tid == MSA_TENANT_ID:
        raise HTTPException(status_code=401, detail="Personal Microsoft accounts are not allowed")

    allowed = settings.allowed_tenants
    if allowed and tid not in allowed:
        raise HTTPException(status_code=401, detail="Tenant '" + str(tid) + "' is not allowed")


def _validate_issuer(payload):
    iss = payload.get("iss", "")
    tid = payload.get("tid", "")
    if not iss or not tid:
        raise HTTPException(status_code=401, detail="Token missing issuer or tenant claim")

    valid_issuers = {
        "https://login.microsoftonline.com/" + tid + "/v2.0",
        "https://sts.windows.net/" + tid + "/",
    }
    if iss not in valid_issuers:
        raise HTTPException(status_code=401, detail="Untrusted issuer: " + iss)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Validate the incoming bearer token (signature, audience, issuer, tenant)
    and return the decoded claims dict.
    """
    token = credentials.credentials
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token")

    try:
        signing_key = jwk_client.get_signing_key_from_jwt(token).key
    except Exception as ex:
        raise HTTPException(status_code=401, detail="Failed to resolve signing key: " + str(ex))

    audiences = _expected_audiences()
    if not audiences:
        raise HTTPException(
            status_code=500,
            detail="Server misconfigured: no expected audience (set ENTRA_API_AUDIENCE or ENTRA_BACKEND_CLIENT_ID)",
        )

    try:
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=audiences,
            options={"verify_aud": True, "verify_signature": True, "verify_exp": True},
        )
    except InvalidTokenError as ex:
        raise HTTPException(status_code=401, detail="Invalid token: " + str(ex))
    except Exception as ex:
        raise HTTPException(status_code=401, detail="Token validation error: " + str(ex))

    _validate_tenant(payload)
    _validate_issuer(payload)

    return payload


def extract_roles(user_claims):
    """
    Return list of role strings from token claims.
    """
    roles = user_claims.get("roles", [])
    if isinstance(roles, list):
        return roles
    return []


def extract_scopes(user_claims):
    """
    Return list of scope strings parsed from the 'scp' claim.
    """
    scp = user_claims.get("scp", "")
    if isinstance(scp, str) and scp.strip():
        return scp.split()
    return []