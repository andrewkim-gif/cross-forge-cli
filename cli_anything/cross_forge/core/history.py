"""배포 이력 관리 — JSON 파일 기반 로컬 저장.

Private key는 절대 저장하지 않는다.
"""
import json
from datetime import datetime, timezone

from cli_anything.cross_forge.utils.config import HISTORY_DIR


def _ensure_dir():
    """이력 디렉토리 생성."""
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)


def save_deployment(
    *,
    token_name: str,
    token_symbol: str,
    token_address: str,
    auth: str,
    wallet: str,
    category: str,
    trade_link: str,
) -> None:
    """배포 이력을 저장한다."""
    _ensure_dir()

    record = {
        "token_name": token_name,
        "token_symbol": token_symbol,
        "token_address": token_address,
        "auth": auth,
        "wallet": wallet,
        "category": category,
        "trade_link": trade_link,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # 파일명: token_address.json
    path = HISTORY_DIR / f"{token_address}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def list_deployments() -> list[dict]:
    """모든 배포 이력을 반환 (최신 순)."""
    _ensure_dir()

    deployments = []
    for path in HISTORY_DIR.glob("0x*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            deployments.append(data)
        except (json.JSONDecodeError, OSError):
            continue

    deployments.sort(key=lambda d: d.get("timestamp", ""), reverse=True)
    return deployments


def get_deployment(token_address: str) -> dict | None:
    """특정 토큰 주소의 배포 이력을 반환."""
    path = HISTORY_DIR / f"{token_address}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def delete_deployment(token_address: str) -> bool:
    """배포 이력을 삭제한다."""
    path = HISTORY_DIR / f"{token_address}.json"
    if path.exists():
        path.unlink()
        return True
    return False
