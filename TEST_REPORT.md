# Test report

本轮实测环境：Linux / Python 3.13.5 / OpenCV 4.13.0 / Pillow 12.3.0 / NumPy 2.3.5。

## Automated regression

```text
test_alignment_and_protection (test_repair.RepairTests.test_alignment_and_protection) ... ok
test_cli (test_repair.RepairTests.test_cli) ... ok
test_empty_and_protected_masks_fail (test_repair.RepairTests.test_empty_and_protected_masks_fail) ... ok
test_mask_size (test_repair.RepairTests.test_mask_size) ... ok
test_metadata_and_existing_file (test_repair.RepairTests.test_metadata_and_existing_file) ... ok
test_no_loop_metadata (test_repair.RepairTests.test_no_loop_metadata) ... ok
test_static_edit_boundary (test_repair.RepairTests.test_static_edit_boundary) ... ok
test_transparency_rejected (test_repair.RepairTests.test_transparency_rejected) ... ok
test_unreliable_tracking_fails (test_repair.RepairTests.test_unreliable_tracking_fails) ... ok

----------------------------------------------------------------------
Ran 9 tests in 2.516s

OK
```

## Synthetic end-to-end example

Executed the README demo workflow against generated geometric artwork; output GIF was reopened by the tool and validated. Source/output size: 240 × 180; frames: 4; durations: [80, 120, 160, 200] ms; GIF loop field: 2.

| Frame (zero-based) | Effective mask pixels | Changed RGB pixels | Alignment inliers |
|---:|---:|---:|---:|
| 0 | 258 | 258 | 127 |
| 1 | 258 | 258 | 117 |
| 2 | 258 | 258 | 120 |
| 3 | 258 | 258 | 113 |

The protected pixels and pixels outside the effective mask were checked before GIF palette quantization. The synthetic alignment and protection test also checked that repair reduced total RGB error relative to the known clean synthetic target.

No original private GIF was available for retesting. This initial Linux result alone is not a real-world benchmark, Windows test, or universal alignment guarantee. Later physical Windows candidate verification is recorded separately below.

## Post-v0.1.0 output publication hardening (candidate)

Read-only baseline: `61d3762d2a8bb084f73eaf3b9297024635c2e793`. Candidate tests on Linux / CPython 3.12.16 / OpenCV 4.13.0 / Pillow 12.3.0 / NumPy 2.3.5: **14 tests passed** (2.049 seconds). The nine previous tests remain green. New regressions cover:

- Simulated ENOSPC during file sync leaves no published output and cleans the temporary file.
- A destination created after the existence check is not replaced; its bytes remain unchanged.
- Simulated unsupported rename/link operation fails without publishing a partial output.
- A pre-existing file at any of the four generated demo paths prevents writes.
- A late demo-file collision is rejected by exclusive creation.

The README's CLI workflow completed using fresh generated data, preserved a 4-frame result with durations 80/120/160/200 ms and loop metadata 2. Re-running generator or repair into occupied filenames failed (nonzero status); the original GIF and published output SHA-256 values were unchanged.

Tested implementation commit: `64e300a8aaa95a212fc03d436d710183bf1909cb` (tree `281094b38d7cb30302c168d40fb17a4db6b10ec1`). The exact candidate patch was hash-checked before applying to the same baseline on a physical Windows computer. Windows / CPython 3.12.14 (AMD64) / OpenCV 4.13.0 / Pillow 12.3.0 / NumPy 2.3.5: **14 tests passed** (1.122 seconds). This includes the actual Windows no-replace `os.rename` path; Linux exercised the actual no-replace hard-link path. The same synthetic CLI workflow produced four frames with durations 80/120/160/200 ms and loop metadata 2; both repeated demo generation and repeated repair rejected conflicting output names. SHA-256 values for all five existing files (the input GIF, repaired GIF and three masks) were unchanged after those failures.

The failure regressions simulate I/O errors; they are not actual disk-full, power-loss or exotic-filesystem tests. No real private animation was used. Publication preserves existing output names, not crash durability of the directory entry after OS/power failure. New hosted CI on the hardened candidate has not yet been run; the additional documentation records physical verification without changing the tested implementation or tests.
