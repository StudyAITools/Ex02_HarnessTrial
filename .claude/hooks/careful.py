#!/usr/bin/env python3
"""파괴적 명령·레포 밖 쓰기 확인 훅 (PreToolUse: Bash).

참고: garrytan/gstack careful (MIT, e6dd567)의 "묻기 / 막기" 두 단계와 패턴 표.
원본 셸 스크립트는 복사하지 않고 python3 표준 라이브러리로 새로 썼다(4-7). 원본의 사용 통계 기록은 뺐다.

어디서나 (D80, D107):
  막기(deny): 루트·홈·시스템 폴더 재귀 삭제, 디스크 지우기(mkfs, dd of=/dev/...)
  묻기(ask):  파괴적 명령(재귀 삭제, git reset --hard·clean -f·checkout --·restore·stash drop·branch -D,
              원격 브랜치 삭제, force push, DROP/TRUNCATE, dropdb, docker rm -f·prune, terraform destroy, kubectl delete),
              레포 밖에 쓰는 셸 명령(리다이렉트·cp·mv·rm 등의 대상이 레포 밖), 전역 설치(npm -g, pip install, uv tool, apt 등)
앱 레포만(.harness/config.json이 있을 때, D107):
  막기(deny): main·master로 직접 push, force push
예외: 이 세션의 scratchpad, ~/.claude/projects/<프로젝트>/memory/, 빌드 산출물(node_modules, dist, build, .venv, __pycache__ 등)
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_write import (  # noqa: E402  (D112: Bash 해석은 gate_write.py를 같이 쓴다)
    classify_segment, is_within, load_json, outside_allowed, parse_command, project_root, resolve, segment_cwds,
    split_heredocs,
    strip_prefix,
)

SCRATCH_NAMES = {"node_modules", "dist", "build", ".next", ".venv", "venv", "__pycache__", ".pytest_cache",
                 "_tmp", ".cache", "coverage", "target"}
SYSTEM_DIRS = {"/", "/bin", "/boot", "/dev", "/etc", "/lib", "/lib64", "/opt", "/proc", "/root", "/sbin",
               "/sys", "/usr", "/var", "/home"}
MAIN_BRANCHES = {"main", "master"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# D114: claude 레포에서 추적되는 문서(docs/, .harness/, .claude/ 아래 .md — NOTICE.md·SECURITY-REVIEW.md 포함)
DOC_DIRS = {"docs", ".harness", ".claude"}
DOC_MENTION = re.compile(r"(?:docs|\.harness|\.claude)/[^\s'\"`;|&<>()]*\.md\b")
INTERPRETERS = ("python", "node", "perl", "ruby")
CODE_WRITE = re.compile(r"write_text|write_bytes|\.write\(|open\([^)]*,\s*['\"][wax+]|writeFileSync|appendFileSync"
                        r"|os\.replace|shutil\.(copy|move)|\.rename\(")
DOC_REASON = ("레포 문서(.md)를 셸로 쓰려 한다: {}. 레포 안 문서는 Edit/Write 도구로 고친다(D114). "
              "셸이 꼭 필요하면 이유를 적어 사용자에게 확인한다.")


def decide(kind: str, reason: str):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def is_scratch(path: Path, payload, root: Path) -> bool:
    """지워도 되는 곳: scratchpad·메모리, 또는 레포 안 빌드 산출물 폴더(레포 기준 경로로 판단)."""
    if outside_allowed(path, payload):
        return True
    if not is_within(path, root):
        return False
    return any(part in SCRATCH_NAMES for part in path.relative_to(root).parts)


def current_branch(root: Path) -> str:
    out = subprocess.run(["git", "-C", str(root), "symbolic-ref", "--short", "-q", "HEAD"],
                         capture_output=True, text=True, check=False, timeout=5)
    return out.stdout.strip()


def check_push(words, root: Path, app_repo: bool):
    """git push 검사. 앱 레포에서는 main 직접 push와 force push를 막고, 그 밖에서는 force push를 묻는다."""
    args = words[1:]
    if "push" not in args:
        return
    after = args[args.index("push") + 1:]
    force = any(a in ("-f", "--force", "--force-with-lease", "--force-if-includes") or a.startswith("--force")
                for a in after) or any(a.startswith("+") for a in after if not a.startswith("-"))
    refs = [a for a in after if not a.startswith("-")]
    deletes = "--delete" in after or "-d" in after or any(r.startswith(":") for r in refs[1:])
    if app_repo:
        if force:
            decide("deny", "앱 레포에서 force push는 막는다(D107). 기록을 다시 쓰는 작업은 사용자에게 먼저 묻는다.")
        dests = [r.split(":")[-1].lstrip("+") for r in refs[1:]]
        if any(d.removeprefix("refs/heads/") in MAIN_BRANCHES for d in dests) or (
                len(refs) <= 1 and current_branch(root) in MAIN_BRANCHES):
            decide("deny", "앱 레포에서 main으로 직접 push는 막는다(4-2, D107). 기능 브랜치를 push하고 PR을 연다. "
                           "main 병합은 운영 배포 승인 뒤에만 한다.")
    elif force:
        decide("ask", "force push는 원격 기록을 다시 쓴다. 정말 할지 사용자에게 확인한다(D107).")
    if deletes:
        decide("ask", "원격 브랜치를 지우는 push다. 정말 할지 사용자에게 확인한다.")


def check_segment(words, writes, seg_cwd, payload, root: Path, app_repo: bool):
    words = strip_prefix(words)
    if not words:
        return
    if words[0] == "sudo":
        decide("ask", "sudo 명령은 시스템을 바꾼다. 무엇을 왜 하는지 사용자에게 확인한다(D80).")
    name = os.path.basename(words[0])
    args = words[1:]
    flags = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))
    text = " ".join(words)

    # 막기: 되돌릴 수 없는 시스템 파괴
    if name in ("mkfs",) or name.startswith("mkfs.") or (name == "dd" and any(a.startswith("of=/dev/") for a in args)):
        decide("deny", "디스크를 지우는 명령은 막는다.")
    if name == "rm" and ("r" in flags or "R" in flags or "--recursive" in args):
        for arg in (a for a in args if not a.startswith("-")):
            path = resolve(arg, seg_cwd)
            home = Path(os.path.realpath(os.path.expanduser("~")))
            if path is None or str(path) in SYSTEM_DIRS or path == home or (
                    is_within(home, path)) or path.parent == home and path.name.startswith("."):
                decide("deny", f"루트·홈·시스템·개인 설정 폴더를 재귀 삭제하는 명령은 막는다: {arg}")
            if not is_scratch(path, payload, root):
                decide("ask", f"재귀 삭제(rm -r)다: {arg}. 지워도 되는지 사용자에게 확인한다.")

    if name == "git":
        check_push(words, root, app_repo)
        sub = next((a for a in args if not a.startswith("-")), "")
        rest = args[args.index(sub) + 1:] if sub in args else []
        if (sub == "reset" and "--hard" in rest) or (sub == "clean" and any("f" in a for a in rest if a.startswith("-"))) \
                or (sub == "checkout" and ("--" in rest or "-f" in rest)) or sub == "restore" \
                or (sub == "stash" and rest[:1] in (["drop"], ["clear"])) or (sub == "branch" and "-D" in rest) \
                or sub in ("filter-branch", "filter-repo") or (sub == "reflog" and "expire" in rest):
            decide("ask", f"작업 중인 변경이나 기록을 잃을 수 있는 git 명령이다: git {sub}. 사용자에게 확인한다.")
    if re.search(r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE?)\b", text, re.I) or name in ("dropdb",) \
            or re.search(r"\bDELETE\s+FROM\s+\w+\s*(;|$|')", text, re.I) or re.search(r"\bFLUSHALL\b", text):
        decide("ask", "데이터베이스 데이터를 지우는 명령이다. 사용자에게 확인한다.")
    if (name == "docker" and (("rm" in args and "-f" in args) or "prune" in args or ("volume" in args and "rm" in args))) \
            or (name == "terraform" and "destroy" in args) or (name == "kubectl" and "delete" in args):
        decide("ask", f"컨테이너·인프라를 지우는 명령이다: {name}. 사용자에게 확인한다.")
    if name == "find" and "-delete" in args:
        decide("ask", "find -delete로 파일을 지우는 명령이다. 사용자에게 확인한다.")

    # 묻기: 전역 설치 (레포 밖에 파일이 생김, 1-2)
    if (name in ("npm", "pnpm", "yarn") and any(a in ("-g", "--global", "global") for a in args)) \
            or (name in ("pip", "pip3") and "install" in args) or (name == "uv" and args[:1] == ["tool"]) \
            or (name in ("apt", "apt-get", "brew", "snap") and "install" in args) \
            or (name in ("python", "python3") and "-m" in args and "pip" in args and "install" in args):
        decide("ask", "전역 설치는 레포 밖에 파일을 만든다. 무엇이 어디에 생기는지 적어 사용자 승인을 받는다(1-2, D80).")

    # 묻기: 레포 밖 쓰기
    for raw in writes:
        if raw == "/dev/null":
            continue
        path = resolve(raw, seg_cwd)
        if path is None:
            decide("ask", f"쓰기 대상 경로를 알 수 없다({raw}). 레포 밖일 수 있어 사용자에게 확인한다(D80).")
        if not is_within(path, root) and not outside_allowed(path, payload):
            decide("ask", f"레포 밖에 쓰는 셸 명령이다: {path}. 하네스 자동화는 레포 안에서만 쓴다(D80). 사용자에게 확인한다.")


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    if payload.get("tool_name") != "Bash":
        return
    command = str((payload.get("tool_input") or {}).get("command", ""))
    root = project_root(payload)
    app_repo = (root / ".harness" / "config.json").is_file()
    check_command(command, payload, root, app_repo)


def deploy_approved(root: Path) -> bool:
    """운영 배포 승인이 기록됐는지: deploy_approved_at가 있고 phase가 merged(capture_approval.py만 씀, D126)."""
    state = load_json(root / ".harness" / "state.json")
    return isinstance(state, dict) and bool(state.get("deploy_approved_at")) and state.get("phase") == "merged"


MERGE_REASON = ("앱 레포에서 main 병합은 운영 배포 승인(사람이 /approve)이 기록된 뒤에만 한다(2-2 원칙 5, D126). "
                "출시 체크리스트(RELEASE.md)를 보여 주고 사람이 /approve를 입력하기를 기다린다.")


def check_merge(words, root: Path, on_main: bool) -> bool:
    """main 병합 관문(D126). 앱 레포에서만 부른다. 이 구간 뒤의 '현재 브랜치가 main인지'를 돌려준다."""
    if not words:
        return on_main
    name, args = os.path.basename(words[0]), words[1:]
    if name == "gh":
        merge_api = any(re.search(r"(^|/)pulls/\d+/merge\b|(^|/)repos/[^/\s]+/[^/\s]+/merges\b", a) for a in args)
        if (args[:2] == ["pr", "merge"] or (args[:1] == ["api"] and merge_api)) and not deploy_approved(root):
            decide("deny", MERGE_REASON)
        return on_main
    if name != "git":
        return on_main
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in ("-C", "-c") else 1
    sub, rest = (args[i], args[i + 1:]) if i < len(args) else ("", [])
    if sub in ("checkout", "switch"):
        if "--" in rest:
            return on_main  # git checkout -- <파일>: 브랜치는 그대로
        targets = [a for a in rest if not a.startswith("-")]
        return targets[0] in MAIN_BRANCHES if targets else on_main
    if on_main and not deploy_approved(root):
        pulls_other = sub == "pull" and any(a not in MAIN_BRANCHES and not a.startswith("-") for a in rest[1:])
        if sub == "merge" or pulls_other:
            decide("deny", MERGE_REASON)
    return on_main


def check_copy_apply(words):
    """harness_copy.py --apply는 레포 밖에 파일을 만든다. 미리보기를 보여 준 뒤 사람이 확인하게 묻는다(D127)."""
    if any("harness_copy.py" in w for w in words) and "--apply" in words:
        decide("ask", "하네스를 다른 레포에 복사한다(레포 밖 쓰기). 미리보기 목록을 확인했으면 승인한다(D79, D127).")


def is_source_repo(root: Path) -> bool:
    """하네스 원본 claude 레포인지. harness_changes.py는 원본 전용이라 앱 레포에 복사되지 않는다(D127)."""
    return (root / ".claude" / "hooks" / "harness_changes.py").is_file()


def is_repo_doc(path: Path, root: Path) -> bool:
    if path is None or not is_within(path, root):
        return False
    rel = path.relative_to(root)
    return rel.suffix == ".md" and len(rel.parts) > 1 and rel.parts[0] in DOC_DIRS


def check_doc_write(segments, cwds, bodies, root: Path):
    """D114: 레포 문서를 Bash로 쓰면 묻는다. 쓰기 대상이 보이는 명령(리다이렉트·tee·cp·mv·sed -i 등)과
    인라인 코드(-c·-e, heredoc 본문)에서 문서 경로를 쓰는 인터프리터를 본다. 스크립트 파일 안의 쓰기는 보지 못한다."""
    for (words, targets), seg_cwd in zip(segments, cwds):
        _, writes = classify_segment(words, targets)
        for raw in writes:
            path = resolve(raw, seg_cwd)
            if is_repo_doc(path, root):
                decide("ask", DOC_REASON.format(path.relative_to(root)))
        words = strip_prefix(words)
        if not words or not os.path.basename(words[0]).startswith(INTERPRETERS):
            continue
        args = words[1:]
        flags = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))
        if "i" in flags:  # perl -i, ruby -i: 인자로 받은 파일을 고쳐 쓴다
            for arg in (a for a in args if not a.startswith("-")):
                path = resolve(arg, seg_cwd)
                if is_repo_doc(path, root):
                    decide("ask", DOC_REASON.format(path.relative_to(root)))
        inline = [a for i, a in enumerate(args) if i and args[i - 1] in ("-c", "-e")]
        script = [a for i, a in enumerate(args) if not a.startswith("-") and not (i and args[i - 1] in ("-c", "-e"))]
        # heredoc 본문은 표준 입력으로 코드를 읽는 인터프리터(스크립트 파일 인자가 없거나 `-`)에만 해당한다
        reads_stdin = not inline and (not script or script[0] == "-")
        code = "\n".join(inline + ([body for _, body in bodies] if reads_stdin else []))
        mention = DOC_MENTION.search(code)
        if mention and CODE_WRITE.search(code):
            decide("ask", DOC_REASON.format(mention.group(0)))


def visible_text(stripped: str, bodies) -> str:
    """해석할 수 없는 명령에서 셸이 실제로 실행하는 부분만 남긴다(D113).
    heredoc 본문과 따옴표 안 글자는 데이터라서 빼고, 따옴표 없는 구분자의 본문 속 $(...)·백틱은 셸이 실행하므로 넣는다."""
    visible = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " ", stripped)
    for quoted, body in bodies:
        if not quoted:
            for sub, tick in re.findall(r"\$\(([^)]*)\)|`([^`]*)`", body):
                visible += " ; " + (sub or tick)
    return visible


def check_doc_write_fallback(stripped: str, bodies, visible: str):
    """해석할 수 없는 명령의 D114 검사. D113과 같이 실행되는 부분만 본다: 따옴표 밖 리다이렉트 대상,
    인터프리터의 -c·-e 인자(실행되는 코드), 인터프리터가 표준 입력으로 읽는 heredoc 본문."""
    redirect = re.search(r">>?\s*(?:\./)?((?:docs|\.harness|\.claude)/\S*?\.md)\b", visible)
    if redirect:
        decide("ask", DOC_REASON.format(redirect.group(1)))
    interp = r"\b(?:python[0-9.]*|node|perl|ruby)\b"
    code = [m[1] for m in re.findall(interp + r"[^;|&\n]*?\s-[ce]\s+(['\"])((?:\\.|(?!\1).)*)\1", stripped)]
    if re.search(interp + r"\s*(?:-\s*)?<<", visible):
        code += [body for _, body in bodies]
    text = "\n".join(code)
    mention = DOC_MENTION.search(text)
    if mention and CODE_WRITE.search(text):
        decide("ask", DOC_REASON.format(mention.group(0)))


def check_command(command: str, payload, root: Path, app_repo: bool, depth: int = 0):
    stripped, bodies = split_heredocs(command)
    segments = parse_command(command)
    source_repo = not app_repo and is_source_repo(root)
    if segments is None:
        # 명령 치환 등으로 해석할 수 없으면 겉으로 보이는(실행되는) 부분만 본다(오탐 줄이기, D113)
        visible = visible_text(stripped, bodies)
        if source_repo:
            check_doc_write_fallback(stripped, bodies, visible)
        if re.search(r"\brm\s+-[a-zA-Z]*r|\bmkfs|\bdd\s+.*of=/dev/|git\s+push\s+.*(-f\b|--force)", visible):
            decide("ask", "해석할 수 없는 명령 안에 파괴적인 부분이 보인다. 사용자에게 확인한다.")
        return
    cwd = payload.get("cwd") or str(root)
    on_main = current_branch(root) in MAIN_BRANCHES if app_repo else False
    for (words, targets), seg_cwd in zip(segments, segment_cwds(segments, cwd)):
        _, writes = classify_segment(words, targets)
        check_segment(words, writes, seg_cwd, payload, root, app_repo)
        check_copy_apply(words)
        if app_repo:
            on_main = check_merge(strip_prefix(words), root, on_main)
    if source_repo:
        check_doc_write(segments, segment_cwds(segments, cwd), bodies, root)
    # 셸에 넘기는 heredoc(bash <<EOF ...)은 본문도 명령이므로 같은 기준으로 본다
    shell_fed = any(os.path.basename(strip_prefix(w)[0]) in SHELLS for w, _ in segments if strip_prefix(w))
    if shell_fed and depth < 2:
        for _, body in bodies:
            check_command(body, payload, root, app_repo, depth + 1)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # 훅 버그로 세션을 멈추지 않는다
        print(f"careful: {error}", file=sys.stderr)
