"""E2E tests — subprocess로 CLI 실행 검증."""
import json
import subprocess
import sys

import pytest


def _run_cli(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    """cross-forge-cli를 subprocess로 실행."""
    cmd = [sys.executable, "-m", "cli_anything.cross_forge", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=10,
        check=check,
    )


class TestCLIHelp:
    """--help 출력 검증."""

    def test_help_output(self):
        """root --help → Commands 목록 포함."""
        result = _run_cli("--help")
        assert result.returncode == 0
        assert "deploy" in result.stdout
        assert "config" in result.stdout
        assert "history" in result.stdout
        assert "session" in result.stdout

    def test_deploy_help(self):
        """deploy --help → --auth/--wallet 옵션 표시."""
        result = _run_cli("deploy", "--help")
        assert result.returncode == 0
        assert "--auth" in result.stdout
        assert "--wallet" in result.stdout
        assert "client" in result.stdout
        assert "vendor" in result.stdout
        assert "user" in result.stdout
        assert "tmp" in result.stdout


class TestCLIJSON:
    """--json 출력 모드 검증."""

    def test_json_config_show(self):
        """--json config show → valid JSON 출력."""
        result = _run_cli("--json", "config", "show")
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert "CLIENT_KEY" in data
        assert "CLIENT_SECRET" in data

    def test_json_history_list(self):
        """--json history list → 빈 배열."""
        result = _run_cli("--json", "history", "list")
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert isinstance(data, list)


class TestCLIValidation:
    """입력 검증 테스트."""

    def test_invalid_address(self):
        """잘못된 주소 형식 → 에러."""
        result = _run_cli(
            "deploy",
            "TestToken",
            "TT",
            "desc",
            "https://example.com/img.png",
            "invalid-address",
            "game",
            check=False,
        )
        assert result.returncode != 0

    def test_invalid_category(self):
        """잘못된 카테고리 → 에러."""
        result = _run_cli(
            "deploy",
            "TestToken",
            "TT",
            "desc",
            "https://example.com/img.png",
            "0x" + "a" * 40,
            "invalid_category",
            check=False,
        )
        assert result.returncode != 0

    def test_missing_args(self):
        """인자 부족 → 에러."""
        result = _run_cli("deploy", "OnlyName", check=False)
        assert result.returncode != 0
