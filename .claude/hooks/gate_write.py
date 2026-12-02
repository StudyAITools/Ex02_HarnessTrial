#!/usr/bin/env python3
"""쓰기 관문 훅 (PreToolUse: Write|Edit|MultiEdit|NotebookEdit|Bash).

막는 것 (docs/harness-build.md 4-1, D80, D89, D91, D93, D96, D105, D111):
  1. 레포 밖 쓰기 (Write·Edit, 항상). 예외: 이 세션의 scratchpad, ~/.claude/projects/<프로젝트>/memory/
     (레포 밖으로 쓰는 Bash 명령은 careful.py가 확인한다)
  2. .harness/state.json의 보호 필드 변경과 허용되지 않은 phase 전환 (하네스가 설치된 레포)
  3. Bash로 state.json을 쓰거나 capture_approval.py를 직접 실행하는 우회 (하네스가 설치된 레포)
  4. 앱 레포에서 .claude/hooks/, .claude/settings*.json 수정 (D96, 하네스가 설치된 레포)
  5. 승인 전(idle·plan·design) specs/, INTENT.md, .harness/ 밖 쓰기 — Write·Edit와 Bash 모두 (state.json이 있을 때만)

"하네스가 설치된 레포" = .harness/config.json이 있는 레포. state.json이 없으면 단계 검사(5)는 하지 않는다.
Bash 명령 해석(parse_command, classify_segment)은 careful.py·check_filelist.py·record_test.py도 가져다 쓴다(D112).
이 훅이 예상 못 한 오류로 죽으면 막지 않고 stderr에만 남긴다(세션을 멈추지 않기 위해).
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
PRE_APPROVAL_PHASES = {"idle", "plan", "design"}
# 모델이 쓸 수 없는 필드: 승인은 capture_approval.py, 테스트 기록은 record_test.py, 쓰기 시각은 check_filelist.py만 쓴다
PROTECTED_FIELDS = ("design_approved_at", "deploy_approved_at", "last_test", "test_fail_count", "last_write_at")
LINK_FIELDS_PRE = ("plan", "design", "todo")  # 승인 전에만 바꿀 수 있다 (D103이 믿는 연결)
RELEASE_PHASES = {"local_deployed", "pr_open", "review"}  # release는 이때만 바꿀 수 있다
# 모델이 직접 할 수 있는 phase 전환 (승인과 무관한 것만, D89·D111)
MODEL_TRANSITIONS = {
    ("idle", "plan"), ("plan", "design"),
    ("design_approved", "implement"), ("implement", "verify"), ("verify", "implement"),
    ("verify", "local_deployed"), ("local_deployed", "pr_open"), ("pr_open", "review"),
    ("review", "implement"), ("merged", "retro"), ("retro", "idle"),
}
NEW_STATE_PHASES = {"idle", "plan"}
ALLOWED_PRE_APPROVAL = ("specs/", ".harness/", ".claude/rules/")  # + 루트의 INTENT.md. rules는 3-0 언어 규칙(D146)

# ---------- Bash 명령 해석 (공용) ----------

READ_COMMANDS = {
    "cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "wc", "ls", "stat", "file",
    "diff", "echo", "printf", "pwd", "true", "false", "test", "[", "which", "type", "date", "whoami",
    "uname", "tree", "basename", "dirname", "realpath", "readlink", "du", "df", "cmp", "md5sum",
    "sha256sum", "column", "nl", "jq", "cut", "tr", "uniq", "comm", "cd",
}
READ_GIT = {"status", "log", "show", "diff", "ls-files", "rev-parse", "blame", "grep", "describe", "shortlog"}
FIND_WRITE_FLAGS = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"}
WRITE_ALL_ARGS = {"mkdir", "touch", "rm", "rmdir", "tee", "truncate"}  # 인자 전부가 쓰기 대상
WRITE_LAST_ARG = {"cp", "ln", "install"}  # 마지막 인자가 쓰기 대상
CONTROL_OPS = {"&&", "||", ";", "|", "&", "|&", ";;", "\n"}
REDIRECT_OPS = {">", ">>", ">|", "&>", "&>>"}
FD_DUP_OPS = {">&", "<&"}
OPAQUE_MARKERS = ("$(", "`", "<(", ">(")


def tokenize(command: str):
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    return list(lexer)


HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")


def split_heredocs(command: str):
    """heredoc 본문을 명령에서 떼어 낸다. (본문을 뺀 명령, [(구분자가 따옴표로 감싸였는지, 본문)]).
    본문은 명령이 아니라 입력 데이터라서 해석하지 않는다. 따옴표 없는 구분자의 본문은 셸이 $(...)를 펼치므로
    본문에 $( 나 백틱이 있으면 본문을 뺀 명령 끝에 표시를 남겨 해석할 수 없는 명령으로 다룬다."""
    lines = command.split("\n")
    kept, bodies, i = [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        pending = HEREDOC.findall(line)
        i += 1
        for dash, quote, delim in pending:
            body = []
            while i < len(lines) and (lines[i].strip() if dash else lines[i]) != delim:
                body.append(lines[i])
                i += 1
            i += 1  # 구분자 줄
            text = "\n".join(body)
            bodies.append((bool(quote), text))
            if not quote and any(m in text for m in ("$(", "`")):
                kept.append("$(heredoc)")
    return "\n".join(kept), bodies


def parse_command(command: str):
    """명령을 [(단어 목록, 리다이렉트 대상 목록), ...] 구간으로 나눈다. 해석할 수 없으면 None.
    heredoc 본문은 떼어 내고 본다(split_heredocs)."""
    command, _ = split_heredocs(command)
    if any(marker in command for marker in OPAQUE_MARKERS):
        return None
    try:
        tokens = tokenize(command)
    except ValueError:
        return None
    segments, words, targets = [], [], []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in CONTROL_OPS:
            segments.append((words, targets))
            words, targets = [], []
        elif tok in REDIRECT_OPS:
            if i + 1 < len(tokens):
                targets.append(tokens[i + 1])
            i += 1
        elif tok in FD_DUP_OPS:
            i += 1  # 2>&1 같은 fd 복제
        elif tok in ("<", "<<", "<<<"):
            i += 1  # 입력 리다이렉트
        elif tok.isdigit() and i + 1 < len(tokens) and tokens[i + 1] in REDIRECT_OPS | FD_DUP_OPS:
            pass  # 2> 의 2
        else:
            words.append(tok)
        i += 1
    segments.append((words, targets))
    return [(w, t) for w, t in segments if w or t]


def strip_prefix(words):
    """앞의 환경 변수 대입과 무해한 래퍼(time, nice 등)를 뗀다."""
    words = list(words)
    while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
        words.pop(0)
    while words and words[0] in ("time", "nice", "nohup", "command", "builtin"):
        words.pop(0)
    return words


def classify_segment(words, targets):
    """("read"|"write"|"opaque", 쓰기 대상 목록). 리다이렉트 대상은 항상 쓰기 대상이다."""
    words = strip_prefix(words)
    writes = list(targets)
    if not words:
        return ("write" if writes else "read"), writes
    name = os.path.basename(words[0])
    args = words[1:]
    positional = [a for a in args if not a.startswith("-")]
    if name == "git":
        sub = next((a for a in args if not a.startswith("-")), "")
        if sub in READ_GIT and not any(a.startswith("--output") for a in args):
            return ("write" if writes else "read"), writes
        if sub == "branch" and all(a.startswith("-") or a == "branch" for a in args) and "-D" not in args and "-d" not in args:
            return ("write" if writes else "read"), writes
        rest = args[args.index(sub) + 1:] if sub in args else []
        if sub == "remote" and (all(a in ("-v", "--verbose") for a in rest) or rest[:1] in (["get-url"], ["show"])):
            return ("write" if writes else "read"), writes  # 원격 확인(읽기만). add·remove·set-url은 막는다
        return "opaque", writes
    if name == "find":
        return ("opaque", writes) if any(a in FIND_WRITE_FLAGS for a in args) else (("write" if writes else "read"), writes)
    if name == "sed":
        if any(a.startswith("-i") or a == "--in-place" for a in args):
            return "write", writes + positional[1:]
        if any(re.search(r"(^|[;}\s])[wW]\s", a) for a in args):
            return "opaque", writes
        return ("write" if writes else "read"), writes
    if name in ("sort",) and any(a.startswith("-o") for a in args):
        return "opaque", writes
    if name in READ_COMMANDS:
        return ("write" if writes else "read"), writes
    if name in WRITE_ALL_ARGS:
        return "write", writes + positional
    if name in WRITE_LAST_ARG and positional:
        return "write", writes + positional[-1:]
    if name == "mv" and positional:
        return "write", writes + positional  # 원본도 사라지므로 모두 쓰기 대상
    return "opaque", writes


def segment_cwds(segments, cwd: str):
    """각 구간이 실행될 때의 작업 폴더. cd를 따라간다. 알 수 없으면 None."""
    result, current = [], cwd
    for words, _ in segments:
        result.append(current)
        w = strip_prefix(words)
        if w and w[0] == "cd" and current is not None:
            if len(w) < 2 or w[1] in ("-", "~") or w[1].startswith("~"):
                current = None
            else:
                current = os.path.normpath(os.path.join(current, w[1]))
    return result


def resolve(path: str, cwd):
    if cwd is None and not os.path.isabs(os.path.expanduser(path)):
        return None
    return Path(os.path.realpath(os.path.join(cwd or "/", os.path.expanduser(path))))


# ---------- 공통 도우미 ----------

def deny(reason: str):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def project_root(payload) -> Path:
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    return Path(os.path.realpath(root))


def is_within(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_state(root: Path, state):
    """훅이 state.json을 쓸 때(check_filelist·record_test·capture_approval): 임시 파일에 쓰고 바꿔 끼운다."""
    path = root / ".harness" / "state.json"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_config(root: Path):
    config = load_json(root / ".harness" / "config.json")
    return config if isinstance(config, dict) else {}


def outside_allowed(target: Path, payload) -> bool:
    """레포 밖이지만 쓰기가 허용된 곳인지: scratchpad, 이 프로젝트의 Claude 자동 메모리."""
    scratchpad = payload.get("scratchpad_dir")
    if scratchpad and is_within(target, Path(os.path.realpath(scratchpad))):
        return True
    projects = Path(os.path.realpath(os.path.expanduser("~/.claude/projects")))
    if is_within(target, projects):
        parts = target.relative_to(projects).parts
        return len(parts) >= 3 and parts[1] == "memory"  # ~/.claude/projects/<프로젝트>/memory/...
    return False


def pre_approval_allowed(target: Path, root: Path) -> bool:
    if not is_within(target, root):
        return False
    rel = target.relative_to(root).as_posix()
    if rel == ".harness/state.json":
        return False
    return rel == "INTENT.md" or any(rel.startswith(p) for p in ALLOWED_PRE_APPROVAL)


def is_protected_harness_file(target: Path, root: Path) -> bool:
    """D96: 앱 레포에서 모델이 고칠 수 없는 하네스 파일."""
    if not is_within(target, root):
        return False
    rel = target.relative_to(root).as_posix()
    return rel.startswith(".claude/hooks/") or re.fullmatch(r"\.claude/settings(\.local)?\.json", rel) is not None


def test_commands(root: Path):
    """.harness/commands.md의 테스트 명령: '테스트'·'test'가 들어간 제목 아래의 코드(`...`, ``` 블록)."""
    path = root / ".harness" / "commands.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    commands, in_section, in_block = [], False, False
    for line in text.splitlines():
        if line.startswith("#"):
            in_section = re.search(r"테스트|test", line, re.I) is not None
            continue
        if not in_section:
            continue
        if line.strip().startswith("```"):
            in_block = not in_block
            continue
        if in_block and line.strip():
            commands.append(line.strip())
        else:
            commands += [c.strip() for c in re.findall(r"`([^`]+)`", line) if c.strip()]
    return commands


def matches_prefix(command: str, prefixes) -> bool:
    command = " ".join(command.split())
    for prefix in prefixes:
        prefix = " ".join(str(prefix).split())
        if prefix and (command == prefix or command.startswith(prefix + " ")):
            return True
    return False


# ---------- state.json 내용 검사 ----------

def resulting_content(tool: str, tool_input, target: Path):
    """도구를 실행했을 때의 파일 내용. 계산할 수 없으면 None."""
    if tool == "Write":
        return tool_input.get("content", "")
    if tool not in ("Edit", "MultiEdit"):
        return None
    try:
        text = target.read_text(encoding="utf-8")
    except OSError:
        return None
    edits = tool_input.get("edits") if tool == "MultiEdit" else [tool_input]
    for edit in edits or []:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        if not old or old not in text:
            return None
        text = text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)
    return text


def check_state_write(tool: str, tool_input, target: Path):
    how = "Read로 확인만 하고, 바꿀 필요가 있으면 사용자에게 알린다."
    if tool == "NotebookEdit":
        deny("state.json은 노트북 도구로 쓸 수 없다. " + how)
    content = resulting_content(tool, tool_input, target)
    if content is None:
        deny("state.json에 적용될 내용을 계산할 수 없어 막았다(Edit의 old_string 불일치 등). 파일을 다시 Read한 뒤 시도한다.")
    try:
        new = json.loads(content)
    except ValueError:
        deny("state.json이 올바른 JSON이 아니게 된다. " + how)
    if not isinstance(new, dict):
        deny("state.json의 최상위는 객체여야 한다.")
    old = load_json(target) if target.exists() else None
    old = old if isinstance(old, dict) else None

    if old is None:
        if new.get("phase", "idle") not in NEW_STATE_PHASES:
            deny(f"state.json을 새로 만들 때 phase는 idle 또는 plan만 된다(지금: {new.get('phase')}).")
        for field in PROTECTED_FIELDS:
            if new.get(field) not in (None, 0):
                deny(f"state.json의 {field}는 모델이 쓸 수 없다. 승인은 사람이 /approve로만 한다(D84).")
        return

    for field in PROTECTED_FIELDS:
        if old.get(field) != new.get(field):
            deny(
                f"state.json의 {field}는 모델이 바꿀 수 없다. "
                "승인은 /approve(capture_approval.py), 테스트 기록은 record_test.py, 쓰기 시각은 check_filelist.py만 쓴다(D84, D89, D111)."
            )
    old_phase, new_phase = old.get("phase", "idle"), new.get("phase", "idle")
    for field in LINK_FIELDS_PRE:
        if old.get(field) != new.get(field) and old_phase not in PRE_APPROVAL_PHASES:
            deny(f"state.json의 {field}는 승인 전(idle·plan·design)에만 바꿀 수 있다. 승인된 문서 연결을 바꾸려면 사용자에게 먼저 묻는다(D111).")
    if old.get("release") != new.get("release") and old_phase not in RELEASE_PHASES:
        deny("state.json의 release(출시 체크리스트)는 local_deployed·pr_open·review 단계에서만 연결한다(D106, D111).")
    if old_phase != new_phase:
        if (old_phase, new_phase) not in MODEL_TRANSITIONS:
            deny(
                f"phase 전환 {old_phase} → {new_phase}는 모델이 할 수 없다. "
                "승인이 필요한 전환(→design_approved, →merged)은 사람이 /approve를 입력해야 한다(D111)."
            )
        if (old_phase, new_phase) == ("plan", "design") and new.get("level") == "tweak":
            deny("/tweak은 설계 단계가 없다. PLAN.md를 보여 주고 사람이 /approve를 입력하기를 기다린다.")
        if (old_phase, new_phase) == ("verify", "local_deployed") and not (old.get("last_test") or {}).get("passed"):
            deny("verify → local_deployed는 테스트 통과 기록(last_test.passed)이 있을 때만 된다. 테스트를 먼저 실행한다.")
    if old.get("level") != new.get("level") and old_phase != "idle":
        deny(f"작업 중({old_phase})에는 level을 바꿀 수 없다. 단계를 바꿔야 하면 사용자에게 먼저 묻는다.")


# ---------- Bash ----------

def check_bash(command: str, payload, root: Path, state):
    if "capture_approval" in command:
        deny("capture_approval.py는 사람이 /approve를 입력할 때 훅으로만 실행된다. 직접 실행하지 않는다(D84).")
    state_path = Path(os.path.realpath(root / ".harness" / "state.json"))
    segments = parse_command(command)
    mentions_state = "state.json" in command
    mentions_protected = ".claude/hooks" in command or ".claude/settings" in command
    state_reason = (
        "Bash로 .harness/state.json을 쓰거나 바꾸는 명령은 막는다(D89). "
        "읽기는 Read 도구나 cat·head·grep 같은 읽기 명령만 쓰고, phase는 Edit로 허용된 전환만 바꾼다."
    )
    protected_reason = "앱 레포에서는 .claude/hooks/와 .claude/settings*.json을 고칠 수 없다(D96). 하네스 수정은 claude 레포에서 한다."
    if segments is None:
        if mentions_state:
            deny(state_reason)
        if mentions_protected:
            deny(protected_reason)
        classified = None
    else:
        cwd = payload.get("cwd") or str(root)
        classified = []
        for (words, targets), seg_cwd in zip(segments, segment_cwds(segments, cwd)):
            kind, writes = classify_segment(words, targets)
            paths = [resolve(w, seg_cwd) for w in writes if w != "/dev/null"]
            classified.append((kind, paths, words))
            if state_path in paths or (mentions_state and (kind == "opaque" or None in paths)):
                deny(state_reason)
            if any(p is not None and is_protected_harness_file(p, root) for p in paths) or (kind == "opaque" and mentions_protected):
                deny(protected_reason)

    phase = state.get("phase", "idle") if isinstance(state, dict) else None
    if phase not in PRE_APPROVAL_PHASES:
        return
    config = load_config(root)
    allowed_prefixes = test_commands(root) + list(config.get("pre_approval_bash_allow") or [])
    if matches_prefix(command, allowed_prefixes):
        return
    pre_reason = (
        f"승인 전({phase})에는 Bash로 읽기 명령과 specs/·INTENT.md·.harness/(state.json 제외)로의 쓰기만 할 수 있다(D105).\n"
        "코드를 바꾸거나 실행하려면 기획·설계를 마치고 사람이 /approve로 승인한 뒤에 한다. "
        "테스트 명령은 .harness/commands.md에, 그 밖의 예외는 config의 pre_approval_bash_allow에 둔다."
    )
    if classified is None:
        deny(pre_reason + "\n(명령 치환·프로세스 치환이 있거나 해석할 수 없는 명령)")
    for kind, paths, words in classified:
        if kind == "opaque" and not matches_prefix(" ".join(words), allowed_prefixes):
            deny(pre_reason + f"\n(허용 목록에 없는 명령: {' '.join(strip_prefix(words))[:80]})")
        bad = [p for p in paths if p is None or not pre_approval_allowed(p, root)]
        if bad:
            shown = ", ".join(str(p) if p else "(알 수 없는 경로)" for p in bad)
            deny(pre_reason + f"\n(허용되지 않은 쓰기 대상: {shown})")


# ---------- 승인 전 쓰기 (Write·Edit) ----------

def check_phase(target: Path, root: Path, state):
    phase = state.get("phase", "idle")
    if phase not in PRE_APPROVAL_PHASES or not is_within(target, root):
        return
    if pre_approval_allowed(target, root):
        return
    rel = target.relative_to(root).as_posix()
    deny(
        f"승인 전({phase})에는 specs/, INTENT.md 외의 파일을 쓸 수 없다: {rel}\n"
        "기획·설계 문서를 마치고, 사람이 /approve로 승인한 뒤에 코드를 쓴다."
        + (" 작업을 시작하려면 /tweak·/feature·/infra 중 하나로 시작한다." if phase == "idle" else "")
    )


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    root = project_root(payload)
    installed = (root / ".harness" / "config.json").is_file()
    state_path = root / ".harness" / "state.json"
    state = load_json(state_path) if installed and state_path.is_file() else None

    if tool == "Bash":
        if installed:
            check_bash(str(tool_input.get("command", "")), payload, root, state)
        return
    if tool not in WRITE_TOOLS:
        return
    raw = tool_input.get("notebook_path") if tool == "NotebookEdit" else tool_input.get("file_path")
    if not raw:
        return
    target = Path(os.path.realpath(os.path.join(str(root), os.path.expanduser(str(raw)))))

    if not is_within(target, root) and not outside_allowed(target, payload):
        deny(
            f"레포 밖 쓰기 차단: {target}\n"
            f"하네스 자동화는 이 레포({root}) 안에서만 쓴다(D80). "
            "레포 밖 파일이 꼭 필요하면 쓰지 말고, 무엇을 왜 바꿀지 사용자에게 제안해 승인을 받는다."
        )
    if not installed:
        return
    if is_protected_harness_file(target, root):
        deny("앱 레포에서는 .claude/hooks/와 .claude/settings*.json을 고칠 수 없다(D96). 하네스 수정은 claude 레포에서 한다.")
    if target == Path(os.path.realpath(state_path)):
        check_state_write(tool, tool_input, target)
        return
    if isinstance(state, dict):
        check_phase(target, root, state)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # 훅 버그로 세션을 멈추지 않는다. 하네스 시험이 잡는다
        print(f"gate_write: {error}", file=sys.stderr)
