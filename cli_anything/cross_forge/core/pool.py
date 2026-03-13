"""Pool Creation 모듈 — Forge DEX 유동성 풀 생성.

user wallet → unsigned TX 반환 (프론트엔드에서 서명)
tmp wallet  → signed TX 전송 + receipt 반환
EIP-1559 파라미터: maxFeePerGas=100gwei, maxPriorityFeePerGas=1gwei, 120% gas buffer
"""
import time

from cli_anything.cross_forge.utils.config import (
    GAS_BUFFER_PERCENT,
    MAX_FEE_PER_GAS_GWEI,
    MAX_PRIORITY_FEE_PER_GAS_GWEI,
    POOL_DEADLINE_SECONDS,
)
from cli_anything.cross_forge.utils.forge_backend import (
    build_pool_transaction,
    estimate_pool_gas,
    get_nonce,
    sign_and_send_tx,
)


def build_pool_tx(
    *,
    token_address: str,
    fee_recipient: str,
    private_key: str | None = None,
) -> dict:
    """Pool 생성 TX를 빌드한다.

    Args:
        token_address: 배포된 토큰 주소.
        fee_recipient: 수수료 수신자 주소 (user wallet address).
        private_key: 임시 지갑 private key (tmp wallet 시).
                     None이면 unsigned TX 반환.

    Returns:
        wallet=user: {"unsignedTx": {...}}
        wallet=tmp:  {"txHash": "0x...", "receipt": {...}}
    """
    deadline = int(time.time()) + POOL_DEADLINE_SECONDS

    max_fee = MAX_FEE_PER_GAS_GWEI * 10**9  # gwei → wei
    max_priority = MAX_PRIORITY_FEE_PER_GAS_GWEI * 10**9

    # from 주소 결정
    if private_key:
        from eth_account import Account

        acct = Account.from_key(private_key)
        from_address = acct.address
    else:
        from_address = fee_recipient

    # Gas 추정
    gas_estimate = estimate_pool_gas(
        token_address=token_address,
        fee_recipient=fee_recipient,
        deadline=deadline,
        from_address=from_address,
    )
    gas_limit = gas_estimate * GAS_BUFFER_PERCENT // 100

    if private_key is None:
        # unsigned TX 반환 (user wallet)
        tx = build_pool_transaction(
            token_address=token_address,
            fee_recipient=fee_recipient,
            deadline=deadline,
            from_address=from_address,
            gas_limit=gas_limit,
            max_fee_per_gas=max_fee,
            max_priority_fee_per_gas=max_priority,
            nonce=get_nonce(from_address),
        )
        # bigint → string 변환 (JSON 직렬화 호환)
        unsigned = {
            "to": tx["to"],
            "data": tx["data"].hex() if isinstance(tx["data"], bytes) else tx["data"],
            "from": tx["from"],
            "type": 2,
            "maxFeePerGas": str(max_fee),
            "maxPriorityFeePerGas": str(max_priority),
            "gasLimit": str(gas_limit),
        }
        return {"unsignedTx": unsigned}

    # signed TX 전송 (tmp wallet)
    tx = build_pool_transaction(
        token_address=token_address,
        fee_recipient=fee_recipient,
        deadline=deadline,
        from_address=from_address,
        gas_limit=gas_limit,
        max_fee_per_gas=max_fee,
        max_priority_fee_per_gas=max_priority,
        nonce=get_nonce(from_address),
    )

    tx_hash, receipt = sign_and_send_tx(tx, private_key)
    return {"txHash": tx_hash, "receipt": receipt}
