"""main.py — Entry point for the Informant news brief."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

from dotenv import load_dotenv

from fetch_news import fetch_articles, fetch_stock_articles
from generate_brief import generate_html_brief
from send_email import send_email


def load_config(config_path: Path) -> dict:
    with config_path.open() as f:
        return json.load(f)


def install_schedules(config: dict, config_path: Path) -> None:
    """Generate and load launchd plists for every group that has a send_time."""
    python = sys.executable
    main_py = str(config_path.parent / "main.py")
    work_dir = str(config_path.parent)
    launch_agents = Path.home() / "Library" / "LaunchAgents"
    launch_agents.mkdir(exist_ok=True)

    for group_name, group in config.get("groups", {}).items():
        send_time = group.get("send_time")
        if not send_time:
            print(f"  Skipping '{group_name}' — no send_time configured.")
            continue

        hour, minute = (int(p) for p in send_time.split(":"))
        weekdays_only = group.get("weekdays_only", False)
        label = f"com.informant.{group_name}"
        plist_name = f"{label}.plist"
        plist_path = launch_agents / plist_name

        # Build the StartCalendarInterval block.
        # Weekday values: 1=Monday … 5=Friday (0 and 6 are Sunday/Saturday).
        if weekdays_only:
            schedule_xml = "        <key>StartCalendarInterval</key>\n        <array>\n"
            for day in range(1, 6):
                schedule_xml += (
                    f"            <dict>\n"
                    f"                <key>Weekday</key><integer>{day}</integer>\n"
                    f"                <key>Hour</key><integer>{hour}</integer>\n"
                    f"                <key>Minute</key><integer>{minute}</integer>\n"
                    f"            </dict>\n"
                )
            schedule_xml += "        </array>"
        else:
            schedule_xml = (
                f"        <key>StartCalendarInterval</key>\n"
                f"        <dict>\n"
                f"            <key>Hour</key><integer>{hour}</integer>\n"
                f"            <key>Minute</key><integer>{minute}</integer>\n"
                f"        </dict>"
            )

        plist_content = dedent(f"""\
            <?xml version="1.0" encoding="UTF-8"?>
            <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
              "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
            <plist version="1.0">
            <dict>
                <key>Label</key>
                <string>{label}</string>
                <key>ProgramArguments</key>
                <array>
                    <string>{python}</string>
                    <string>{main_py}</string>
                    <string>--group</string>
                    <string>{group_name}</string>
                </array>
            {schedule_xml}
                <key>EnvironmentVariables</key>
                <dict>
                    <key>PATH</key>
                    <string>{os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}</string>
                </dict>
                <key>WorkingDirectory</key>
                <string>{work_dir}</string>
                <key>StandardOutPath</key>
                <string>/tmp/{label}.log</string>
                <key>StandardErrorPath</key>
                <string>/tmp/{label}.error.log</string>
                <key>KeepAlive</key>
                <false/>
            </dict>
            </plist>
        """)

        # Unload any existing job before rewriting the plist
        subprocess.run(["launchctl", "unload", str(plist_path)],
                       capture_output=True)

        plist_path.write_text(plist_content)
        result = subprocess.run(["launchctl", "load", str(plist_path)],
                                capture_output=True, text=True)

        schedule_desc = f"{send_time} {'Mon–Fri' if weekdays_only else 'daily'}"
        if result.returncode == 0:
            print(f"  ✓ '{group_name}' scheduled at {schedule_desc} ({plist_path})")
        else:
            print(f"  ✗ '{group_name}' failed to load: {result.stderr.strip()}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate and send a personalised news brief."
    )
    parser.add_argument(
        "--group",
        default="morning",
        help="Which config group to run (default: morning).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the generated HTML to stdout instead of sending an email.",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Generate and install launchd plists from send_time in config.json, then exit.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).parent / "config.json",
        help="Path to the config file (default: config.json next to main.py).",
    )
    args = parser.parse_args()

    load_dotenv()
    config = load_config(args.config)

    if args.install:
        print("Installing launchd schedules from config.json…")
        install_schedules(config, args.config)
        sys.exit(0)

    groups = config.get("groups", {})

    if args.group not in groups:
        print(f"Error: group '{args.group}' not found in config. "
              f"Available groups: {', '.join(groups)}")
        sys.exit(1)

    group = groups[args.group]
    topics: list[str] = group["topics"]
    tickers: list[str] = group.get("tickers", [])
    subject: str = group.get("email_subject", "Your Brief")
    recipient: str = config["recipient_email"]
    articles_per_topic: int = config.get("articles_per_topic", 3)
    articles_per_ticker: int = group.get("articles_per_ticker", 2)
    sources: list[str] = config.get("preferred_sources", [])

    if tickers:
        print(f"[{args.group}] Fetching articles for {len(topics)} topic(s) "
              f"and {len(tickers)} ticker(s)…")
        articles_by_topic = fetch_articles(topics, articles_per_topic, sources)
        articles_by_topic.update(
            fetch_stock_articles(tickers, articles_per_ticker, sources)
        )
    else:
        print(f"[{args.group}] Fetching articles for {len(topics)} topic(s)…")
        articles_by_topic = fetch_articles(topics, articles_per_topic, sources)

    total = sum(len(v) for v in articles_by_topic.values())
    print(f"Fetched {total} article(s) in total. Generating brief with Claude…")

    html = generate_html_brief(articles_by_topic, subject)

    if args.dry_run:
        print("\n" + "=" * 60)
        print(f"DRY RUN [{args.group}] — HTML email preview:")
        print("=" * 60 + "\n")
        print(html)
        sys.exit(0)

    sender_name: str = config.get("sender_name", "Informant")
    send_email(html, recipient=recipient, subject=subject, sender_name=sender_name)


if __name__ == "__main__":
    main()
