"""Unit tests for Forge Token Deployer core modules."""
import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ── deployer.py tests ─────────────────────────────────────────────────
class TestDeployer:
    """deploy_token() 함수 테스트."""

    @patch("cli_anything.cross_forge.core.deployer.post_deploy_api")
    def test_deploy_token_client_auth(self, mock_post):
        """client auth → API-Key 헤더 + client URL 사용."""
        from cli_anything.cross_forge.core.deployer import deploy_token

        mock_post.return_value = {"token_address": "0xABC123"}

        result = deploy_token(
            auth="client",
            token_name="TestToken",
            token_symbol="TT",
            token_description="desc",
            image_url="https://example.com/img.png",
            owner="0x" + "a" * 40,
            category="game",
            client_key="mykey",
            client_secret="mysecret",
        )

        assert result == "0xABC123"
        call_args = mock_post.call_args
        assert "API-Key mykey:mysecret" in call_args.kwargs["headers"]["Authorization"]
        assert "client" in call_args.kwargs["url"]

    @patch("cli_anything.cross_forge.core.deployer.post_deploy_api")
    def test_deploy_token_vendor_auth(self, mock_post):
        """vendor auth → vendor 필드 추가 + vendor URL 사용."""
        from cli_anything.cross_forge.core.deployer import deploy_token

        mock_post.return_value = {"token_address": "0xDEF456"}

        result = deploy_token(
            auth="vendor",
            token_name="VendorToken",
            token_symbol="VT",
            token_description="desc",
            image_url="https://example.com/img.png",
            owner="0x" + "b" * 40,
            category="ai_agent",
        )

        assert result == "0xDEF456"
        call_args = mock_post.call_args
        assert "vendor" in call_args.kwargs["payload"]
        assert "builder/mcp" in call_args.kwargs["url"]  # vendor URL
        assert "Authorization" not in call_args.kwargs["headers"]

    @patch("cli_anything.cross_forge.core.deployer.post_deploy_api")
    def test_deploy_token_http_error(self, mock_post):
        """HTTP 에러 → RuntimeError."""
        from cli_anything.cross_forge.core.deployer import deploy_token

        mock_post.side_effect = RuntimeError("HTTP 500: Server Error")

        with pytest.raises(RuntimeError, match="HTTP 500"):
            deploy_token(
                auth="vendor",
                token_name="T",
                token_symbol="T",
                token_description="d",
                image_url="url",
                owner="0x" + "c" * 40,
                category="game",
            )

    @patch("cli_anything.cross_forge.core.deployer.post_deploy_api")
    def test_deploy_token_api_code_error(self, mock_post):
        """API body code != 200 → RuntimeError."""
        from cli_anything.cross_forge.core.deployer import deploy_token

        mock_post.side_effect = RuntimeError("API Error: Duplicate symbol")

        with pytest.raises(RuntimeError, match="Duplicate symbol"):
            deploy_token(
                auth="vendor",
                token_name="T",
                token_symbol="DUP",
                token_description="d",
                image_url="url",
                owner="0x" + "d" * 40,
                category="game",
            )

    def test_deploy_token_missing_credentials(self):
        """client auth + 누락 자격증명 → ValueError."""
        from cli_anything.cross_forge.core.deployer import deploy_token

        with pytest.raises(ValueError, match="CLIENT_KEY"):
            deploy_token(
                auth="client",
                token_name="T",
                token_symbol="T",
                token_description="d",
                image_url="url",
                owner="0x" + "e" * 40,
                category="game",
                client_key=None,
                client_secret=None,
            )


# ── pool.py tests ─────────────────────────────────────────────────────
class TestPool:
    """build_pool_tx() 함수 테스트."""

    @patch("cli_anything.cross_forge.core.pool.get_nonce", return_value=0)
    @patch("cli_anything.cross_forge.core.pool.build_pool_transaction")
    @patch("cli_anything.cross_forge.core.pool.estimate_pool_gas", return_value=100000)
    def test_build_pool_tx_unsigned(self, mock_gas, mock_build, mock_nonce):
        """user wallet → unsigned TX 반환."""
        from cli_anything.cross_forge.core.pool import build_pool_tx

        mock_build.return_value = {
            "to": "0xRouter",
            "data": b"\x00\x01",
            "from": "0xUser",
        }

        result = build_pool_tx(
            token_address="0x" + "1" * 40,
            fee_recipient="0x" + "2" * 40,
            private_key=None,
        )

        assert "unsignedTx" in result
        assert result["unsignedTx"]["type"] == 2
        assert result["unsignedTx"]["maxFeePerGas"] == str(100 * 10**9)
        assert result["unsignedTx"]["maxPriorityFeePerGas"] == str(1 * 10**9)

    @patch("cli_anything.cross_forge.core.pool.sign_and_send_tx")
    @patch("cli_anything.cross_forge.core.pool.get_nonce", return_value=0)
    @patch("cli_anything.cross_forge.core.pool.build_pool_transaction")
    @patch("cli_anything.cross_forge.core.pool.estimate_pool_gas", return_value=100000)
    def test_build_pool_tx_signed(self, mock_gas, mock_build, mock_nonce, mock_send):
        """tmp wallet → txHash + receipt 반환."""
        from eth_account import Account

        from cli_anything.cross_forge.core.pool import build_pool_tx

        mock_build.return_value = {"to": "0xR", "data": b"", "from": "0xT"}
        mock_send.return_value = ("0xTXHASH", {"status": 1, "blockNumber": 42})

        acct = Account.create()
        result = build_pool_tx(
            token_address="0x" + "1" * 40,
            fee_recipient="0x" + "2" * 40,
            private_key=acct.key.hex(),
        )

        assert "txHash" in result
        assert result["receipt"]["status"] == 1

    @patch("cli_anything.cross_forge.core.pool.get_nonce", return_value=0)
    @patch("cli_anything.cross_forge.core.pool.build_pool_transaction")
    @patch("cli_anything.cross_forge.core.pool.estimate_pool_gas", return_value=200000)
    def test_pool_tx_gas_buffer(self, mock_gas, mock_build, mock_nonce):
        """120% gas buffer 적용."""
        from cli_anything.cross_forge.core.pool import build_pool_tx

        mock_build.return_value = {"to": "0xR", "data": b"", "from": "0xU"}

        result = build_pool_tx(
            token_address="0x" + "1" * 40,
            fee_recipient="0x" + "2" * 40,
            private_key=None,
        )

        # 200000 * 120 / 100 = 240000
        assert result["unsignedTx"]["gasLimit"] == str(240000)


