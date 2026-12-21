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
