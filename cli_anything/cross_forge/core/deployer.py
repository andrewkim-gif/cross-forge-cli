"""Token Deploy API 호출 모듈.

client auth → Authorization: API-Key key:secret
vendor auth → payload에 vendor 필드 추가
응답 이중 검증: HTTP status + body code
"""
from cli_anything.cross_forge.utils.config import (
    DEPLOY_API,
    VENDOR_ADDRESS,
)
from cli_anything.cross_forge.utils.forge_backend import post_deploy_api


def deploy_token(
    *,
    auth: str,
    token_name: str,
    token_symbol: str,
    token_description: str,
    image_url: str,
    owner: str,
    category: str,
    client_key: str | None = None,
    client_secret: str | None = None,
) -> str:
    """Deploy API를 호출하여 토큰을 배포한다.

    Args:
        auth: "client" 또는 "vendor".
        token_name: 토큰 이름.
        token_symbol: 토큰 심볼 (글로벌 유니크).
        token_description: 토큰 설명.
        image_url: 토큰 이미지 URL 또는 base64 data URI.
        owner: 토큰 소유자 주소.
        category: "game" 또는 "ai_agent".
        client_key: ClientKey (auth=client 시 필수).
        client_secret: ClientSecret (auth=client 시 필수).

    Returns:
        배포된 토큰 주소 (0x...).

    Raises:
        RuntimeError: API 호출 실패.
        ValueError: client auth인데 자격증명 누락.
    """
    payload = {
        "owner": owner,
        "project_name": token_name,
        "token": {
            "name": token_name,
            "symbol": token_symbol,
            "image_url": image_url,
        },
        "token_description": token_description,
        "category": category,
    }

    headers = {"Content-Type": "application/json"}

    if auth == "client":
        if not client_key or not client_secret:
            raise ValueError(
                "CLIENT_KEY and CLIENT_SECRET are required for client auth."
            )
        headers["Authorization"] = f"API-Key {client_key}:{client_secret}"
        api_url = DEPLOY_API["client"]
    else:
        # vendor auth → payload에 vendor 필드 추가
        payload["vendor"] = VENDOR_ADDRESS
        api_url = DEPLOY_API["vendor"]

    data = post_deploy_api(url=api_url, payload=payload, headers=headers)
    return data["token_address"]
