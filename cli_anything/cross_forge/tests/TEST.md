# Forge Token Deployer — Test Plan

## Unit Tests (`test_core.py`)

### deployer.py
- `test_deploy_token_client_auth`: client auth → `API-Key key:secret` 헤더 검증
- `test_deploy_token_vendor_auth`: vendor auth → payload에 `vendor` 필드 검증
- `test_deploy_token_http_error`: HTTP 에러 → RuntimeError
- `test_deploy_token_api_code_error`: body code != 200 → RuntimeError
- `test_deploy_token_missing_credentials`: client auth + 누락 자격증명 → ValueError

### pool.py
- `test_build_pool_tx_unsigned`: user wallet → unsigned TX dict 반환
- `test_build_pool_tx_signed`: tmp wallet → txHash + receipt 반환
- `test_pool_tx_eip1559_params`: maxFeePerGas/maxPriorityFeePerGas 값 검증
- `test_pool_tx_gas_buffer`: 120% gas buffer 적용 검증

### history.py
- `test_save_and_list`: 이력 저장 후 list 반환 확인
- `test_get_deployment`: 토큰 주소로 이력 조회
- `test_get_nonexistent`: 없는 주소 → None 반환
- `test_delete_deployment`: 이력 삭제 검증
- `test_no_private_key_in_record`: 이력에 private key 미포함 확인

### config.py
- `test_env_credentials`: 환경변수에서 자격증명 로드
- `test_config_file_credentials`: config.json에서 자격증명 로드
- `test_env_priority`: 환경변수가 config.json보다 우선

## E2E Tests (`test_full_e2e.py`)

### CLI Subprocess Tests
- `test_help_output`: `--help` 출력 → Commands 목록 포함
- `test_deploy_help`: `deploy --help` → --auth/--wallet 옵션 표시
- `test_json_config_show`: `--json config show` → valid JSON
- `test_json_history_list`: `--json history list` → empty array
- `test_invalid_address`: deploy 시 잘못된 주소 → 에러

## 실행 방법

```bash
cd forge-token/agent-harness
pip install -e .
pytest -v --tb=short
```
