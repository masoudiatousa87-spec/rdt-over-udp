import logging
import socket
import struct
import threading
from typing import Tuple, Optional

from checksum import calculate_checksum
from common import SERVER_HOST, SERVER_PORT, BUFFER_SIZE
from unreliable_channel import send_unreliable

logger = logging.getLogger('RDT')

# segment types
TYPE_DATA = 0
TYPE_ACK = 1

# Header format: type(1) + seq(1) + length(2) + checksum(2) = 6 bytes
HEADER_FORMAT = '!BBH H'
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)



# RDT timeout (seconds) – tunable
RDT_TIMEOUT = 0.5

# Probabilities – can be overridden
DEFAULT_DROP_PROB = 0.15
DEFAULT_CORRUPT_PROB = 0.15
DEFAULT_DUPE_PROB = 0.1
DEFAULT_DELAY_PROB = 0.2
MAX_DELAY_SEC = 2.0


class RdtSegment:
    """Helper to build and parse segments."""

    @staticmethod
    def make_data(seq: int, payload: bytes) -> bytes:
        """Create a DATA segment."""
        length = len(payload)
        header = struct.pack(HEADER_FORMAT, TYPE_DATA, seq, length, 0)
        checksum = calculate_checksum(header + payload)
        header = struct.pack(HEADER_FORMAT, TYPE_DATA, seq, length, checksum)
        segment = header + payload
        logger.debug(f'Created DATA seq={seq} len={length} checksum=0x{checksum:04x}')
        return segment

    @staticmethod
    def make_ack(seq: int) -> bytes:
        """Create an ACK segment (no payload)."""
        header = struct.pack(HEADER_FORMAT, TYPE_ACK, seq, 0, 0)
        checksum = calculate_checksum(header)
        header = struct.pack(HEADER_FORMAT, TYPE_ACK, seq, 0, checksum)
        logger.debug(f'Created ACK for seq={seq} checksum=0x{checksum:04x}')
        return header

    @staticmethod
    def parse(segment: bytes) -> Tuple[int, int, int, bytes]:
        """
        Returns (type, seq, payload_length, payload).
        Raises ValueError if checksum invalid or malformed.
        """
        if len(segment) < HEADER_SIZE:
            raise ValueError('Segment too short')

        checksum = calculate_checksum(segment)
        if not (checksum == 0 or checksum == 0xFFFF) :
            raise ValueError('Checksum failed')

        typ, seq, length, _ = struct.unpack(HEADER_FORMAT, segment[:HEADER_SIZE])

        payload = segment[HEADER_SIZE:HEADER_SIZE + length]
        if len(payload) != length:
            raise ValueError('Payload length mismatch')

        return typ, seq, length, payload


