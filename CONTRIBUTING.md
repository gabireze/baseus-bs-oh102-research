# Contributing

Contributions, hardware revision reports, and technical corrections are welcome!

## Rules Before Opening a Pull Request or Issue

1. **Never commit or attach proprietary binaries** (`.bin`, `.rom`, `.cab`, `.pdf` vendor datasheets, or full stock ROM disassemblies).
2. **Never post personal identifiers** such as USB serial numbers, Ethernet MAC addresses, or host-identifying logs.
3. **Clearly classify evidence** in technical documentation as one of:
   - *Physical Hardware Measurement* (observed directly on hardware),
   - *Static Analysis* (derived from inspecting firmware/descriptors), or
   - *Simulation* (verified inside `Sim8051`).
4. **Keep the test suite 100% offline and dependency-free:** every test must pass via `pytest` using synthetic in-memory images with no external binaries or attached hardware.

## Reporting Another Baseus BS-OH102 Hardware Revision

If your Baseus BS-OH102 unit has a different `VL822` revision, SPI JEDEC ID, or `VL103` firmware version, you can help expand the hardware compatibility table by sharing **metadata only**:

- Output of `oh102 inspect <your-dump.bin>` (hashes, bank status, CRC validity — **not** the `.bin` file itself).
- USB VID/PID/bcdDevice tree (`lsusb -t` / Windows Device Manager hardware IDs).
- DPCD / video bridge vendor OUI and firmware revision (if measured on Linux via `/dev/drm_dp_aux*`).

## Local Development

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## Reports and pull requests

[Choose a structured form](https://github.com/gabireze/baseus-bs-oh102-research/issues/new/choose) or review the [evidence and privacy rules](COMPATIBILITY.md). Use one issue per unit across both projects.

Use [GitHub Issues](https://github.com/gabireze/baseus-bs-oh102-research/issues) in English for reproducible bugs, feature requests and design discussions. Include the software version, expected outcome and a minimal synthetic example. Search closed issues first. Send security concerns through [private reporting](SECURITY.md) instead.

Fork the repository, create a topic branch and open a pull request against `main`. Explain the change, limitations and test results. Submit original work under the project MIT license. Every substantial feature must include new automated tests. Add a regression for a bug fix where practical. Keep firmware, device identifiers and raw logs out of the repository. Resolve review conversations and address compiler, test and analysis warnings before merge.

## Reproduce the offline checks

In a fresh CPython 3.12 environment at the repository root, run the following commands. No device is needed.

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements-ci.txt -r requirements-coverage.txt
python -m pip install --no-deps --no-index --no-build-isolation -e .
python -W error::SyntaxWarning -m compileall -q -f src scripts tests fuzz
python -m coverage run --source=src --branch -m pytest -v
python -m coverage report --precision=2 --fail-under=90
python -m coverage report --include='*/crc.py' --fail-under=100
python -m build --no-isolation
python scripts/verify_dist_artifacts.py --dist-dir dist
python scripts/release_sbom.py dist
python scripts/release_sbom.py dist --check
```

The required Ubuntu 3.12 job measures combined statement and branch coverage across all of `src`, including the USB transport. CI requires at least 90% combined coverage, 90% of statements and 90% of branches. CRC coverage must remain at 100%. Increase floors as stable coverage improves. Review the JSON artifact for uncovered paths. The separate Linux differential suite requires SDCC and uCsim. Install those tools before running `REQUIRE_SDCC=1 pytest tests/test_sdcc_differential.py`. [Fuzzing](fuzz/README.md) has its own lock and required job. No transport or hardware coverage is implied by simulation.

Refresh the coverage lock with `uv pip compile --python-version 3.12 --python-platform x86_64-unknown-linux-gnu --generate-hashes --no-header --only-binary :all: --index-url https://pypi.org/simple --upgrade requirements-coverage.in -o requirements-coverage.txt`. Review all changes. Release builds use the separate CI lock.

## Workflow and dependency checks

Pull requests to main, main pushes and weekly runs use [security.yml](.github/workflows/security.yml). Run `actionlint` and `zizmor --offline --pedantic .github/workflows` with the versions in that workflow. When updating standalone tools, verify the Linux archive digests against upstream releases before replacing them.

In a fresh Python 3.12 Linux environment run the following from the repository root. This audit needs PyPI network access and is separate from offline tests.

```sh
python -m pip install --require-hashes --only-binary=:all: -r requirements-security.txt
python -m pip check
python -I scripts/audit_locks.py
```

The audit includes pins for other platforms and interpreters, without installing the audited set. It checks published advisories, not unknown defects. Investigate failures before merging. Update affected inputs, regenerate locks and rerun tests. Refresh the audit tool lock as follows.

```sh
uv pip compile --python-version 3.12 --python-platform x86_64-manylinux_2_28 --generate-hashes --no-header --only-binary :all: --index-url https://pypi.org/simple --upgrade requirements-security.in -o requirements-security.txt
```
