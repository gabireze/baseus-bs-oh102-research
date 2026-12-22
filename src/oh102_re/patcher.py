"""SHA-256-locked, deterministic offline patch builder for Baseus BS-OH102 VL103 (138.81.2.38).

Strictly offline: never opens USB devices and never modifies input backups.
Refuses any image whose SHA-256, CRC-16/USB, code-cave bytes, or hook guard bytes
do not match the verified Baseus BS-OH102 VL103 138.81.2.38 baseline (unless
`allow_synthetic=True` is explicitly set for offline unit testing).
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Dict, Tuple

from .asm8051 import assemble
from .constants import (
    STOCK_VL103_CRC16_USB,
    STOCK_VL103_SHA256,
    STOCK_VL103_VERSION,
    VL103_CAVE_END,
    VL103_CAVE_START,
    VL103_IMAGE_SIZE,
)
from .crc import crc16_usb, patch_vl103_crc, sha256_hex, verify_vl103_crc


@dataclass(frozen=True)
class HookSpec:
    offset: int
    expected_old: bytes
    replacement: bytes
    description: str


BASE_HOOKS: Tuple[HookSpec, ...] = (
    HookSpec(
        0x5867,
        bytes.fromhex("e4 90 2a 28"),
        bytes.fromhex("02 70 00 00"),
        "Common PD reset veneer (clear XDATA[0x2BE2])",
    ),
    HookSpec(
        0x5ABA,
        bytes.fromhex("02 15 99"),
        bytes.fromhex("02 70 10"),
        "Post-boot init veneer (clear XDATA[0x2BE2])",
    ),
    HookSpec(
        0x18FB,
        bytes.fromhex("20 3a 1c"),
        bytes.fromhex("02 71 00"),
        "Source-first Port A DRP attach policy when external PD power is active",
    ),
    HookSpec(
        0x0F46,
        bytes.fromhex("12 34 2b"),
        bytes.fromhex("12 71 80"),
        "Clean initial HPD state in Source+PD3 DP Status Update (Sink/PD2 stock)",
    ),
    HookSpec(
        0x13C3,
        bytes.fromhex("90 2a 39 e0"),
        bytes.fromhex("02 72 00 00"),
        "Src_Ready 300 ms HPD-gate safe DP Attention pump",
    ),
)

POWER_15V_HOOKS: Tuple[HookSpec, ...] = (
    HookSpec(
        0x2FCC,
        bytes.fromhex("12 28 87"),
        bytes.fromhex("12 72 80"),
        "15.0 V >= 2.60 A Fixed-PDO 5.0 W hub power reserve (quotient call)",
    ),
    HookSpec(
        0x2FD3,
        bytes.fromhex("12 28 87"),
        bytes.fromhex("12 72 80"),
        "15.0 V >= 2.60 A Fixed-PDO 5.0 W hub power reserve (remainder call)",
    ),
)


@dataclass(frozen=True)
class ProfileSpec:
    name: str
    asm_filename: str | None
    hooks: Tuple[HookSpec, ...]
    expected_labels: Dict[str, int]
    summary: str
    expected_stock_output_sha256: str | None = None
    expected_stock_output_crc16: int | None = None


PROFILES: Dict[str, ProfileSpec] = {
    "pd-dp-fixes": ProfileSpec(
        name="pd-dp-fixes",
        asm_filename="pd_dp_fixes.asm",
        hooks=BASE_HOOKS,
        expected_labels={
            "reset_veneer": 0x7000,
            "boot_veneer": 0x7010,
            "drp_source_first": 0x7100,
            "dp_status_clean_hpd": 0x7180,
            "dp_hpd_gate_guard": 0x7200,
        },
        summary="Source-preferred DRP attach policy + clean DP Status HPD + 300 ms HPD-gate safe Attention pump",
        expected_stock_output_sha256="9263bbd2dca7026de93753a493dd9f206bf6ba696f7b5953f14ddbcad86cdc8b",
        expected_stock_output_crc16=0x0AF3,
    ),
    "pd-dp-fixes-15v5w": ProfileSpec(
        name="pd-dp-fixes-15v5w",
        asm_filename="pd_dp_fixes_15v5w.asm",
        hooks=BASE_HOOKS + POWER_15V_HOOKS,
        expected_labels={
            "reset_veneer": 0x7000,
            "boot_veneer": 0x7010,
            "drp_source_first": 0x7100,
            "dp_status_clean_hpd": 0x7180,
            "dp_hpd_gate_guard": 0x7200,
            "power_reserve_15v": 0x7280,
        },
        summary="All pd-dp-fixes modules plus 5.0 W hub power reserve for 15.0 V >= 2.60 A Fixed PDOs",
        expected_stock_output_sha256="a5814f6fbb64b287a49786549b71ce51774dd7134e31d53b8cbb0659e69a304b",
        expected_stock_output_crc16=0x4D49,
    ),
    "identity-check": ProfileSpec(
        name="identity-check",
        asm_filename=None,
        hooks=BASE_HOOKS + POWER_15V_HOOKS,
        expected_labels={},
        summary="Read-only verification of stock SHA-256, CRC-16/USB, code cave, and all hook sites",
        expected_stock_output_sha256=STOCK_VL103_SHA256,
        expected_stock_output_crc16=STOCK_VL103_CRC16_USB,
    ),
}


def load_asm_source(filename: str, firmware_dir: Path | None = None) -> str:
    """Load an 8051 assembly source from an explicit dir or bundled package data."""
    if firmware_dir is not None:
        return (firmware_dir / filename).read_text(encoding="utf-8")
    return resources.files(__package__).joinpath("asm", filename).read_text(encoding="utf-8")


def default_firmware_dir() -> Path:
    """Locate the repository's `firmware/vl103_138_81_2_38` directory when running from a git checkout."""
    pkg_root = Path(__file__).resolve().parents[2]
    candidate = pkg_root / "firmware" / "vl103_138_81_2_38"
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f"Could not locate firmware assembly directory at {candidate}")


