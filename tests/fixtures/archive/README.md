# Arsip fixture

`golden_rag_pre_split.json` — fixture gabungan 23 kasus sebelum pemisahan
dev/holdout (C1, 2026-11-05). **Tidak dipakai evaluator.**

Digantikan oleh:
- `../golden_dev.json` — 29 kasus (15 asli + 14 regression guard C2)
- `../golden_holdout.json` — 8 kasus, dibekukan dengan `content_sha256`

Disimpan hanya untuk melacak asal-usul label; jangan dipakai sebagai gate.
