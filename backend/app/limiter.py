import ipaddress

from starlette.requests import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _get_real_ip(request: Request) -> str:
    """Use CF-Connecting-IP when behind Cloudflare, fallback to remote address.

    Only trusts CF-Connecting-IP when the CF Access JWT header is also present
    (already validated by CloudflareAccessMiddleware), preventing spoofing
    from requests that bypass Cloudflare.
    """
    cf_jwt = request.headers.get("Cf-Access-Jwt-Assertion")
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_jwt and cf_ip:
        # Validate IP format to prevent header injection
        try:
            ipaddress.ip_address(cf_ip.strip())
            return cf_ip.strip()
        except ValueError:
            pass
    return get_remote_address(request)


limiter = Limiter(key_func=_get_real_ip)
