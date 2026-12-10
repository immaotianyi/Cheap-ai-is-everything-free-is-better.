# Backup recovery

The source backup contains the exact 16 wrapper files at commit 84add14850e5319527831f62c7285cdff82a5e1d. The ZIP is an uncompressed reconstruction; its internal file bytes are unchanged.

- Source backup SHA-256: 029e82c239be2049b733c9b41215db4e4db2e1038be3a70c6e30bb6b13d63955 (97,502 bytes).
- Original local source ZIP SHA-256: b19c09030cd7eb59ffa7a809708eaeb2c61d515107d070b0371e9149936457c7.
- Original local complete skill ZIP SHA-256: 56b5668247b20a4cae43f38ce4d740162c6c242d88d713e0795b0bb43015d98d.
- Original bundled PPT Master ZIP SHA-256: 365710a46c0515d1befeb95ff81d69fa2e9f05dc62d00ec4843b2d887119f6a2.

## Verified recovery build

PPT Master v6.11.0 is pinned to upstream commit f2f03da8f81bea8eec6ab680809fcf106cb20041. The recovery script verifies the normalized content manifest of all 12,962 runtime files against the original package, excluding upstream scripts/tests, and runs the original attribution guard. It repairs 30 malformed Chinese paths in the original ZIP, repackages the runtime, updates the bundled archive hash in the recovered installer, and preserves the original wrapper source backup unchanged.

The recovery workflow is designed to generate skill.zip, infra-wrapper-source.zip, ppt-master-v6.11.0.zip, SHA256SUMS.txt, and recovery-report.json and publish them at https://github.com/immaotianyi/Cheap-ai-is-everything-free-is-better./releases/tag/infra-v3.0.0-recovery . The release is available only after the workflow succeeds. The rebuilt installer is not the original byte-for-byte binary.

For manual recovery, check out the exact pinned upstream commit and run:

```bash
python3 backups/rebuild_backups.py --source-zip backups/infra-wrapper-source.zip --upstream /path/to/ppt-master/skills/ppt-master --out dist
```

The script refuses a mismatched upstream or source archive. The generated installer is self-contained.
