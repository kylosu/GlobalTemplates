"""Claude Code PreToolUse hook: refuse libx264 encodes that don't force yuv420p.

libx264 keeps a 4:4:4 source as 4:4:4, which Windows, Discord and browsers
refuse to play. Wired into ~/.claude/settings.json for Bash and PowerShell as
`python ".../ffmpeg-yuv420p.py" || exit 0`. The refusal is JSON with exit 0, and
the `|| exit 0` matters: Python exits 2 when the script is missing, and exit 2
would block every shell command.

Only commands typed into the shell are seen, not ffmpeg run from inside scripts.
"""
import json
import re
import sys

REASON = (
    "Blocked: this libx264 encode doesn't force yuv420p, so a 4:4:4 source would "
    "give a video that Windows, Discord and browsers can't play. Add "
    "`-pix_fmt yuv420p -movflags +faststart` before the output file (in the same "
    "ffmpeg command), then confirm pix_fmt=yuv420p with ffprobe."
)

CODEC_FLAG = re.compile(r"-(c|codec|vcodec)(:v)?(:\d+)?$")
PIX_FMT_FLAG = re.compile(r"-pix_fmt(:v)?(:\d+)?$")
FORMAT_FILTER = re.compile(r"\bformat=(pix_fmts=)?yuv420p(?!\w)")
FFMPEG = re.compile(r"(^|[\\/])ffmpeg(\.exe)?$", re.IGNORECASE)
FFMPEG_VARIABLE = re.compile(r"\$\{?(env:)?\w*ff\w*\}?$", re.IGNORECASE)


def commands(text, powershell):
    """Split shell text into commands, each a list of unquoted words.

    Quoted text stays inside one word, so a commit message or search pattern that
    mentions `-c:v libx264` never looks like an encoder option.
    """
    if powershell:
        text = re.sub(r"@(['\"])\r?\n.*?\r?\n\1@", "''", text, flags=re.DOTALL)
    else:
        text = re.sub(
            r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$",
            r"\3", text, flags=re.DOTALL | re.MULTILINE,
        )
    escape = "`" if powershell else "\\"
    result, words, word, quote = [], [], None, None
    i = 0
    while i < len(text):
        char = text[i]
        if char == escape and quote != "'":
            following = text[i + 1:i + 3]
            if following.startswith("\n") or following == "\r\n":
                i += 3 if following == "\r\n" else 2  # line continuation
                continue
            word = (word or "") + following[:1]
            i += 2
            continue
        if quote:
            if char == quote:
                quote = None
            else:
                word += char
        elif char in "'\"":
            quote, word = char, word or ""
        elif char == "#" and word is None:
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif char in " \t\r\n;&|()":
            if word is not None:
                words.append(word)
                word = None
            if char in "\n;&|()" and words:
                result.append(words)
                words = []
        else:
            word = (word or "") + char
        i += 1
    if word is not None:
        words.append(word)
    if words:
        result.append(words)
    return result


def is_bad_encode(words):
    pairs = list(zip(words, words[1:]))
    if not any(CODEC_FLAG.match(flag) and value == "libx264" for flag, value in pairs):
        return False
    # ffmpeg isn't on PATH here, so it is often run through a variable.
    runs_ffmpeg = words[0].startswith("$") or any(
        FFMPEG.search(w) or FFMPEG_VARIABLE.match(w) for w in words
    )
    if not runs_ffmpeg:
        return False
    if any(PIX_FMT_FLAG.match(flag) and value == "yuv420p" for flag, value in pairs):
        return False
    return not any(FORMAT_FILTER.search(w) for w in words)


def main():
    data = json.load(sys.stdin)
    command = data.get("tool_input", {}).get("command", "")
    if any(map(is_bad_encode, commands(command, data.get("tool_name") == "PowerShell"))):
        json.dump({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }}, sys.stdout)


if __name__ == "__main__":
    main()
