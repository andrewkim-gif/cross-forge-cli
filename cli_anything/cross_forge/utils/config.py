"""Constants and environment configuration for CrossForge CLI."""
import os
from pathlib import Path

from dotenv import load_dotenv

# .env 로드 (프로젝트 디렉토리)
load_dotenv()

# ── CrossToken Prod API ──
DEPLOY_API = {
    "client": "https://cross-console-api.crosstoken.io/api/client/mcp/builder",
    "vendor": "https://cross-console-api.crosstoken.io/api/builder/mcp",
}

# ── Blockchain (Mainnet) ──
RPC_URL = "https://mainnet.crosstoken.io:22001"
ROUTER = "0x7aF414e4d373bb332f47769c8d28A446A0C1a1E8"
TOKEN_B = "0xDdF8AaA3927b8Fd5684dc2edcc7287EcB0A2122d"
VENDOR_ADDRESS = "0x254465624da909e0072fbf8c32bcfc26b9fe9da9"

ROUTER_ABI = [
    {
        "name": "createPairWithVirtualReserve",
        "type": "function",
        "stateMutability": "payable",
        "inputs": [
            {"name": "tokenA", "type": "address"},
            {"name": "tokenB", "type": "address"},
            {"name": "creatorFeeRecipient", "type": "address"},
            {"name": "deadline", "type": "uint256"},
        ],
        "outputs": [
            {"name": "pair", "type": "address"},
            {"name": "liquidity", "type": "uint256"},
        ],
    }
]

# ── Trade URL ──
TRADE_URL = "https://x.crosstoken.io/forge/token"

# ── Valid categories ──
VALID_CATEGORIES = ["game", "ai_agent"]

# ── EIP-1559 gas parameters ──
MAX_FEE_PER_GAS_GWEI = 100
MAX_PRIORITY_FEE_PER_GAS_GWEI = 1
GAS_BUFFER_PERCENT = 120  # 120% of estimated gas
POOL_DEADLINE_SECONDS = 300  # 5분

# ── Config directory ──
CONFIG_DIR = Path.home() / ".cross-forge-cli"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_DIR = CONFIG_DIR / "history"


def get_client_credentials() -> tuple[str | None, str | None]:
    """CLIENT_KEY/SECRET를 환경변수 또는 config에서 로드."""
    import json

    # 환경변수 우선
    key = os.environ.get("CLIENT_KEY")
    secret = os.environ.get("CLIENT_SECRET")
    if key and secret:
        return key, secret

    # config.json fallback
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            return data.get("CLIENT_KEY"), data.get("CLIENT_SECRET")
        except (json.JSONDecodeError, OSError):
            pass

    return None, None
