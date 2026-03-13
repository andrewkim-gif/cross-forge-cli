# Skill (.md) vs cross-forge-cli (Python CLI) 비교

## 한눈에 보기

| | Skill (SKILL.md) | cross-forge-cli |
|---|---|---|
| **실행 방식** | AI Agent가 .md 읽고 → JS 파일 생성 → `npm install` → `node` 실행 | `pip install` → `cross-forge-cli deploy ...` 바로 실행 |
| **의존성** | Node.js + npm + ethers.js | Python 3.10+ (Node.js 불필요) |
| **설치** | 매번 파일 생성 + `npm install` (30초+) | `pip install -e .` 한 번 (이후 즉시 사용) |
| **사용자** | AI Agent (Claude, GPT 등) | 사람 또는 스크립트 |
| **인터페이스** | 없음 (Agent가 직접 코드 실행) | CLI 커맨드 + REPL + JSON 출력 |
| **에러 처리** | Agent가 stdout 파싱 | 구조화된 에러 메시지 + exit code |
| **이력 관리** | 없음 | `~/.cross-forge-cli/history/` 자동 저장 |
| **설정 관리** | `.env` 수동 편집 | `cross-forge-cli config set` 커맨드 |

## 상세 비교

### 1. 설치 & 실행

**Skill (기존)**
```bash
# Agent가 매번 수행하는 과정:
# 1. SKILL.md 읽기
# 2. deploy-token.js 파일 생성
# 3. package.json 파일 생성
# 4. npm install (ethers, dotenv 설치)
# 5. node deploy-token.js --auth=vendor --wallet=tmp "MyToken" ...
```

**cross-forge-cli (신규)**
```bash
# 최초 1회
pip install -e .

# 이후 바로 사용
cross-forge-cli deploy "MyToken" "MTK" "desc" "url" "0xADDR" game
```

### 2. 사용자 경험

**Skill**: AI Agent 전용. 사람이 직접 쓰기 어려움 (매번 파일 생성 필요).

**cross-forge-cli**:
- `--help`로 커맨드 확인
- Tab 자동완성 (REPL 모드)
- `--json`으로 스크립트 연동
- 입력값 검증 + 명확한 에러 메시지
- 대화형 REPL 모드 지원

### 3. 기능 비교

| 기능 | Skill | cross-forge-cli |
|------|-------|----------------|
| Token Deploy | O | O |
| Pool Creation | O | O |
| client/vendor auth | O | O |
| user/tmp wallet | O | O |
| EIP-1559 TX | O | O |
| 배포 이력 저장 | X | O (`history list/show`) |
| Config 관리 CLI | X | O (`config set/show`) |
| JSON 출력 모드 | X (stdout 파싱) | O (`--json`) |
| REPL 대화형 | X | O |
| 입력값 검증 | 기본 | 주소 형식, 카테고리 등 검증 |
| python -m 실행 | X | O |

### 4. 아키텍처

**Skill**: 단일 JS 파일 (317줄) — 모든 로직이 하나의 파일에.

**cross-forge-cli**: 모듈 분리
```
cli_anything/cross_forge/
├── cross_forge_cli.py      # CLI 커맨드 정의
├── core/
│   ├── deployer.py          # Deploy API 호출
│   ├── pool.py              # Pool TX 빌드
│   └── history.py           # 이력 관리
└── utils/
    ├── config.py             # 상수/설정
    ├── forge_backend.py      # HTTP + Web3 (단일 네트워크 접점)
    └── repl_skin.py          # REPL UI
```

### 5. 테스트

**Skill**: 테스트 없음.

**cross-forge-cli**: 23개 테스트 (unit + E2E)
- deployer: auth 분기, 에러 처리, 이중 검증
- pool: unsigned/signed, gas buffer
- history: CRUD, private key 미포함 보장
- CLI: help, JSON 출력, 입력 검증

### 6. 언제 뭘 쓰나?

| 상황 | 추천 |
|------|------|
| AI Agent에서 토큰 배포 자동화 | Skill (.md) |
| 사람이 터미널에서 직접 배포 | cross-forge-cli |
| CI/CD 파이프라인에서 배포 | cross-forge-cli (`--json`) |
| 배포 이력 추적 필요 | cross-forge-cli |
| Node.js 없는 환경 | cross-forge-cli |
| 빠른 프로토타이핑 (Agent 기반) | Skill (.md) |
