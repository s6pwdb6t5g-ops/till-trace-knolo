"""Offline build, MCP retrieval and portable receipt walk-through for Till Trace."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BIN = HERE / "node_modules" / ".bin"
PINNED = HERE / "evidence"
QUERIES = {
    "deposit": "bank deposit short",
    "refund": "partial refunds",
    "retry": "identical replay",
    "holds": "closing reserve",
}


def load(file):
    return json.loads(file.read_text())


def save(file, value):
    file.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def run(tool, *args):
    r = subprocess.run([BIN / tool, *args], capture_output=True, text=True, timeout=45)
    if r.returncode:
        raise RuntimeError(r.stderr or r.stdout)
    return r.stdout


@contextmanager
def mcp(conf):
    p = subprocess.Popen([BIN / "knolo-mcp", "--config", conf],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def rpc(method, params, ident=None):
        packet = dict(jsonrpc="2.0", method=method, params=params)
        if ident is not None:
            packet["id"] = ident
        print(json.dumps(packet), file=p.stdin, flush=True)
        if ident is None:
            return
        for line in p.stdout:
            reply = json.loads(line)
            if reply.get("id") == ident:
                if "error" in reply or reply["result"].get("isError"):
                    raise RuntimeError(reply)
                return reply["result"]
        raise RuntimeError("Server stopped before returning a result")
    try:
        rpc("initialize", dict(protocolVersion="2025-06-18", capabilities={},
            clientInfo=dict(name="till-trace", version="1.0.0")), 1)
        rpc("notifications/initialized", {})
        yield rpc
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()


def verify(folder, receipt):
    pack = folder / "skills.v5"
    pin = load(folder / "pin.json")
    if hashlib.sha256(pack.read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("Pack does not match its pin")
    run("knolo", "verify", pack)
    outputs = {cmd: run("knolo", "receipt", cmd, receipt, "--pack", pack)
               for cmd in ("verify", "cite")}
    checked = json.loads(outputs["verify"])
    cited = json.loads(outputs["cite"])
    record = load(receipt)["receipt"]
    if not checked["ok"] or checked["decision"] != "allow" or record["hitCount"] != 1:
        raise ValueError("Expected one allowed result")
    if record["query"] != QUERIES[receipt.name.split(".")[0]]:
        raise ValueError("Mismatched query")
    if cited["pack"]["byteSha256"] != pin["sha256"] or checked["stateRoot"] != pin["stateRoot"]:
        raise ValueError("Unexpected receipt state root")
    return outputs


def build(tmp, out):
    managed = tmp / "empty"
    managed.mkdir()
    box = tmp / "box.json"
    run("knolo-box", "init", "--config", box, "--skills", HERE / "skills",
        "--managed-skills", managed, "--agent", "publisher")
    settings = load(box)["scopes"]
    assert not any(settings[k]["roots"] for k in ("memory", "transcripts", "files"))
    run("knolo-box", "build", "--config", box)
    src = tmp / ".knolo" / "box"
    pin = load(src / "pins.json")["scopes"]["skills"]
    out.mkdir()
    save(out / "pin.json", {k: pin[k] for k in ("sha256", "stateRoot")})
    for name in ["skills.v5", "policy.json"]:
        shutil.copyfile(src / name, out / name)
    conf = tmp / "mount.json"
    audit = tmp / "audit"
    audit.mkdir()
    run("knolo", "mount", "add", "sha256:" + pin["sha256"], "--path", out / "skills.v5",
        "--policy", out / "policy.json", "--config", conf, "--id", "till",
        "--agent", "receiver", "--audit-dir", audit)
    with mcp(conf) as rpc:
        for i, (card, query) in enumerate(QUERIES.items(), 2):
            before = set(audit.glob("qr_*.json"))
            reply = rpc("tools/call", dict(name="knolo_search",
                        arguments=dict(query=query, limit=1)), i)
            after = set(audit.glob("qr_*.json"))
            [receipt] = after - before
            [hit] = json.loads(reply["content"][0]["text"])["hits"]
            if not hit["excerpt"].startswith(f"source: skills/{card}/SKILL.md"):
                raise ValueError("Top hit does not match the expected source")
            dest = out / (card + ".receipt.json")
            run("knolo", "receipt", "export", receipt.stem, "--config", conf, "--out", dest)
            results = verify(out, dest)
            for name, content in results.items():
                (out / (card + "." + name + ".txt")).write_text(content)
            print(card, "ok")
    damaged = load(out / "deposit.receipt.json")
    damaged["receipt"]["query"] = "different question"
    bad = tmp / "modified.receipt.json"
    save(bad, damaged)
    try:
        run("knolo", "receipt", "verify", bad, "--pack", out / "skills.v5")
    except RuntimeError:
        print("Modified query rejected")
    else:
        raise ValueError("The verifier accepted an edited query")


def main():
    with tempfile.TemporaryDirectory() as path:
        home = Path(path).resolve()
        os.environ["HOME"] = str(home)
        if sys.argv[1:] == ["--build"]:
            build(home, PINNED)
        elif sys.argv[1:] == ["--smoke"]:
            build(home, home / "fresh")
        elif sys.argv[1:] == []:
            for card in QUERIES:
                result = verify(PINNED, PINNED / (card + ".receipt.json"))
                for action, raw in result.items():
                    recorded = load(PINNED / f"{card}.{action}.txt")
                    if recorded != json.loads(raw):
                        raise ValueError(f"Evidence drift for {card}, {action}")
                print(card, "recorded verification and citation match")
        else:
            raise SystemExit("usage: python3 demo.py [--smoke|--build]")


if __name__ == "__main__":
    main()
