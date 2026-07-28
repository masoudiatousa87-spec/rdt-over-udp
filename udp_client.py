import socket
import logging
import sys

from common import setup_logging, SERVER_HOST, SERVER_PORT, ENCODING

def main():
    setup_logging()
    logger = logging.getLogger('UDPClient')

    if len(sys.argv) < 2:
        print('Usage: python udp_client.py "your message here"')
        sys.exit(1)

    message = sys.argv[1]
    messageBytes = message.encode(ENCODING)

    clientSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        logger.info(f'Sending message to {SERVER_HOST}:{SERVER_PORT}: "{message}"')
        clientSocket.sendto(messageBytes, (SERVER_HOST, SERVER_PORT))
        logger.info('Message sent successfully')

    except Exception as e:
        logger.error(f'Failed to send message: {e}')
    finally:
        clientSocket.close()
        logger.info('Client socket closed')

if __name__ == '__main__':
    main()