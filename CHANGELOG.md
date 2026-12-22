# Changelog

All notable changes to `baseus-bs-oh102-research` (`oh102`) are documented in this file.

## [0.1.1] - 2026-12-21

Maintenance, packaging reliability, and flashing-safety hardening release. All generated firmware profiles remain **bit-for-bit identical** to `v0.1.0`.

### Fixed
- **Wheel and sdist packaging:** Bundled the 8051 assembly modules (`pd_dp_fixes.asm`, `pd_dp_fixes_15v5w.asm`) as package data inside `src/oh102_re/asm/` and loaded them via `importlib.resources` (with `MANIFEST.in` and `[tool.setuptools.package-data]`). Built `.whl` and `.tar.gz` artifacts now work outside a git checkout without `FileNotFoundError`.
- **Failure and rollback report persistence:** `flash_vl103_guarded()` now persists structured JSON telemetry inside a `finally:` block (`status`, `failed_stage`, `original_error`, `rollback_attempted`, `rollback_succeeded`, `rollback_report`, `secondary_rollback_error`, `final_known_state`). Secondary write failures while saving the JSON report never mask the original flashing exception.

### Security & Safety
- **Strict approved-image SHA-256 verification before flashing:** `flash_vl103_guarded()` now deterministically rebuilds the authorized repository profiles (`identity-check`, `pd-dp-fixes`, `pd-dp-fixes-15v5w`) from the verified stock `VL103 138.81.2.38` slice and requires the target image bytes to match one of those exact SHA-256 digests before touching SPI flash. Arbitrary CRC-valid binaries are unconditionally rejected.
- **Revised hardware recovery statements:** Updated `README.md`, `SECURITY.md`, and `docs/05-spi-flashing-safety.md` to state clearly that neither dual-bank `FW2` failover, WinUSB rollback, nor an external 3.3 V SPI programmer (`CH341A` + SOIC-8 clip) is an unconditional guarantee of recovery (external SPI recovery remains subject to PCB and flash electrical integrity).

### Verification & CI
- Added offline unit tests covering `importlib.resources` assembly sync, rejection of arbitrary CRC-valid images, Stage 3 failure + successful rollback telemetry, Stage 3 failure + failed rollback preserving both errors, and unwritable `--log` paths never masking the original exception.
- Upgraded GitHub Actions CI and Release workflows to test editable installs, built `.whl` packages, and built `.tar.gz` source distributions inside isolated virtual environments outside the repository directory.
- Verified unchanged deterministic profile hashes against stock `VL103 138.81.2.38` (`CRC 0x6111`):
  - `pd-dp-fixes`: `CRC 0x0AF3`, `SHA-256 9263bbd2dca7026de93753a493dd9f206bf6ba696f7b5953f14ddbcad86cdc8b`
  - `pd-dp-fixes-15v5w`: `CRC 0x4D49`, `SHA-256 a5814f6fbb64b287a49786549b71ce51774dd7134e31d53b8cbb0659e69a304b`

## [0.1.0] - 2026-12-21

Initial public release of hardware architecture documentation, 512 KiB `Puya P25Q40H` SPI flash layout, Realtek `"Dp1.4"` 4K@60Hz HDR10 verification, `VL103 138.81.2.38` 8051 reverse engineering, zero-dependency assembler/simulator, and guarded WinUSB SPI toolkit.
