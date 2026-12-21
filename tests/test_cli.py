"""CLI integration tests for `oh102`."""
from __future__ import annotations

import json
from pathlib import Path

from oh102_re.cli import main


def test_cli_inspect_512k_and_32k(tmp_path: Path, synthetic_spi_512k: bytes, synthetic_vl103_rom: bytes, capsys):
    spi_file = tmp_path / "dump.bin"
    spi_file.write_bytes(synthetic_spi_512k)
    rc = main(["inspect", str(spi_file)])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["image_type"] == "spi_flash_512k"
    assert out["vl103_fw1"]["crc_valid"] is True

    vl_file = tmp_path / "vl103.bin"
    vl_file.write_bytes(synthetic_vl103_rom)
    rc2 = main(["inspect", str(vl_file)])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["image_type"] == "vl103_32k"


def test_cli_verify_rejects_unmatched_revision(tmp_path: Path, synthetic_vl103_rom: bytes, capsys):
    vl_file = tmp_path / "vl103.bin"
    vl_file.write_bytes(synthetic_vl103_rom)
    rc = main(["verify", str(vl_file)])
    assert rc == 1
    assert "does not match Baseus BS-OH102 stock VL103" in capsys.readouterr().err
