# cross-forge-cli

CrossForge CLI — deploy tokens and create liquidity pools on CrossToken staging, entirely in Python.

## Install

```bash
cd forge-token/agent-harness
pip install -e .
```

## Quick Start

```bash
# Default (vendor auth + temp wallet → token deploy + pool auto-creation)
cross-forge-cli deploy "MyToken" "MTK" "A fun token" "https://example.com/img.png" "0x1234...abcd" game

# Client auth + user wallet (returns unsigned TX)
cross-forge-cli deploy --auth=client --wallet=user "MyToken" "MTK" "desc" "https://img.url" "0xWALLET" game

# JSON output
cross-forge-cli --json deploy "MyToken" "MTK" "desc" "url" "0xADDR" ai_agent

# Interactive REPL
cross-forge-cli
```

## Commands

| Command | Description |
|---------|-------------|
| `deploy` | Deploy token + create pool |
| `config show` | Show current CLIENT_KEY/SECRET |
| `config set <key> <value>` | Set CLIENT_KEY or CLIENT_SECRET |
| `history list` | List deployment history |
| `history show <addr>` | Show deployment details |
| `session status` | Show session status |

## Options

### deploy

| Option | Values | Default | Description |
|--------|--------|---------|-------------|
| `--auth` | `client`, `vendor` | `vendor` | Auth method |
| `--wallet` | `user`, `tmp` | `tmp` | Wallet type |

### Global

| Option | Description |
|--------|-------------|
| `--json` | JSON output mode |

## CLIENT_KEY / CLIENT_SECRET 발급

`--auth=client` 사용 시 필요. **CrossToken RampConsole**에서 발급:

1. https://cross-ramp-console.crosstoken.io 접속
2. 회원가입 / 로그인
3. 대시보드에서 API Key 발급 → CLIENT_KEY, CLIENT_SECRET 복사

설정 방법:

```bash
# 방법 1: 환경변수
export CLIENT_KEY=your_key
export CLIENT_SECRET=your_secret

# 방법 2: CLI config (영구 저장)
cross-forge-cli config set CLIENT_KEY your_key
cross-forge-cli config set CLIENT_SECRET your_secret

# 방법 3: .env 파일 (프로젝트 디렉토리)
echo "CLIENT_KEY=your_key" >> .env
echo "CLIENT_SECRET=your_secret" >> .env
```

> `--auth=vendor` (기본값) 사용 시에는 KEY 불필요 — 바로 사용 가능.

## Requirements

- Python 3.10+
- No Node.js needed
