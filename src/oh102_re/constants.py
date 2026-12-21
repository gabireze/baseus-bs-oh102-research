"""Hardware, SPI flash, and firmware constants for Baseus BS-OH102 (VL822 06D4 + VL103 138.81.2.38)."""
from __future__ import annotations

# USB Identifiers observed on Baseus BS-OH102 (StarJoy 8-in-1, VL822 rev 06D4)
USB_VID_VLI = 0x2109
USB_PID_VL822_SS = 0x0822       # USB 3.2 Gen 2x1 SuperSpeed Hub (10 Gbps)
USB_PID_VL822_HS = 0x2822       # USB 2.0 High-Speed Hub (480 Mbps)
USB_PID_VL822_BILLBOARD = 0x8818  # Internal USB Billboard bridge (Port 5, class 0x11)
USB_REV_VL822_TARGET = "06D4"

USB_VID_TERMINUS = 0x1A40
USB_PID_TERMINUS_HUB = 0x0101   # Secondary 4-port USB 2.0 hub
USB_VID_ASIX = 0x0B95
USB_PID_AX88179A = 0x1790       # Gigabit Ethernet (USB 3.0, CDC-NCM / vendor)

# Shared SPI NOR Flash (Puya P25Q40H, 4 Mbit = 512 KiB, 3.3 V)
SPI_FLASH_SIZE = 524_288        # 0x80000 bytes (512 KiB)
SPI_SECTOR_SIZE = 4_096         # 0x1000 bytes (4 KiB erase sector)
SPI_PAGE_CHUNK = 64             # 64-byte USB control-transfer chunk
EXPECTED_JEDEC_P25Q40H = bytes.fromhex("856013")

# SPI Flash memory map
VL822_REGION_START = 0x00000
VL822_REGION_END = 0x20000      # 128 KiB (header, VL822 code 0x02000..0x0A021, factory block 0x1F000..0x1F03F)
VL103_FW1_START = 0x20000
VL103_FW1_END = 0x28000         # 32 KiB active VL103 firmware bank (FW1)
VL103_FW2_START = 0x28000
VL103_FW2_END = 0x30000         # 32 KiB dual-bank fallback VL103 firmware bank (FW2)
SPI_TAIL_START = 0x30000
SPI_TAIL_END = 0x80000          # 320 KiB unused/erased tail (0xFF)

# Hard write boundaries for guarded VL103 bank operations (NEVER overlaps VL822!)
GUARDED_WRITE_LO = VL103_FW1_START
GUARDED_WRITE_HI = VL103_FW2_END

# VL103 8051 firmware image geometry
VL103_IMAGE_SIZE = 0x8000       # 32 KiB
VL103_CAVE_START = 0x7000
VL103_CAVE_END = 0x7FFE         # 0x7FFE..0x7FFF stores little-endian CRC-16/USB

# Verified stock reference hashes for Baseus BS-OH102 (VL822 06D4 + VL103 138.81.2.38)
# NOTE: Hashes are used strictly to verify compatibility of a user-supplied dump;
# no proprietary firmware bytes are distributed in this repository.
STOCK_VL103_VERSION = "138.81.2.38"
STOCK_VL103_SHA256 = "fedf2a43c9cf8b8dfbad6e773d9af59e6a5ff7417d53ce0b260d94f615e8fd56"
STOCK_VL103_CRC16_USB = 0x6111
