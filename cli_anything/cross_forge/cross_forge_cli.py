"""CrossForge CLI — Click 기반 메인 엔트리."""
import json
import sys
import time

import click

from cli_anything.cross_forge.utils.config import (
    VALID_CATEGORIES,
    get_client_credentials,
)


# ── 글로벌 컨텍스트 ──────────────────────────────────────────────────
class _Ctx:
    """Click context에 공유되는 상태."""

    def __init__(self):
        self.json_mode: bool = False


pass_ctx = click.make_pass_decorator(_Ctx, ensure=True)


def _output(ctx: _Ctx, data: dict, human: str):
    """JSON / human 분기 출력."""
    if ctx.json_mode:
        click.echo(json.dumps(data, indent=2, default=str))
    else:
        click.echo(human)


def _err(msg: str, code: int = 1):
    """에러 출력 후 종료."""
    click.echo(f"Error: {msg}", err=True)
    sys.exit(code)


# ── Root Group ────────────────────────────────────────────────────────
@click.group(invoke_without_command=True)
@click.option("--json", "json_mode", is_flag=True, help="JSON 출력 모드")
@click.pass_context
def cli(click_ctx, json_mode: bool):
    """CrossForge CLI — deploy tokens on CrossToken staging."""
    ctx = click_ctx.ensure_object(_Ctx)
    ctx.json_mode = json_mode
    if click_ctx.invoked_subcommand is None:
        _repl(ctx)


# ── deploy ────────────────────────────────────────────────────────────
@cli.command()
@click.argument("name")
@click.argument("symbol")
@click.argument("description")
@click.argument("image_url")
@click.argument("wallet_address")
@click.argument("category", type=click.Choice(VALID_CATEGORIES, case_sensitive=False))
@click.option(
    "--auth",
    type=click.Choice(["client", "vendor"], case_sensitive=False),
    default="vendor",
    show_default=True,
    help="인증 방식 (client: API-Key, vendor: 무설정)",
)
@click.option(
    "--wallet",
    type=click.Choice(["user", "tmp"], case_sensitive=False),
    default="tmp",
    show_default=True,
    help="지갑 유형 (user: unsigned TX 반환, tmp: pool 자동 생성)",
)
@pass_ctx
def deploy(ctx, name, symbol, description, image_url, wallet_address, category, auth, wallet):
    """토큰 배포 + (tmp wallet 시) 풀 자동 생성."""
    import re

    from cli_anything.cross_forge.core.deployer import deploy_token
    from cli_anything.cross_forge.core.history import save_deployment
    from cli_anything.cross_forge.core.pool import build_pool_tx
    from cli_anything.cross_forge.utils.config import TRADE_URL

    # 주소 검증
    if not re.match(r"^0x[0-9a-fA-F]{40}$", wallet_address):
        _err("Invalid wallet address format.")

    # client auth → 자격증명 확인
    client_key, client_secret = None, None
    if auth == "client":
        client_key, client_secret = get_client_credentials()
        if not client_key or not client_secret:
            _err("CLIENT_KEY and CLIENT_SECRET are required for --auth=client. Set via .env or 'config set'.")

    auth_label = "ClientKey" if auth == "client" else "Vendor"
    wallet_label = "User Wallet" if wallet == "user" else "Temp Wallet"

    if not ctx.json_mode:
        click.echo(f"\n[{auth_label} + {wallet_label}] Starting token deployment\n")

    # tmp wallet → 임시 지갑 생성
    tmp_account = None
    owner = wallet_address
    if wallet == "tmp":
        from eth_account import Account

        tmp_account = Account.create()
        owner = tmp_account.address
        if not ctx.json_mode:
            click.echo(f"Temp wallet created: {owner}\n")

    # 1) Token deploy
    if not ctx.json_mode:
        click.echo("Deploying token...\n")

    token_address = deploy_token(
        auth=auth,
        token_name=name,
        token_symbol=symbol,
        token_description=description,
        image_url=image_url,
        owner=owner,
        category=category,
        client_key=client_key,
        client_secret=client_secret,
    )

    if not ctx.json_mode:
        click.echo("Token deployed!")
        click.echo(f"  Token Name: {name} ({symbol})")
        click.echo(f"  Token Address: {token_address}\n")

    trade_link = f"{TRADE_URL}/{token_address}"

    # 2) Pool creation
    if wallet == "user":
        if not ctx.json_mode:
            click.echo("Generating unsigned TX for Forge pool creation...\n")

        result = build_pool_tx(
            token_address=token_address,
            fee_recipient=wallet_address,
            private_key=None,
        )

        output = {
            "tokenAddress": token_address,
            "tradeLink": trade_link,
            "unsignedTx": result["unsignedTx"],
        }

        if ctx.json_mode:
            click.echo(json.dumps(output, indent=2, default=str))
        else:
            click.echo("Unsigned Transaction for Forge pool creation:")
            click.echo(json.dumps(output, indent=2, default=str))
            click.echo(
                "\nSign the above unsignedTx with the user's wallet on the frontend."
            )
            click.echo(
                "The trade link will only be accessible after the pool TX succeeds.\n"
            )

    else:
        # tmp wallet → 1초 대기 후 pool 생성
        time.sleep(1)

        if not ctx.json_mode:
            click.echo("Creating Forge pool...\n")

        result = build_pool_tx(
            token_address=token_address,
            fee_recipient=wallet_address,
            private_key=tmp_account.key.hex(),
        )

        success = result["receipt"]["status"] == 1
        output = {
            "poolCreated": success,
            "tokenAddress": token_address,
            "tradeLink": trade_link if success else None,
            "txHash": result["txHash"],
            "blockNumber": result["receipt"]["blockNumber"],
        }

        if ctx.json_mode:
            click.echo(json.dumps(output, indent=2, default=str))
        else:
            if success:
                click.echo("Forge pool created!\n")
                click.echo(f"  Token Name: {name} ({symbol})")
                click.echo(f"  Token Address: {token_address}")
                click.echo(f"  Trade Link: {trade_link}\n")
            else:
                click.echo("Forge pool creation failed!\n")
                click.echo(f"  Token Address: {token_address}")
                click.echo(f"  TX Hash: {result['txHash']}\n")

    # 이력 저장
    save_deployment(
        token_name=name,
        token_symbol=symbol,
        token_address=token_address,
        auth=auth,
        wallet=wallet,
        category=category,
        trade_link=trade_link,
    )


