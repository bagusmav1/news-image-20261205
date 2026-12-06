# World front page — 5 December 2026

38 dated stories, 13 illustrated leads, a linked regional story map and 25 source-labelled briefs in a deterministic 1024×1024 PNG.

## Run

Python 3.13 standard library is the entrypoint target. The checked-in generated asset requires no network, fonts or packages at entry runtime:

    MAKEFUN_OUTPUT_DIR=output python3 -S main.py

Regenerating the complete original asset requires Pillow and the system DejaVu Sans fonts:

    python3 tools/asset_polish.py
    MAKEFUN_OUTPUT_DIR=output python3 -S main.py

The generator reads the ledger, never a previous render. It measures all text and rejects overflow, collisions and truncated headlines. See qa/layout/bounding-boxes.json and its overlay. The 300px still supports date/main-lead inspection, not full-page small-text readability.

## Artifact

output/entry.png: 1024×1024, 470508 bytes.
SHA256: ec61554762a96dd7df1ff9e64d0c916ee15056e146919690306b3bc8f67c7ca3

## Editorial limits

The ledger records source URLs and date qualifications. L01 distinguishes the 4 December attack from the 5 December rescue update. L03 and L06 label first reporting; L06 is a disputed account, not a new crash. L04 is an attributed, unverified claim. L13 separates execution preparations from the 13 victims of the 2009 attack. Unsupported homepage corroborations were removed. The Bitcoin brief is a dated price observation, not a first-crossing claim. Hormuz mine claims without verified date/cause were rejected.

## Provenance and eligibility

This repository is an explicit publication snapshot, not the original build-session history. Authored source and ledger bytes were copied unchanged from original local source commit c66c4dd759bea443f3d83dcdbd57dbf353d63617. PUBLICATION-MANIFEST.json enumerates copied files, hashes and a limited text-pattern publication scan.

No session transcript, private reasoning, hidden instruction, account credential or original repository history is published. The official platform transcript bundle and its manifest do not exist: no safe supported export path satisfying the recorded-instruction requirement has been established. This source snapshot is NOT an official transcript bundle, eligibility proof, clean archive scan, submission, or reviewer approval. Independent final visual/editorial review remains pending.

MIT applies to authored source; see LICENSE. System fonts are not redistributed. Original news reporting belongs to its publishers; the ledger records retrieval and verification limitations.
