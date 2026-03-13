"""Forge Backend — HTTP + Web3 통합 네트워크 계층.

모든 외부 네트워크 호출은 이 모듈을 통해서만 이루어진다.
"""
import requests
from web3 import Web3

from cli_anything.cross_forge.utils.config import (
    ROUTER,
    ROUTER_ABI,
    RPC_URL,
    TOKEN_B,
)


# ── Web3 연결 (lazy singleton) ────────────────────────────────────────
_w3: Web3 | None = None


def get_web3() -> Web3:
    """Web3 인스턴스를 반환 (lazy init)."""
    global _w3
    if _w3 is None:
        _w3 = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={"timeout": 30}))
    return _w3


# ── HTTP 요청 ─────────────────────────────────────────────────────────
def post_deploy_api(url: str, payload: dict, headers: dict) -> dict:
    """Deploy API POST 요청 + 이중 검증.

    Args:
        url: API endpoint URL.
        payload: JSON 페이로드.
        headers: HTTP 헤더.

    Returns:
        응답 data 필드 (dict).

    Raises:
        RuntimeError: HTTP 에러 또는 API body code 에러.
    """
    resp = requests.post(url, json=payload, headers=headers, timeout=30)

    # 1단계: HTTP status 검증
    if resp.status_code != 200:
        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")

    # 2단계: 응답 body 내 code 필드 검증
    result = resp.json()
    if result.get("code") != 200:
        raise RuntimeError(f"API Error: {result.get('message', 'Unknown error')}")

    return result["data"]


# ── Web3 계약 호출 ────────────────────────────────────────────────────
def get_router_contract():
    """Router 계약 인스턴스를 반환."""
    w3 = get_web3()
    return w3.eth.contract(
        address=Web3.to_checksum_address(ROUTER),
        abi=ROUTER_ABI,
    )


def estimate_pool_gas(
    token_address: str,
    fee_recipient: str,
    deadline: int,
    from_address: str,
) -> int:
    """Pool 생성 gas 추정."""
    contract = get_router_contract()
    return contract.functions.createPairWithVirtualReserve(
        Web3.to_checksum_address(token_address),
        Web3.to_checksum_address(TOKEN_B),
        Web3.to_checksum_address(fee_recipient),
        deadline,
    ).estimate_gas({"from": Web3.to_checksum_address(from_address)})


def build_pool_transaction(
    token_address: str,
    fee_recipient: str,
    deadline: int,
    from_address: str,
    gas_limit: int,
    max_fee_per_gas: int,
    max_priority_fee_per_gas: int,
    nonce: int,
) -> dict:
    """Pool 생성 트랜잭션을 빌드."""
    w3 = get_web3()
    contract = get_router_contract()

    tx = contract.functions.createPairWithVirtualReserve(
        Web3.to_checksum_address(token_address),
        Web3.to_checksum_address(TOKEN_B),
        Web3.to_checksum_address(fee_recipient),
        deadline,
    ).build_transaction(
        {
            "from": Web3.to_checksum_address(from_address),
            "type": 2,
            "maxFeePerGas": max_fee_per_gas,
            "maxPriorityFeePerGas": max_priority_fee_per_gas,
            "gas": gas_limit,
            "nonce": nonce,
            "chainId": w3.eth.chain_id,
        }
    )
    return tx


def sign_and_send_tx(tx: dict, private_key: str) -> tuple[str, dict]:
    """트랜잭션 서명 → 전송 → receipt 대기.

    Returns:
        (tx_hash_hex, receipt_dict)
    """
    w3 = get_web3()
    signed = w3.eth.account.sign_transaction(tx, private_key)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    return tx_hash.hex(), dict(receipt)


def get_nonce(address: str) -> int:
    """주소의 현재 nonce를 반환."""
    w3 = get_web3()
    return w3.eth.get_transaction_count(Web3.to_checksum_address(address))
