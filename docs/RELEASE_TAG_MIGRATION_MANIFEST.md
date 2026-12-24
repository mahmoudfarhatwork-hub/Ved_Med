# Historical release/tag migration manifest

**Source:** `veterinarydev-png/Ved_Med`  
**Canonical target:** `mahmoudfarhatwork-hub/Ved_Med`  
**Snapshot date:** 19 December 2026

This file records the nine published source releases and their immutable source commit/asset fingerprints. It is a recovery manifest only: it does **not** create Git tags, GitHub Releases, or upload release assets into the canonical repository.

## Published tags

| Tag | Source commit | Published (UTC) | Installer asset | Size (bytes) | SHA-256 |
|---|---|---|---|---:|---|
| `v0.4.20` | `710f20a1110624bf57dd85073ec1c930adccbf0e` | 2026-11-26 20:39:54 | `Vet.med_0.4.20_x64-setup.exe` | 1,992,004 | `09f895fc5a6c731559092138b2e51a0535c805123409f65eb729ec3e93f8d440` |
| `v0.4.19` | `cc61886ac9e80e3a786ec37dea162ecd85f4fd56` | 2026-11-24 08:39:08 | `Vet.med_0.4.19_x64-setup.exe` | 1,990,700 | `0bf4b98004c710c6c0b3896c0a74b02cc24db5225c2190bbbb2b13101c794ec2` |
| `v0.4.18` | `10569b1a3a3785246664a727f4d9c1f1791b49a7` | 2026-11-24 08:19:03 | `Vet.med_0.4.18_x64-setup.exe` | 1,989,177 | `79bb36ac16ea344542504dfa4674d3be33a8c3b7038fdd05531963722f094d9d` |
| `v0.4.17` | `adc9ada5ed5363ca9b74e43f4fb0670b1332432d` | 2026-11-23 21:08:22 | `Vet.med_0.4.17_x64-setup.exe` | 1,991,583 | `dad3cec1a2dd3a99aeda5449fd839a484c2af1dbe4a7a7cec4e7f69986e5c1b3` |
| `v0.4.16` | `90ffeeb5af18892dc0ad01ae1472311872e3d6fd` | 2026-11-23 17:39:34 | `Vet.med_0.4.16_x64-setup.exe` | 1,986,125 | `bde9dfe63cc27c6befeeea7b940f1a235f5485313890af0646f5050479033630` |
| `v0.4.15` | `dab0d0e1ea5d3045e955a79c6257ef17ba1f1c22` | 2026-11-23 16:16:41 | `Vet.med_0.4.15_x64-setup.exe` | 1,982,392 | `74507cb0ad3d24f14c9faad26c6793319841d7711b7ae542836522c80067c0ef` |
| `v0.4.14` | `3e12cb007b0ea1a0311d7e3ffdd7ec8d1e84c77` | 2026-11-23 06:20:39 | `Vet.med_0.4.14_x64-setup.exe` | 1,980,082 | `057d071bb4137cc54b663189665b35d6790ac5ce46d574edf75c5727c990dc09` |
| `v0.4.13` | `c99b5b03ebc6eaf7e30018c0b6414d62f754eb08` | 2026-11-23 05:20:42 | `Vet.med_0.4.13_x64-setup.exe` | 1,976,621 | `f0bbc97d700e78fe63ab6af1573eaa01a132d3f1e90face91bfce15f569b74a7` |
| `v0.4.12` | `c46ee2d704fed062f6632f3674998ceb581a59fa` | 2026-11-22 19:15:38 | `Vet.med_0.4.12_x64-setup.exe` | 1,972,222 | `f79231aaa0cdd22fe03d88b141985660342faf9f7644b7d4828171d0b9ee73f5` |

Each published release also contains `Vet-med-release-manifest.txt` (377 bytes). Its digest is recorded in the source GitHub Release metadata and can be re-read before a future asset transfer.

## Transfer status and rules

- Source contains 9 published tags/releases plus 15 draft PR/test-build releases.
- The canonical target currently has no Git tags and 17 draft test-build releases; those drafts are not production releases and must not be promoted or treated as matching source assets.
- No source EXE has been copied into the target by this synchronization.
- To finish the actual release migration, recreate each lightweight tag at its exact source commit, create the matching published GitHub Release, upload the original EXE and release manifest, then verify uploaded bytes against the SHA-256 values above.
- Do not create a tag against a snapshot-only commit. The source commit SHA in this table is the authoritative tag target.
- Original release publication time and original Git commit ancestry cannot be recreated merely by copying the source file tree.

