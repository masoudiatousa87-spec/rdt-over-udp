import struct

def calculate_checksum(data: bytes) -> int:
    """
    Internet checksum (RFC 1071 : https://datatracker.ietf.org/doc/html/rfc1071).
    For verification, the result should be 0x0000 (or 0xFFFF in some interpretations)
    when the checksum field itself is included in the data.
    """
    if len(data) % 2 == 1:
        data += b'\x00'  # Pad to even length
    total = 0

    # Sum 16-bit words in network byte order
    for i in range(0, len(data), 2):
        word = struct.unpack('!H', data[i:i + 2])[0]
        total += word

    # Fold all carries (RFC 1071 requirement)
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)

    # One's complement
    return (~total) & 0xFFFF


# if calculate_checksum(entire_packet_with_checksum_included) == 0 or == 0xFFFF: valid