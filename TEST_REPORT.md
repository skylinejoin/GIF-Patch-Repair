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

No original private GIF was available for retesting. No real-world benchmark, Windows test, or universal alignment guarantee is claimed.
