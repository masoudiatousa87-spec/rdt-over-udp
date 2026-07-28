import socket
import logging
import binascii

from common import setup_logging, SERVER_HOST, SERVER_PORT, BUFFER_SIZE, ENCODING

def main():
    setup_logging()
    logger = logging.getLogger('UDPServer')

    serverSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    try:
        serverSocket.bind((SERVER_HOST, SERVER_PORT))
        logger.info(f'Server listening on {SERVER_HOST}:{SERVER_PORT}')

        while True:
            messageBytes, clientAddress = serverSocket.recvfrom(BUFFER_SIZE)

            # Attempt to decode as UTF-8 for readable logging
            try:
                message = messageBytes.decode(ENCODING)
                logger.info(f'Received message from {clientAddress}: "{message}"')
                print(f'Received from {clientAddress}: {message}')
            except UnicodeDecodeError:
                # Corrupted or non-text payload
                hexPayload = binascii.hexlify(messageBytes).decode('ascii')
                logger.warning(
                    f'Received CORRUPTED or non-UTF8 payload from {clientAddress} '
                    f'({len(messageBytes)} bytes): {hexPayload}'
                )
                print(f'Received from {clientAddress}: <RAW DATA> {hexPayload}')

    except KeyboardInterrupt:
        logger.info('Server shutting down (Ctrl+C)')
    except Exception as e:
        logger.error(f'Unexpected error: {e}')
    finally:
        serverSocket.close()
        logger.info('Server socket closed')

if __name__ == '__main__':
    main()