# ── history.py tests ──────────────────────────────────────────────────
class TestHistory:
    """배포 이력 관리 테스트."""

    @pytest.fixture(autouse=True)
    def setup_tmp_history(self, tmp_path, monkeypatch):
        """임시 이력 디렉토리 사용."""
        monkeypatch.setattr(
            "cli_anything.cross_forge.core.history.HISTORY_DIR",
            tmp_path / "history",
        )

    def test_save_and_list(self):
        """이력 저장 후 list 반환."""
        from cli_anything.cross_forge.core.history import (
            list_deployments,
            save_deployment,
        )

        save_deployment(
            token_name="T1",
            token_symbol="TT1",
            token_address="0x" + "a" * 40,
            auth="vendor",
            wallet="tmp",
            category="game",
            trade_link="https://example.com",
        )

        deps = list_deployments()
        assert len(deps) == 1
        assert deps[0]["token_symbol"] == "TT1"

    def test_get_deployment(self):
        """토큰 주소로 이력 조회."""
        from cli_anything.cross_forge.core.history import (
            get_deployment,
            save_deployment,
        )

        addr = "0x" + "b" * 40
        save_deployment(
            token_name="T2",
            token_symbol="TT2",
            token_address=addr,
            auth="client",
            wallet="user",
            category="ai_agent",
            trade_link="https://example.com",
        )

        dep = get_deployment(addr)
        assert dep is not None
        assert dep["token_name"] == "T2"
        assert dep["auth"] == "client"

    def test_get_nonexistent(self):
        """없는 주소 → None."""
        from cli_anything.cross_forge.core.history import get_deployment

        assert get_deployment("0x" + "f" * 40) is None

    def test_delete_deployment(self):
        """이력 삭제."""
        from cli_anything.cross_forge.core.history import (
            delete_deployment,
            get_deployment,
            save_deployment,
        )

        addr = "0x" + "c" * 40
        save_deployment(
            token_name="T3",
            token_symbol="TT3",
            token_address=addr,
            auth="vendor",
            wallet="tmp",
            category="game",
            trade_link="https://example.com",
        )

        assert delete_deployment(addr) is True
        assert get_deployment(addr) is None

    def test_no_private_key_in_record(self):
        """이력에 private key 미포함."""
        from cli_anything.cross_forge.core.history import (
            get_deployment,
            save_deployment,
        )

        addr = "0x" + "d" * 40
        save_deployment(
            token_name="T4",
            token_symbol="TT4",
            token_address=addr,
            auth="vendor",
            wallet="tmp",
            category="game",
            trade_link="https://example.com",
        )

        dep = get_deployment(addr)
        record_str = json.dumps(dep)
        assert "private" not in record_str.lower()
        assert "key" not in [k.lower() for k in dep.keys() if "key" in k.lower()]


# ── config.py tests ───────────────────────────────────────────────────
class TestConfig:
    """환경변수/config 로드 테스트."""

    def test_env_credentials(self, monkeypatch):
        """환경변수에서 자격증명 로드."""
        monkeypatch.setenv("CLIENT_KEY", "envkey")
        monkeypatch.setenv("CLIENT_SECRET", "envsecret")

        from cli_anything.cross_forge.utils.config import get_client_credentials

        key, secret = get_client_credentials()
        assert key == "envkey"
        assert secret == "envsecret"

    def test_config_file_credentials(self, tmp_path, monkeypatch):
        """config.json에서 자격증명 로드."""
        monkeypatch.delenv("CLIENT_KEY", raising=False)
        monkeypatch.delenv("CLIENT_SECRET", raising=False)

        config_file = tmp_path / "config.json"
        config_file.write_text(
            json.dumps({"CLIENT_KEY": "filekey", "CLIENT_SECRET": "filesecret"})
        )
        monkeypatch.setattr(
            "cli_anything.cross_forge.utils.config.CONFIG_FILE", config_file
        )

        from cli_anything.cross_forge.utils.config import get_client_credentials

        key, secret = get_client_credentials()
        assert key == "filekey"
        assert secret == "filesecret"

    def test_env_priority(self, tmp_path, monkeypatch):
        """환경변수가 config.json보다 우선."""
        monkeypatch.setenv("CLIENT_KEY", "envkey")
        monkeypatch.setenv("CLIENT_SECRET", "envsecret")

        config_file = tmp_path / "config.json"
        config_file.write_text(
            json.dumps({"CLIENT_KEY": "filekey", "CLIENT_SECRET": "filesecret"})
        )
        monkeypatch.setattr(
            "cli_anything.cross_forge.utils.config.CONFIG_FILE", config_file
        )

        from cli_anything.cross_forge.utils.config import get_client_credentials

        key, secret = get_client_credentials()
        assert key == "envkey"
        assert secret == "envsecret"
