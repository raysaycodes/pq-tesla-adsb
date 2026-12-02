from adsb_pq import constants


def test_message_layout_adds_up():
    # DF(5) + CA(3) + ICAO(24) + ME(56) + CRC(24) = 112
    assert 5 + 3 + 24 + constants.ME_PAYLOAD_BITS + constants.CRC_BITS == constants.MESSAGE_BITS
