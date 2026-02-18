#!/usr/bin/env python3
import re
import argparse


def whatsapp_chat_parser(filepath):
    """
    A generator function to parse a WhatsApp chat export file
    and yield individual chat messages.

    Messages are identified by the pattern: m/d/y, hh:mm - person: message
    Multi-line messages are supported.
    """
    MSG_START_PATTERN = re.compile(r"^(\d{1,2}\/\d{1,2}\/\d{2}, \d{1,2}:\d{2})")

    current_message_lines = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f.readlines():
                match = MSG_START_PATTERN.match(line)
                if match:
                    # If a previous message was accumulated, yield it
                    if current_message_lines:
                        yield "".join(current_message_lines).strip()
                    # Start a new message
                    current_message_lines = [line]
                else:
                    # Add line to the current message if it's a continuation
                    current_message_lines.append(line)

            # Yield the very last message after the loop finishes
            if current_message_lines:
                yield "".join(current_message_lines).strip()
    except FileNotFoundError:
        print(f"Error: File not found at {filepath}")
    except Exception as e:
        print(f"An error occurred: {e}")


# https://regex101.com/r/x825Wk/1
CONNECTIONS_PATTERN = re.compile(
    r".*?Connections\nPuzzle #[0-9]{3}\n((?:.{4}\n)*.{4})", flags=re.S
)


def analyze_connections_msg(msg: str):
    conn = CONNECTIONS_PATTERN.match(msg)
    if conn is None:
        return None

    attempts = conn.group(1).strip().count("\n") + 1

    yellow_found = msg.find("🟨🟨🟨🟨") != -1
    green_found = msg.find("🟩🟩🟩🟩") != -1
    blue_found = msg.find("🟦🟦🟦🟦") != -1
    purple_found = msg.find("🟪🟪🟪🟪") != -1

    return {
        "attempts": attempts,
        "yellow": yellow_found,
        "green": green_found,
        "blue": blue_found,
        "purple": purple_found,
    }


WORDLE_PATTERN = re.compile(r".*?Wordle.*([0-9])/6", flags=re.S)


def analyze_wordle_msg(msg: str):
    wordle = WORDLE_PATTERN.match(msg)
    if wordle is None:
        return None

    attempts = int(wordle.group(1))
    return {"attempts": attempts}


def analyze_chat(filepath):
    MSG_HEADER_PATTERN = re.compile(
        r"^(\d{1,2}\/\d{1,2}\/\d{2}, \d{1,2}:\d{2}) - ([^:]+): (.*)"
    )
    metrics_dict = {}

    for msg in whatsapp_chat_parser(filepath):
        msg_regex = MSG_HEADER_PATTERN.match(msg)
        if msg_regex is None:
            continue

        sender = msg_regex.group(2)
        connection = analyze_connections_msg(msg)
        wordle = analyze_wordle_msg(msg)

        if sender not in metrics_dict:
            metrics_dict[sender] = {"connections": [], "wordle": []}

        if connection is not None:
            metrics_dict[sender]["connections"].append(connection)

        if wordle is not None:
            metrics_dict[sender]["wordle"].append(wordle)

    for sender in metrics_dict:
        conn_count = len(metrics_dict[sender]["connections"])
        conn_avg = (
            sum([c["attempts"] for c in metrics_dict[sender]["connections"]])
            / conn_count
            if conn_count > 0
            else 0
        )
        conn_wins = sum(
            [
                1
                for c in metrics_dict[sender]["connections"]
                if c["green"] and c["yellow"] and c["blue"] and c["purple"]
            ]
        )
        win_rate = conn_wins / conn_count if conn_count > 0 else 0

        wordle_count = len(metrics_dict[sender]["wordle"])
        wordle_avg = (
            sum([w["attempts"] for w in metrics_dict[sender]["wordle"]]) / wordle_count
            if wordle_count > 0
            else 0
        )

        print(
            f"{sender:>20}:\tConnections: {conn_count:>3} (wins {conn_wins:>3}, ratio: {win_rate:.2f}, avg {conn_avg:.2f}), \tWordle: {wordle_count:>3} (avg {wordle_avg:.2f})"
        )


if __name__ == "__main__":
    # usage: python analyze.py FILE
    argparse = argparse.ArgumentParser(
        description="Analyze WhatsApp chat export for Connections and Wordle metrics."
    )
    argparse.add_argument("FILE", help="usage: python analyze.py FILE")
    args = argparse.parse_args()

    analyze_chat(args.FILE)
