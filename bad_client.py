import socket
import logging
import sys

from common import setup_logging, SERVER_HOST, SERVER_PORT
from unreliable_channel import send_unreliable

def main():
    setup_logging()
    logger = logging.getLogger('UDPClient')

    if len(sys.argv) < 2:
        print('Usage: python udp_client.py "your message here" [drop=0.0] [corrupt=0.0] [dupe=0.0] [delay=0.0] [max_delay=2.0]')
        sys.exit(1)

    message = sys.argv[1]

    drop_prob = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    corrupt_prob = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    dupe_prob = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    delay_prob = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
    delay_max = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0

    messageBytes = message.encode('utf-8')

    clientSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        logger.info(f'Sending message to {SERVER_HOST}:{SERVER_PORT}: "{message}"')
        logger.info(f'Bad network params → drop:{drop_prob} - corrupt:{corrupt_prob} - dupe:{dupe_prob} - delay:{delay_prob} - max_delay:{delay_max}')

        send_unreliable(
            clientSocket,
            messageBytes,
            (SERVER_HOST, SERVER_PORT),
            drop_prob=drop_prob,
            corrupt_prob=corrupt_prob,
            dupe_prob=dupe_prob,
            delay_prob=delay_prob,
            max_delay_sec=delay_max,
        )

        logger.info('Finished sending (with possible emulation effects)')

    except Exception as e:
        logger.error(f'Failed to send message: {e}')
    finally:
        clientSocket.close()
        logger.info('Client socket closed')


if __name__ == '__main__':
    main()