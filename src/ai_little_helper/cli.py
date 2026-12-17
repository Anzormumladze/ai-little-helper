import argparse
import asyncio
import os
import subprocess
import sys
import tempfile

from . import devices, haiku, session
from .integrations import choose, connect_agent


def targets():
    results = {}
    if sys.platform == "darwin":
        try:
            for udid, name in devices.ios_list():
                results[f"iOS · {name!r} · {udid}"] = ("ios", udid)
        except (RuntimeError, OSError, subprocess.TimeoutExpired):
            print("iOS unavailable. Check Xcode and its simulator runtime.", file=sys.stderr)
    try:
        for name, _ in devices.android_list():
            results[f"Android · {name}"] = ("android", name)
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        print("Android unavailable. Check ANDROID_HOME and platform-tools.", file=sys.stderr)
    return results


def do_pair(args):
    if not args.platform and not args.target:
        options = targets()
        selected = choose("Choose the test device by number", list(options))
        platform, target = options[selected]
        print("The connected AI client can receive screenshots of this device for 30 minutes.")
        control = (
            choose("Choose access by number", ["Read only", "Control test device"]) == "Control test device"
        )
    elif args.platform and args.target:
        platform, target, control = args.platform, args.target, args.control
    else:
        raise ValueError("Pass both platform and device ID, or run ./helper pair.")
    print(session.pair(platform, target, control))
    print("Use ./helper unpair to revoke access immediately.")


def save(screen):
    session.prepare()
    with tempfile.NamedTemporaryFile(dir=session.STATE, delete=False) as out:
        out.write(screen.png)
    path = session.STATE / "latest.png"
    os.replace(out.name, path)
    print(screen.describe())
    print(path)


async def use_target(args):
    connection = session.Session()
    try:
        if args.command == "do":
            save(await connection.use(args.commands, args.frame))
        elif args.command == "look":
            save(await connection.use())
        else:
            provider = args.provider or haiku.selected()
            if not args.share:
                raise ValueError(
                    f"Pass --share to send one screenshot and goal to {haiku.PROVIDERS[provider]}. Usage may cost money."
                )
            print(
                f"Sending one screenshot and goal to {haiku.PROVIDERS[provider]} for paid inference.",
                flush=True,
            )

            screen = await connection.use()
            save(screen)
            line = await haiku.propose(screen, args.goal, provider=provider)
            print("Suggestion only. Review the screen before sending input.")
            print(f"./helper do {screen.frame} '{line}'")
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        prog="./helper", description="AI Little Helper · background computer use with Freefall"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "demo": "Run the offline cart demo",
        "permissions": "Ask macOS for Screen Recording and Accessibility for window mode",
        "windows": "List available macOS windows locally",
        "devices": "List running virtual devices",
        "serve": "Start the local stdio MCP server",
        "unpair": "Revoke target access and clear latest.png",
        "status": "Show pairing and time left",
        "look": "Save a local screenshot and show the frame ID",
    }
    for name, help_text in descriptions.items():
        sub.add_parser(name, help=help_text)
    agent = sub.add_parser("connect", help="Connect an assistant or show the MCP configuration")
    agent.add_argument("client", choices=["codex", "claude", "other"], nargs="?")
    web = sub.add_parser("web", help="Open a fresh headless browser for up to 30 minutes")
    web.add_argument("url")
    web.add_argument("--control", action="store_true", help="Allow browser input")
    pair = sub.add_parser("pair", help="Pair one virtual phone or macOS window for 30 minutes")
    pair.add_argument("platform", choices=["ios", "android", "mac"], nargs="?")
    pair.add_argument("target", nargs="?")
    pair.add_argument("--control", action="store_true", help="Allow input in this target")
    act = sub.add_parser("do", help="Act using a frame ID from look")
    act.add_argument("frame")
    act.add_argument("commands", nargs="+")
    provider = sub.add_parser("provider", help="Show or select the optional Haiku provider for this checkout")
    provider.add_argument("name", choices=haiku.PROVIDERS, nargs="?")
    provider.add_argument("--login", action="store_true", help="Start Anthropic CLI sign-in in your browser")
    plan = sub.add_parser("haiku", help="Optional paid Haiku next-step suggestion")
    plan.add_argument("--provider", choices=haiku.PROVIDERS, help="Override the saved provider once")
    plan.add_argument("goal")
    plan.add_argument(
        "--share", action="store_true", help="Send this screenshot and goal to the selected provider"
    )
    args = parser.parse_args()
    if args.command != "haiku":
        os.environ.pop("AI_LITTLE_HELPER_OPENROUTER_KEY", None)
        os.environ.pop("TAPHARBOR_OPENROUTER_KEY", None)
    try:
        match args.command:
            case "provider":
                haiku.configure(args.name, args.login)
            case "demo":
                asyncio.run(session.demo())
                print("PASS · Offline demo · 3 taps · Cart - 1 item. No device or API key used.")
            case "connect":
                connect_agent(args.client)
            case "serve":
                from .server import run

                run()
            case "web":
                from .web import start

                start(args.url, args.control)
            case "permissions":
                from .mac import invoke

                invoke("permissions")
                print("Check System Settings → Privacy & Security for the window helper.")
            case "windows":
                from .mac import windows

                windows()
            case "devices":
                print("\n".join(targets()) or "No running test devices.")
            case "pair":
                do_pair(args)
            case "status":
                print(session.status())
            case "unpair":
                session.unpair()
                print("Access revoked.")
            case _:
                asyncio.run(use_target(args))
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, f"Stopped. {exc}\n")
    except (KeyError, OSError, subprocess.SubprocessError, EOFError):
        parser.exit(1, "Stopped. Check your tools, target connection and file permissions.\n")


if __name__ == "__main__":
    main()