class RdtSender:
    """
    Reliable sender over unreliable UDP.
    Public methods:
        rdt_send(data: bytes)
        close()
    """

    def __init__(
        self,
        server_addr: Tuple[str, int] = (SERVER_HOST, SERVER_PORT),
        drop_prob: float = DEFAULT_DROP_PROB,
        corrupt_prob: float = DEFAULT_CORRUPT_PROB,
        dupe_prob: float = DEFAULT_DUPE_PROB,
        delay_prob: float = DEFAULT_DELAY_PROB,
        max_delay_sec: float = MAX_DELAY_SEC,
    ):
        self.udpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udpSocket.bind(('', 0))
        self.serverAddr = server_addr
        self.probs = {
            'drop_prob': drop_prob,
            'corrupt_prob': corrupt_prob,
            'dupe_prob': dupe_prob,
            'delay_prob': delay_prob,
            'max_delay_sec': max_delay_sec,
        }

        self.currentSeq = 0
        self.stateLock = threading.Lock()
        self.timer: Optional[threading.Timer] = None
        self.outstandingPacket: Optional[bytes] = None

        logger.info('RdtSender initialized')

    def _start_timer(self):
        if self.timer:
            self.timer.cancel()
        self.timer = threading.Timer(RDT_TIMEOUT, self._timeout)
        self.timer.start()
        logger.debug('Timer started')

    def _timeout(self):
        with self.stateLock:
            if self.outstandingPacket is None:
                return
            logger.warning('Timeout – resending packet')
            send_unreliable(self.udpSocket, self.outstandingPacket, self.serverAddr, **self.probs)
            self._start_timer()

    def rdt_send(self, data: bytes):
        """Called by upper layer to send a message reliably."""
        with self.stateLock:
            if self.outstandingPacket is not None:
                logger.error('rdt_send called while waiting for ACK – blocking not allowed in this simple FSM')
                raise RuntimeError('Sender busy')

            packet = RdtSegment.make_data(self.currentSeq, data)
            self.outstandingPacket = packet

            logger.info(f'Sending DATA seq={self.currentSeq} ({len(data)} bytes payload)')
            send_unreliable(self.udpSocket, packet, self.serverAddr, **self.probs)
            self._start_timer()

        self._wait_for_ack()

    def _wait_for_ack(self):
        """Blocking wait loop for ACK – runs in the calling thread."""
        while True:
            try:
                seg, _ = self.udpSocket.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                continue  # timeout on recv just loops – actual retransmit handled by timer

            try:
                typ, ack_seq, _, _ = RdtSegment.parse(seg)
            except ValueError as e:
                logger.info(f'Ignoring corrupted incoming segment: {e}')
                continue

            if typ != TYPE_ACK:
                logger.info(f'Received non-ACK segment (type={typ}), ignoring')
                continue

            with self.stateLock:
                if ack_seq == self.currentSeq:
                    logger.info(f'Received correct ACK {ack_seq} – delivering next packet possible')
                    if self.timer:
                        self.timer.cancel()
                        self.timer = None
                    self.outstandingPacket = None
                    self.currentSeq = 1 - self.currentSeq
                    return
                else:
                    logger.info(f'Received ACK {ack_seq} but expected {self.currentSeq} – ignoring')

    def close(self):
        if self.timer:
            self.timer.cancel()
        self.udpSocket.close()
        logger.info('RdtSender closed')


class RdtReceiver:
    """
    Reliable receiver over unreliable UDP.
    Public method:
        rdt_recv() -> bytes   # blocks until valid data delivered
        close()
    """

    def __init__(
        self,
        listen_addr: Tuple[str, int] = (SERVER_HOST, SERVER_PORT),

    ):
        self.udpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udpSocket.bind(listen_addr)
        self.udpSocket.settimeout(1.0)

        self.expectedSeq = 0
        self.lastAckSent = -1  # forces first ACK if needed

        logger.info(f'RdtReceiver listening on {listen_addr}')

    def _send_ack(self, seq: int):
        ack = RdtSegment.make_ack(seq)
        self.udpSocket.sendto(ack,self.lastSenderAddr)
        self.lastAckSent = seq
        logger.info(f'Sent ACK {seq}')

    def rdt_recv(self) -> bytes:
        """Block until a valid payload for the expected sequence is received."""
        while True:
            try:
                seg, addr = self.udpSocket.recvfrom(BUFFER_SIZE)
                self.lastSenderAddr = addr
            except socket.timeout:
                continue

            try:
                typ, seq, _, payload = RdtSegment.parse(seg)
            except ValueError as e:
                logger.info(f'Received corrupted segment from {addr}: {e} – sending duplicate ACK {self.lastAckSent}')
                if self.lastAckSent != -1:
                    self._send_ack(self.lastAckSent)
                continue

            if typ != TYPE_DATA:
                logger.debug(f'Received non-DATA segment (type={typ}), ignoring')
                continue

            if seq == self.expectedSeq:
                logger.info(f'Received correct DATA seq={seq} ({len(payload)} bytes) – delivering to upper layer')
                self._send_ack(seq)
                self.expectedSeq = 1 - self.expectedSeq
                return payload
            else:
                logger.info(f'Received unexpected seq={seq} (expected {self.expectedSeq}) – resending last ACK {self.lastAckSent}')
                if self.lastAckSent != -1:
                    self._send_ack(self.lastAckSent)

    def close(self):
        self.udpSocket.close()
        logger.info('RdtReceiver closed')