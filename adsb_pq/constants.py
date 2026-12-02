"""1090ES channel constants. Verify against open references (Sun, pyModeS) before citing."""

MESSAGE_BITS = 112
ME_PAYLOAD_BITS = 56
CRC_BITS = 24
MESSAGE_DURATION_US = 120  # 8 us preamble + 112 us data at 1 Mbit/s
