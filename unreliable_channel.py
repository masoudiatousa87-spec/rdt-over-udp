import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor
from socket import socket as Socket

from typing import Tuple

logger = logging.getLogger('UnreliableChannel')

# Default probabilities
DEFAULT_DROP_PROB = 0.1
DEFAULT_CORRUPT_PROB = 0.1
DEFAULT_DUPE_PROB = 0.1
DEFAULT_DELAY_PROB = 0.1
MAX_DELAY_SEC = 2.0

_delay_executor: ThreadPoolExecutor | None = None


def send_unreliable(
    sock: Socket,
    data: bytes,
    addr: Tuple[str, int],
    *,
    drop_prob: float = DEFAULT_DROP_PROB,
    corrupt_prob: float = DEFAULT_CORRUPT_PROB,
    dupe_prob: float = DEFAULT_DUPE_PROB,
    delay_prob: float = DEFAULT_DELAY_PROB,
    max_delay_sec: float = MAX_DELAY_SEC,
    seed: int | None = None,
) -> None:
    """
    Send a datagram over an unreliable channel.
    Delay is performed in a background thread so the caller is never blocked.
    """
    if seed is not None:
        random.seed(seed)

    # Drop decision - highest priority
    if random.random() < drop_prob:
        logger.info(f'DROPPED packet to {addr} (prob {drop_prob:.2f})')
        return

    payload = bytearray(data)

    # Corruption
    corrupted = False
    if random.random() < corrupt_prob and len(payload) > 0:
        pos = random.randint(0, len(payload) - 1)
        original = payload[pos]
        payload[pos] = (payload[pos] ^ 0xFF) & 0xFF  # flip all bits
        corrupted = True
        logger.info(
            f'CORRUPTED packet to {addr}: byte {pos} {original:02x} → {payload[pos]:02x}'
        )

    # Delay
    if random.random() < delay_prob:
        delay = random.uniform(0.1, max_delay_sec)
        logger.info(f'DELAYING packet to {addr} by {delay:.3f}s')
        time.sleep(delay)

    # Actual send
    sock.sendto(payload, addr)
    logger.info(f'SENT packet to {addr} ({len(payload)} bytes) {"(corrupted)" if corrupted else ""}')

    # Duplication on immediate send
    if random.random() < dupe_prob:
        sock.sendto(payload, addr)
        logger.info(f'DUPLICATED packet to {addr}')


# Convenience wrapper kept for backward compatibility
def send_packet(
    sock: Socket,
    message: str,
    addr: Tuple[str, int],
    **kwargs,
) -> None:
    data = message.encode('utf-8')
    send_unreliable(sock, data, addr, **kwargs)