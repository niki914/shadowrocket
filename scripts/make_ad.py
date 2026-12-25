#!/usr/bin/env python3
"""每日从 johnshall sr_ad_only.conf 剥离生成标准 RULE-SET 格式 ad.list。
sr_ad_only 带 [Rule] 头行且每行尾有 ,Reject 列, 直接远程引用未经设备实测;
剥离后本仓自发布, 格式与 Synlence .list 一致, 无悬念。"""
import datetime, pathlib, subprocess, urllib.request

SRC = "https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_ad_only.conf"
OUT = pathlib.Path(__file__).resolve().parent.parent / "ad.list"

def strip(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line == "[Rule]":
            continue
        if line.lower().endswith(",reject"):
            line = line[: -len(",Reject")]
        out.append(line)
    return out

def main() -> None:
    try:
        text = urllib.request.urlopen(SRC, timeout=60).read().decode("utf-8", "replace")
    except Exception:  # 本地代理对 urllib 偶发 503 时兜底 curl (CI 走上面一条)
        text = subprocess.run(["curl", "-fsL", "--retry", "5", "--retry-all-errors", SRC], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    rules = strip(text)
    assert len(rules) > 50000, f"ad rules suspiciously few: {len(rules)}"
    assert all(not r.lower().endswith(",reject") and r != "[Rule]" for r in rules)
    head = [
        "# AD / tracker REJECT 名单 (自动生成, 勿手改)",
        f"# SOURCE: {SRC}",
        f"# GENERATED: {datetime.date.today().isoformat()}",
        f"# TOTAL: {len(rules)}",
        "",
    ]
    OUT.write_text("\n".join(head + rules) + "\n", encoding="utf-8")
    print(f"wrote {OUT} rules={len(rules)}")

if __name__ == "__main__":
    main()