def validate_stock_image(
    stock: bytes,
    hooks: Tuple[HookSpec, ...] = BASE_HOOKS,
    *,
    allow_synthetic: bool = False,
) -> Dict:
    """Validate geometry, SHA-256, CRC-16/USB, erased cave, and hook guard bytes."""
    if len(stock) != VL103_IMAGE_SIZE:
        raise ValueError(f"Expected {VL103_IMAGE_SIZE} bytes, got {len(stock)}")

    digest = sha256_hex(stock)
    crc_ok, stored_crc, calc_crc = verify_vl103_crc(stock)
    if not crc_ok:
        raise ValueError(f"CRC-16/USB mismatch: stored=0x{stored_crc:04X}, computed=0x{calc_crc:04X}")

    if not allow_synthetic:
        if digest != STOCK_VL103_SHA256:
            raise ValueError(
                f"Input SHA-256 ({digest}) does not match Baseus BS-OH102 stock VL103 "
                f"{STOCK_VL103_VERSION} ({STOCK_VL103_SHA256}). Refusing to patch an "
                "unverified hardware/firmware revision."
            )
        if stored_crc != STOCK_VL103_CRC16_USB:
            raise ValueError(
                f"Input CRC-16/USB (0x{stored_crc:04X}) does not match stock 0x{STOCK_VL103_CRC16_USB:04X}"
            )

    if stock[VL103_CAVE_START:VL103_CAVE_END] != b"\xff" * (VL103_CAVE_END - VL103_CAVE_START):
        raise ValueError("CODE cave 0x7000..0x7FFD is not erased (0xFF)")

    for h in hooks:
        if len(h.expected_old) != len(h.replacement):
            raise ValueError(f"Hook length mismatch at 0x{h.offset:04X}: {h.description}")
        actual = stock[h.offset : h.offset + len(h.expected_old)]
        if actual != h.expected_old:
            raise ValueError(
                f"Hook guard failed at 0x{h.offset:04X} ({h.description}): "
                f"expected {h.expected_old.hex(' ')}, got {actual.hex(' ')}"
            )

    return {
        "valid": True,
        "synthetic_mode": allow_synthetic,
        "stock_version": STOCK_VL103_VERSION,
        "sha256": digest,
        "crc16_usb": f"0x{stored_crc:04X}",
        "checked_hooks": len(hooks),
        "cave_erased_bytes": VL103_CAVE_END - VL103_CAVE_START,
    }


