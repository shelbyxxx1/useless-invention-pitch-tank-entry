import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent


def require_success(result: subprocess.CompletedProcess) -> None:
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)


def sandbox(output_dir: Path, arguments: list[str], override: str | None = None):
    command = [
        shutil.which("unshare"), "--net", "--", shutil.which("bwrap"),
        "--tmpfs", "/",
    ]
    for system_dir in ("/usr", "/lib", "/lib64"):
        if Path(system_dir).exists():
            command.extend(["--ro-bind", system_dir, system_dir])
    command.extend([
        "--ro-bind", str(ROOT), "/repo",
        "--bind", str(output_dir), "/output",
        "--chdir", "/repo", "--clearenv", "--", "/usr/bin/env", "-i",
    ])
    if override is not None:
        command.append(f"MAKEFUN_OUTPUT_DIR={override}")
    command.extend(arguments)
    return subprocess.run(
        command, cwd=ROOT, env={}, capture_output=True, text=True, timeout=60,
        stdin=subprocess.DEVNULL,
    )


def artifact(directory: Path, expected: bytes) -> bytes:
    target = directory / "entry.txt"
    assert target.is_file(), target
    payload = target.read_bytes()
    text = payload.decode("utf-8", errors="strict")
    assert 1 <= len(text) <= 200
    assert text.strip() and len(text.splitlines()) == 1
    assert "\r" not in text and "\n" not in text
    assert payload == expected
    return payload


def main() -> None:
    assert shutil.which("unshare") and shutil.which("bwrap")
    syntax = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    pitch = next(
        ast.literal_eval(node.value)
        for node in syntax.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "PITCH" for target in node.targets)
    )
    expected = pitch.encode("utf-8")
    assert len(pitch) == 140 and len(expected) == 140
    imports = []
    for node in ast.walk(syntax):
        if isinstance(node, ast.Import):
            imports.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0
            imports.append(node.module.split(".")[0])
    assert set(imports) == {"os", "pathlib"}
    assert all(module in sys.stdlib_module_names for module in imports)

    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True,
    ).stdout.decode().split("\0")
    required = {
        "main.py", "README.md", "LICENSE", ".makefun/freshness.json",
        ".makefun/owner.json", "TOURNAMENT.md", "verify.py", ".gitignore",
    }
    assert required.issubset(set(tracked)), required.difference(tracked)
    staged = subprocess.run(
        ["git", "show", ":main.py"], cwd=ROOT, capture_output=True, check=True,
    ).stdout
    assert staged == (ROOT / "main.py").read_bytes()

    tournament = (ROOT / "TOURNAMENT.md").read_text(encoding="utf-8")
    candidates = re.findall(
        r"^### (C\d+) — (.+) — (\d+) characters\n\n([^\n]+)",
        tournament, flags=re.MULTILINE,
    )
    assert len(candidates) == 12
    assert len({candidate[1] for candidate in candidates}) == 12
    for code, name, count, text in candidates:
        assert len(text) == int(count) and 120 <= len(text) <= 170, (code, name)
    assert f"> {pitch}\n" in tournament
    matches = [
        [column.strip() for column in line.strip("|").split("|")]
        for line in tournament.splitlines() if re.match(r"^\| M\d+", line)
    ]
    appearances = [match for match in matches if "C01" in match[1:3]]
    assert len(matches) == 14 and len(appearances) == 6
    assert all(match[3] == "C01" for match in appearances)
    assert "rematch" in appearances[-1][0] and "rematch" in appearances[-2][0]

    workspace = ROOT / ".verification"
    workspace.mkdir(exist_ok=True)
    run_root = Path(tempfile.mkdtemp(prefix="grader-", dir=workspace))
    probe_output = run_root / "probe"
    probe_output.mkdir()
    environment = sandbox(probe_output, ["/usr/bin/env"])
    require_success(environment)
    assert environment.stdout == "" and environment.stderr == ""

    probe = (
        "import errno,json,os,socket\n"
        "from pathlib import Path\n"
        "assert 'MAKEFUN_OUTPUT_DIR' not in os.environ\n"
        "assert set(os.environ).issubset({'LC_CTYPE'})\n"
        "try:\n"
        "    Path('/repo/readonly-probe').write_text('must fail')\n"
        "except OSError as error:\n"
        "    assert error.errno == errno.EROFS, error\n"
        "else:\n"
        "    raise AssertionError('repository was writable')\n"
        "interfaces = [name for _, name in socket.if_nameindex()]\n"
        "assert interfaces == ['lo'], interfaces\n"
        "with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:\n"
        "    try:\n"
        "        connection.connect(('192.0.2.1', 9))\n"
        "    except OSError as error:\n"
        "        assert error.errno == errno.ENETUNREACH, error\n"
        "    else:\n"
        "        raise AssertionError('network route was available')\n"
        "Path('/output/writable-probe').write_text('output is separate and writable')\n"
        "print(json.dumps({'repository_read_only': True, 'network_disconnected': True, "
        "'output_writable': True, 'python_version': __import__('sys').version.split()[0]}))\n"
    )
    isolated = sandbox(probe_output, ["/usr/bin/python3", "-B", "-c", probe])
    require_success(isolated)
    isolation = json.loads(isolated.stdout)

    payloads = []
    exit_codes = []
    for number in (1, 2):
        output = run_root / f"run-{number}"
        output.mkdir()
        result = sandbox(output, ["/usr/bin/python3", "-B", "main.py"])
        require_success(result)
        assert not result.stdout and not result.stderr
        assert {child.name for child in output.iterdir()} == {"entry.txt"}
        payloads.append(artifact(output, expected))
        exit_codes.append(result.returncode)
    assert payloads[0] == payloads[1]

    existing_output = run_root / "run-2"
    directory_inode = existing_output.stat().st_ino
    sentinel = existing_output / "KEEP"
    sentinel.write_bytes(b"preserve existing output directory and files")
    rerun = sandbox(existing_output, ["/usr/bin/python3", "-B", "main.py"])
    require_success(rerun)
    artifact(existing_output, expected)
    assert existing_output.stat().st_ino == directory_inode
    assert sentinel.read_bytes() == b"preserve existing output directory and files"

    override_output = run_root / "override"
    override_output.mkdir()
    override = sandbox(
        override_output, ["/usr/bin/python3", "-B", "main.py"], "/output/nested/pitches",
    )
    require_success(override)
    artifact(override_output / "nested" / "pitches", expected)
    empty_output = run_root / "empty-override"
    empty_output.mkdir()
    empty_override = sandbox(empty_output, ["/usr/bin/python3", "-B", "main.py"], "")
    require_success(empty_override)
    artifact(empty_output, expected)

    report = {
        "pitch": pitch,
        "characters": len(pitch),
        "utf8_bytes": len(expected),
        "one_non_whitespace_line": True,
        "trailing_newline": False,
        "grader_style_exit_codes": exit_codes,
        "byte_identical_consecutive_runs": True,
        "sha256": hashlib.sha256(payloads[0]).hexdigest(),
        "environment_at_exec": {},
        "MAKEFUN_OUTPUT_DIR_unset_in_grader_runs": True,
        **isolation,
        "output_directory_and_existing_files_preserved": True,
        "nested_override_exit_code": override.returncode,
        "empty_override_fallback_exit_code": empty_override.returncode,
        "runtime_imports": sorted(imports),
        "runtime_files": ["main.py"],
        "all_runtime_files_tracked_and_staged_bytes_match": True,
        "candidate_count": len(candidates),
        "editorial_match_count": len(matches),
        "champion_consecutive_appearances_won": len(appearances),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
