from starlette.requests import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _get_real_ip(request: Request) -> str:
    """Use CF-Connecting-IP when behind Cloudflare, fallback to remote address."""
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip
    return get_remote_address(request)


limiter = Limiter(key_func=_get_real_ip)
