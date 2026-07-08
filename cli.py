#!/usr/bin/env python3
"""PTTM board controller — thin CLI front-end over PTTMClient.

Run from inside the pttm_api folder:
    python cli.py manual 512
    python cli.py auto data.csv
    python cli.py settings --column v2_2 --scale-batch 64 --end-row 120000
    python cli.py stop
    python cli.py shell           # persistent session; see async logs live
"""
import argparse
import logging
import shlex
import sys
import threading

import serial

from client import PTTMClient

PORT = "/dev/ttyACM0"
BAUD = 115200

# Maps a settings subcommand flag (args attribute) -> protobuf field name.
# Only flags the user actually passes get sent to the device.
SETTINGS_FIELDS = {
    "column":        "target_column_name",
    "scale_batch":   "scale_batch",
    "batch_size":    "batch_size",
    "row_delay":     "row_delay_ms",
    "file_delay":    "file_delay",
    "start_row":     "start_row",
    "end_row":       "end_row",
    "column_amount": "column_amount",
}


# ---------------------------------------------------------------------------
# Response printing
# ---------------------------------------------------------------------------

def format_response(resp) -> str:
    """One response frame -> a printable line."""
    which = resp.WhichOneof("response_type")      # topic 18 — which oneof arm
    if which == "log":
        return f"[LOG] {resp.log.text}"
    if which == "ack":
        return f"[ACK] {'OK' if resp.ack.success else 'FAIL'}"
    return "[RX] empty/unknown response"


def print_responses(board: PTTMClient) -> None:
    """Drain and print everything the device sends until it goes quiet."""
    for resp in board.read_responses():           # topic 21 — generator
        print(format_response(resp))


# ---------------------------------------------------------------------------
# Command dispatch (shared by one-shot and shell modes)
# ---------------------------------------------------------------------------

def collect_settings(args: argparse.Namespace) -> dict:
    """Build {proto_field: value} from only the settings flags that were given."""
    changes = {}
    for arg_name, proto_field in SETTINGS_FIELDS.items():
        value = getattr(args, arg_name, None)      # topic 9 — getattr with default
        if value is not None:
            changes[proto_field] = value
    return changes


def dispatch(board: PTTMClient, args: argparse.Namespace) -> None:
    """Send the action described by `args` to the board (no reading here)."""
    if args.command == "manual":
        print(f"Manual: resistance={args.resistance}")
        board.manual(args.resistance)
    elif args.command == "stop":
        print("Stop: manual resistance=0")
        board.stop()
    elif args.command == "auto":
        print(f"Auto: file='{args.filename}'")
        board.auto(args.filename)
    elif args.command == "settings":
        changes = collect_settings(args)
        if not changes:
            print("No settings provided — nothing sent.")
            return
        print(f"Settings: {changes}")
        board.settings(**changes)                  # topic 7 — **dict unpacking


# ---------------------------------------------------------------------------
# Interactive shell — persistent session
# ---------------------------------------------------------------------------

def run_shell(board: PTTMClient) -> None:
    """Keep the connection open: a background thread prints every frame the
    board sends (logs, acks, async SD mount/unmount), while the foreground
    reads command lines and sends them over the same link."""
    stop = threading.Event()

    def reader():
        # One reader owns all reads; the main thread only writes. A single bad
        # frame or the port closing on exit must not kill the listener.
        while not stop.is_set():
            try:
                resp = board.read_response()       # blocks up to the read timeout
            except Exception:
                continue
            if resp is not None:
                print(format_response(resp))

    t = threading.Thread(target=reader, daemon=True)
    t.start()

    cmd_parser = build_action_parser()
    print("Interactive session. Commands: manual N | auto [file] | "
          "settings --column ... | stop | quit")
    try:
        while True:
            try:
                line = input("pttm> ").strip()
            except EOFError:
                break
            if not line:
                continue
            if line in ("quit", "exit", "q"):
                break
            try:
                cmd_args = cmd_parser.parse_args(shlex.split(line))
            except SystemExit:
                continue                           # argparse already printed usage/help
            try:
                dispatch(board, cmd_args)
            except serial.SerialException as e:
                print(f"Error: {e}", file=sys.stderr)
                break
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        t.join(timeout=1.0)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def add_action_subparsers(sub) -> None:
    """Add the board action commands to an existing subparsers object. Shared
    by the top-level parser and the in-shell parser so they never drift."""
    p = sub.add_parser("manual", help="Set manual resistance (0-1023)")
    p.add_argument("resistance", type=int, help="Wiper code 0-1023")

    p = sub.add_parser("auto", help="Start CSV playback")
    p.add_argument("filename", nargs="?", default="data.csv", help="CSV on SD card")

    sub.add_parser("stop", help="Stop playback (manual, resistance=0)")

    p = sub.add_parser("settings", help="Update playback settings (only given fields change)")
    p.add_argument("--column",        "-c", metavar="NAME", help="Target column (e.g. v2_2)")
    p.add_argument("--scale-batch",   "-s", type=int, metavar="N", help="UI update cadence")
    p.add_argument("--batch-size",    "-b", type=int, metavar="N", help="Rows per update")
    p.add_argument("--row-delay",     "-d", type=int, metavar="MS", help="Delay between batches")
    p.add_argument("--file-delay",    "-f", type=int, metavar="MS", help="Pause between loops")
    p.add_argument("--start-row",           type=int, metavar="N", help="First data row")
    p.add_argument("--end-row",             type=int, metavar="N", help="Last data row (0=all)")
    p.add_argument("--column-amount",       type=int, metavar="N", help="Max rows per loop")


def build_action_parser() -> argparse.ArgumentParser:
    """Parser used inside the shell: just the action commands, no connection opts."""
    parser = argparse.ArgumentParser(prog="", add_help=True)
    sub = parser.add_subparsers(dest="command", required=True)
    add_action_subparsers(sub)
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PTTM board controller")
    parser.add_argument("--port", default=PORT, help=f"Serial port (default: {PORT})")
    parser.add_argument("--baud", type=int, default=BAUD, help=f"Baud (default: {BAUD})")
    parser.add_argument("--timeout", type=float, default=3.0,
                        help="Seconds to wait for responses (default: 3)")
    parser.add_argument("--no-read", action="store_true",
                        help="Don't wait for responses after sending")
    parser.add_argument("-v", "--verbose", action="store_true", help="Debug logging")

    sub = parser.add_subparsers(dest="command", required=True)
    add_action_subparsers(sub)
    sub.add_parser("shell", help="Persistent session: send commands and watch logs live")

    return parser


def main() -> None:
    args = build_parser().parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(message)s",
    )

    try:
        with PTTMClient(args.port, args.baud, args.timeout) as board:   # topic 11
            if args.command == "shell":
                run_shell(board)
                return

            dispatch(board, args)

            if not args.no_read:
                print_responses(board)

    except serial.SerialException as e:            # topic 8
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":                          # topic 15 — entry-point guard
    main()
