#!/usr/bin/env python3
"""发布前穷举验证: 按 shadowrocket.conf 的 first-match 顺序模拟分类。
断言全过才算 v1 可发布。用法: python3 check.py (无参: 拉上游; 支持本地文件复用见 fetch)"""
import pathlib, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
URLS = {
    "AD": "https://raw.githubusercontent.com/niki914/shadowrocket/main/ad.list",
    "YT": "https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/main/Rules/Shadowrocket/YouTube/YouTube.list",
    "GOOGLE": "https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/main/Rules/Shadowrocket/Google/Google.list",
    "CHINA": "https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/main/Rules/Shadowrocket/China/China.list",
}
LOCAL = {"AD": ROOT / "ad.list", "GEMINI": ROOT / "gemini.list"}

def fetch(key: str) -> str:
    if key in LOCAL and LOCAL[key].exists():
        return LOCAL[key].read_text(encoding="utf-8")
    def ok(t: str) -> bool:  # 防代理 503 错误页被当成名单 (curl 无 -f 时退出码仍为 0)
        return "DOMAIN" in t[:4096] and len(t) > 1000
    for _ in range(3):
        try:
            t = urllib.request.urlopen(URLS[key], timeout=60).read().decode("utf-8", "replace")
            if ok(t):
                return t
        except Exception:
            continue
    # 本地代理对 urllib 偶发 503 时兜底 curl -f (CI 走上面一条)
    t = subprocess.run(["curl", "-fsL", "--retry", "5", "--retry-all-errors", URLS[key]], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    if not ok(t):
        raise SystemExit(f"fetch bad data: {key} {URLS[key]}")
    return t

def parse(text: str) -> list[tuple[str, str]]:
    rules = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line == "[Rule]":
            continue
        p = line.split(",")
        if len(p) >= 2 and p[0] in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"):
            rules.append((p[0], p[1].lower()))
    return rules

# 与 shadowrocket.conf 严格同序: explicit -> AD -> YT -> GOOGLE -> GEMINI -> CHINA -> FINAL
EXPLICIT = [("DOMAIN-SUFFIX", "gvt2.com", "JP"), ("DOMAIN-SUFFIX", "gemini.google.com", "US"),
            ("DOMAIN-SUFFIX", "payments.google.com", "US"),
            ("DOMAIN", "pay.google.com", "US")]
LISTS = [(parse(fetch(k)), pol) for k, pol in
         [("AD", "REJECT"), ("YT", "JP"), ("GOOGLE", "US"), ("GEMINI", "US"), ("CHINA", "DIRECT")]]
YT_RAW = parse(fetch("YT"))

def hit(rule, host: str) -> bool:
    t, v = rule
    return host == v if t == "DOMAIN" else host == v or host.endswith("." + v) if t == "DOMAIN-SUFFIX" else v in host

def classify(host: str) -> str:
    host = host.lower()
    for t, v, pol in EXPLICIT:
        if hit((t, v), host):
            return pol
    for rules, pol in LISTS:
        if any(hit(r, host) for r in rules):
            return pol
    return "PROXY"

def main() -> None:
    fails = []
    def eq(host, want):
        got = classify(host)
        print(f"{'OK ' if got == want else 'FAIL'} {host:45s} -> {got} (want {want})")
        if got != want:
            fails.append((host, got, want))

    # 1. YouTube 全部后缀/精确域名穷举模拟: 0 漏进美国 (AD 里的 gvt2 由显式规则救回 JP)
    leaks = [v for t, v in YT_RAW if t in ("DOMAIN", "DOMAIN-SUFFIX") and classify(v) == "US"]
    print(f"YouTube domains={len(YT_RAW)} leaked_to_US={len(leaks)} {leaks[:5]}")
    if leaks:
        fails.append(("YT-exhaustive", leaks[:5], "0 leaks"))
    # 2-5. 样本断言
    for h in ["gemini.google.com", "generativelanguage.googleapis.com", "payments.google.com",
              "pay.google.com", "drive.google.com", "photos.googleusercontent.com"]:
        eq(h, "US")
    for h in ["www.youtube.com", "i.ytimg.com", "redirector.googlevideo.com",
              "yt3.googleusercontent.com", "youtu.be", "gvt2.com", "beacons.gvt2.com"]:
        eq(h, "JP")
    eq("www.google-analytics.com", "REJECT")   # AD 优先, 已拍板接受24条Google广告域名被Reject
    eq("www.baidu.com", "DIRECT")
    eq("unknown-overseas.example.com", "PROXY")
    if fails:
        print("\nFAILURES:", fails); sys.exit(1)
    print("\nALL CHECKS PASSED")

if __name__ == "__main__":
    main()
