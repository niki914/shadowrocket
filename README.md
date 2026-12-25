# Shadowrocket Config

A maintainable [Shadowrocket](https://apps.apple.com/app/shadowrocket/id932747118) configuration for iPhone and macOS. Import once; rule lists update daily from upstream, and the routing logic stays in one small, version-controlled file.

## Routing

First match wins:

| Traffic | Destination |
|---|---|
| Explicit exceptions (`gvt2.com`, Gemini, Google Pay) | Japan / US node groups (see below) |
| LAN and private networks | `DIRECT` |
| Ads and trackers | `REJECT` |
| YouTube | 🇯🇵 Japan node group (auto-selected by latency) |
| Google, Gemini, and Google services | 🇺🇸 US node group (auto-selected by latency) |
| China domain list | `DIRECT` |
| Everything else | 🚀 Node Selection (defaults to `PROXY`) |

There is deliberately no `GEOIP,CN` fallback: a domain is treated as domestic only if it appears in the China domain list.

## Quick Start

Requires your own nodes/subscription added inside Shadowrocket — this repository contains routing rules only, no nodes or credentials.

1. In Shadowrocket, add your nodes or subscription.
2. Import this configuration:
   `https://raw.githubusercontent.com/niki914/shadowrocket/main/shadowrocket.conf`
3. Enable configuration auto-update so the `update-url` in the config keeps it current.
4. Use the same link on both iPhone and macOS.

Groups 🇺🇸 US and 🇯🇵 Japan are `url-test` groups matched by node-name patterns (e.g. `US`, `USA`, `美国`, `洛杉矶`; `JP`, `Japan`, `日本`, `Tokyo`, `大阪`). If no nodes match, check your node names against the patterns in `shadowrocket.conf`.

## Updates

| Layer | Source | Cadence |
|---|---|---|
| Ad list (`ad.list`) | [johnshall/Shadowrocket-ADBlock-Rules-Forever](https://github.com/johnshall/Shadowrocket-ADBlock-Rules-Forever) `sr_ad_only.conf`, stripped to standard rule-set format by `scripts/make_ad.py` | Daily, via GitHub Actions at 08:30 (UTC+8) |
| Google / YouTube / China lists | [SynlenceLab/SynlenceRule](https://github.com/SynlenceLab/SynlenceRule), referenced directly by URL | Daily, per upstream |
| Gemini list (`gemini.list`) | Google AI domains, maintained in this repository | On change |
| Routing logic (`shadowrocket.conf`) | This repository | On change, delivered via `update-url` |

## Repository Layout

```
shadowrocket.conf          Entry-point configuration (groups, rule order, exceptions)
ad.list                    Ad/tracker REJECT list (generated — do not edit)
gemini.list                Google AI / Gemini domains
check.py                   Pre-publish verification of the routing rules
scripts/make_ad.py         Regenerates ad.list from upstream
.github/workflows/daily.yml  Daily ad.list regeneration + verification
```

## Verification

```bash
python3 check.py
```

Exhaustively simulates classification in configuration order and asserts, among others: no YouTube domain resolves to the US group, `gvt2.com` resolves to Japan, Gemini/Pay domains resolve to the US, and unknown overseas domains fall through to Node Selection.

## Daily Automation

`.github/workflows/daily.yml` runs daily (and on manual dispatch): it regenerates `ad.list`, runs `check.py`, and commits only if `ad.list` changed. A failed verification blocks the commit.