# ── config ────────────────────────────────────────────────────────────
@cli.group()
@pass_ctx
def config(ctx):
    """CLIENT_KEY/SECRET 설정 관리."""
    pass


@config.command("show")
@pass_ctx
def config_show(ctx):
    """현재 설정 표시."""
    from cli_anything.cross_forge.utils.config import CONFIG_FILE

    key, secret = get_client_credentials()
    if key:
        masked_key = key[:4] + "****" + key[-4:] if len(key) > 8 else "****"
        masked_secret = "****"
    else:
        masked_key, masked_secret = "(not set)", "(not set)"

    data = {
        "CLIENT_KEY": masked_key,
        "CLIENT_SECRET": masked_secret,
        "config_file": str(CONFIG_FILE),
    }

    _output(ctx, data, "\n".join(f"  {k}: {v}" for k, v in data.items()))


@config.command("set")
@click.argument("key", type=click.Choice(["CLIENT_KEY", "CLIENT_SECRET"], case_sensitive=True))
@click.argument("value")
@pass_ctx
def config_set(ctx, key, value):
    """CLIENT_KEY 또는 CLIENT_SECRET 설정."""
    from cli_anything.cross_forge.utils.config import CONFIG_DIR, CONFIG_FILE

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    existing = {}
    if CONFIG_FILE.exists():
        existing = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

    existing[key] = value
    CONFIG_FILE.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    _output(ctx, {"status": "ok", "key": key}, f"  {key} saved to {CONFIG_FILE}")


# ── history ───────────────────────────────────────────────────────────
@cli.group()
@pass_ctx
def history(ctx):
    """배포 이력 관리."""
    pass


@history.command("list")
@pass_ctx
def history_list(ctx):
    """배포 이력 조회."""
    from cli_anything.cross_forge.core.history import list_deployments

    deployments = list_deployments()

    if ctx.json_mode:
        click.echo(json.dumps(deployments, indent=2, default=str))
        return

    if not deployments:
        click.echo("  No deployments found.")
        return

    for d in deployments:
        click.echo(
            f"  {d['timestamp']}  {d['token_symbol']:<8}  {d['token_address']}  {d['auth']}/{d['wallet']}"
        )


@history.command("show")
@click.argument("token_address")
@pass_ctx
def history_show(ctx, token_address):
    """특정 배포 상세 조회."""
    from cli_anything.cross_forge.core.history import get_deployment

    dep = get_deployment(token_address)
    if dep is None:
        _err(f"Deployment not found: {token_address}")

    _output(ctx, dep, json.dumps(dep, indent=2, default=str))


# ── session ───────────────────────────────────────────────────────────
@cli.group()
@pass_ctx
def session(ctx):
    """세션 관리."""
    pass


@session.command("status")
@pass_ctx
def session_status(ctx):
    """현재 세션 상태."""
    from cli_anything.cross_forge.core.history import list_deployments

    deps = list_deployments()
    data = {"total_deployments": len(deps)}

    _output(ctx, data, f"  Total deployments: {len(deps)}")


# ── REPL ──────────────────────────────────────────────────────────────
def _repl(ctx: _Ctx):
    """대화형 REPL 모드."""
    from cli_anything.cross_forge.utils.repl_skin import ReplSkin

    skin = ReplSkin("cross_forge", version="1.0.0")
    skin.print_banner()

    pt_session = skin.create_prompt_session()

    skin.help(
        {
            "deploy": "Deploy token + create pool",
            "config show": "Show current configuration",
            "config set": "Set CLIENT_KEY or CLIENT_SECRET",
            "history list": "List deployment history",
            "history show": "Show deployment details",
            "session status": "Show session status",
            "help": "Show this help",
            "quit": "Exit REPL",
        }
    )

    while True:
        try:
            line = skin.get_input(pt_session)
        except (EOFError, KeyboardInterrupt):
            break

        if not line:
            continue

        if line.lower() in ("quit", "exit", "q"):
            break

        if line.lower() == "help":
            skin.help(
                {
                    "deploy": "Deploy token + create pool",
                    "config show": "Show current configuration",
                    "config set": "Set CLIENT_KEY or CLIENT_SECRET",
                    "history list": "List deployment history",
                    "history show": "Show deployment details",
                    "session status": "Show session status",
                    "help": "Show this help",
                    "quit": "Exit REPL",
                }
            )
            continue

        # REPL에서는 Click에게 args를 넘긴다
        args = line.split()
        try:
            cli.main(args=args, standalone_mode=False)
        except SystemExit:
            pass
        except click.UsageError as e:
            skin.error(str(e))
        except Exception as e:
            skin.error(str(e))

    skin.print_goodbye()


# ── main ──────────────────────────────────────────────────────────────
def main():
    """엔트리 포인트."""
    cli()


if __name__ == "__main__":
    main()