def build_profile(
    stock: bytes,
    profile_name: str = "pd-dp-fixes",
    *,
    firmware_dir: Path | None = None,
    allow_synthetic: bool = False,
) -> Tuple[bytes, Dict]:
    """Deterministically build a patched 32 KiB VL103 image from a verified stock dump."""
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile {profile_name!r}; available: {', '.join(PROFILES)}")
    profile = PROFILES[profile_name]

    validation = validate_stock_image(stock, profile.hooks, allow_synthetic=allow_synthetic)

    if profile.asm_filename is None:
        return bytes(stock), {
            "profile": profile.name,
            "summary": profile.summary,
            "validation": validation,
            "mutated_bytes": 0,
            "output_sha256": validation["sha256"],
            "output_crc16_usb": validation["crc16_usb"],
        }

    asm_text = load_asm_source(profile.asm_filename, firmware_dir=firmware_dir)
    overlay, labels = assemble(
        asm_text,
        allowed_ranges=((VL103_CAVE_START, VL103_CAVE_END),),
    )

    for label_name, expected_addr in profile.expected_labels.items():
        actual_addr = labels.get(label_name)
        if actual_addr != expected_addr:
            raise ValueError(
                f"Label {label_name!r} resolved to 0x{actual_addr or 0:04X}, expected 0x{expected_addr:04X}"
            )

    patched = bytearray(stock)
    allowed_mutations = set(overlay.keys()) | {0x7FFE, 0x7FFF}
    for h in profile.hooks:
        patched[h.offset : h.offset + len(h.replacement)] = h.replacement
        allowed_mutations.update(range(h.offset, h.offset + len(h.replacement)))
    for addr, byte_val in overlay.items():
        patched[addr] = byte_val

    new_crc = patch_vl103_crc(patched)
    patched_bytes = bytes(patched)

    changed = [i for i, (a, b) in enumerate(zip(stock, patched_bytes)) if a != b]
    if not set(changed) <= allowed_mutations:
        raise ValueError("Internal safety error: byte mutated outside allowed hooks, cave, or CRC")

    crc_ok, stored_crc, calc_crc = verify_vl103_crc(patched_bytes)
    if not crc_ok or stored_crc != new_crc or calc_crc != new_crc:
        raise ValueError("Final CRC-16/USB verification failed")

    out_sha = sha256_hex(patched_bytes)
    if not allow_synthetic and profile.expected_stock_output_sha256 is not None:
        if out_sha != profile.expected_stock_output_sha256 or new_crc != profile.expected_stock_output_crc16:
            raise ValueError(
                f"Deterministic build mismatch: got sha256={out_sha}, crc=0x{new_crc:04X}; "
                f"expected sha256={profile.expected_stock_output_sha256}, "
                f"crc=0x{profile.expected_stock_output_crc16:04X}"
            )

    manifest = {
        "profile": profile.name,
        "summary": profile.summary,
        "synthetic_mode": allow_synthetic,
        "stock_version": STOCK_VL103_VERSION,
        "input_sha256": sha256_hex(stock),
        "input_crc16_usb": f"0x{crc16_usb(stock[:-2]):04X}",
        "output_sha256": out_sha,
        "output_crc16_usb": f"0x{new_crc:04X}",
        "reproducibility_verified": (not allow_synthetic),
        "overlay_bytes": len(overlay),
        "overlay_range": [f"0x{min(overlay):04X}", f"0x{max(overlay):04X}"],
        "hook_count": len(profile.hooks),
        "total_changed_bytes": len(changed),
        "hooks": [
            {
                "offset": f"0x{h.offset:04X}",
                "old": h.expected_old.hex(" "),
                "new": h.replacement.hex(" "),
                "purpose": h.description,
            }
            for h in profile.hooks
        ],
    }
    return patched_bytes, manifest
