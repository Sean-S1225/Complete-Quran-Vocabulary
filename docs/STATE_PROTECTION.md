# Protected baseline — step 1

Private recovery snapshot: sibling directory `CompleteQuranVocabulary-private-backups/2026-11-27-pre-remediation`, outside this working tree. Its root is mode 0700 and copied regular files are mode 0600. Never publish this directory. It contains 696 manifest entries, original sources/notebooks, data, review decisions, media and audit artifacts. The virtual environment and Git internals are excluded; environment versions are recorded separately. Audit replay symlink targets are recorded as metadata; real source inputs are copied separately.

`manifest.json` is the **current pre-remediation** baseline. `files/audit_evidence/source_manifest.json` remains the historical audit baseline. Additional private files record baseline vocabulary IDs, installed environment and credential disposition. Restore testing copied the decision CSV and both frozen pickles to a temporary directory, verified bytes and parsed decision equality (278 rows / 188 accepted), without executing pickle contents. Every copied regular file's hash was verified against the original.

Restore into a fresh private directory, not over working decisions: select paths from `manifest.json`, copy from `files/`, verify SHA256, then compare parsed review rows. Do not run old notebook 03 against current decisions. This is a separate full copy on the same disk, **not an off-device disaster recovery backup**. Arrange an encrypted independent-device backup for disk-loss resilience; no such destination was available in this session.

## Credential disposition — D16 remains partially unresolved

Current shared 01 uses environment variables. No credential was used in this work. Original validity, rotation and external exposure cannot be established from the repository. Treat the historical credential as potentially exposed; the account owner must revoke/rotate it or provide evidence that it already was revoked. Do not reacquire authenticated data until that disposition is resolved. Private snapshots may retain sensitive historical material and remain access restricted. Removal from source is not proof of revocation.
