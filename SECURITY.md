# Security, Legal Scope, and Hardware Safety Policy

## 1. Independent Research & Non-Affiliation

This repository is an independent, non-commercial hardware and firmware research project created for technical study, interoperability analysis, verification, and reproducible embedded-systems education.

It is **not affiliated with, endorsed by, or sponsored by** Baseus, VIA Labs, Realtek, ASIX Electronics, Puya Semiconductor, Terminus Technology, or any other trademark holder. All product names, model numbers, and silicon designations are used strictly for nominative hardware identification.

## 2. Intellectual Property Hygiene

- **No proprietary vendor firmware binaries** (stock or modified `.bin` / `.rom` / `.cab` files) are stored or distributed in this repository.
- **No proprietary datasheets or full ROM disassemblies** are redistributed here.
- All Python source code, 8051 assembly modules, test suites, diagrams, and technical write-ups in this repository are **100% original work** released under the MIT License.
- Users wishing to inspect or rebuild firmware must dump the SPI flash from **their own physical hardware**.

## 3. Hardware Flashing Risk — Use at Your Own Risk

> **WARNING:** Erasing or programming SPI NOR flash on a live USB-C hub carries an inherent risk of **permanently bricking the device** if USB connectivity drops, power is interrupted, or your unit contains a different PCB revision, SPI flash IC, or controller firmware.

- The read/write SPI transport (`oh102 dump`, `oh102 flash`, `oh102 restore`) was physically validated on the **author's own Baseus BS-OH102 unit** (`VL822 06D4` + `VL103 138.81.2.38` + `Puya P25Q40H`), including a non-destructive canary erase/program cycle at `0x07F000` and multiple full dual-bank `FW1`/`FW2` flash-and-restore cycles.
- **No guarantee is made for any other unit.** Manufacturers routinely substitute ICs or firmware revisions without changing retail model numbers.
- **Hard limits of dual-bank `FW2` failover and recovery:** Mirroring the factory image into `FW2` (`0x28000–0x2FFFF`) protects against interrupted writes or CRC-16 mismatches in `FW1`, **not** against a CRC-valid firmware image that deadlocks after boot, USB drops during rollback, or loss of Billboard (`2109:8818`) enumeration. An external 3.3 V SPI programmer (e.g., `CH341A` verified for 3.3 V logic with an SOIC-8 test clip) provides a USB-independent hardware recovery path, still subject to the electrical integrity of the PCB and SPI flash IC. Neither WinUSB recovery nor external SPI programming is an unconditional guarantee.

## 4. Report a vulnerability privately

Use [GitHub private vulnerability reporting](https://github.com/gabireze/baseus-bs-oh102-research/security/advisories/new) for security issues or safety regressions that could cause an unintended write or device damage. Include the tool version, a minimal reproduction using synthetic data, expected behavior and observed behavior. Wait for coordinated disclosure before posting details publicly.

For non-sensitive compatibility questions, open a regular issue with the model and revision. Omit proprietary dumps, serial numbers, network identifiers and personal paths from all reports.

## 5. Supply chain checks

- Dependency Review checks proposed changes for high and critical advisories, including development dependencies. Dependabot checks Python requirements and Actions monthly.
- Pin each action to a full upstream commit SHA and retain its release tag in a comment. Keep checkout credentials disabled.
- OpenSSF Scorecard runs weekly and on demand. Review the Actions job summary. The workflow does not submit results to the Scorecard API.
- Create version tags from commits already merged into main. The build job tests and verifies packages with read-only access. Only the tag-triggered publishing job can attest and publish them.
