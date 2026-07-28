from common import setup_logging
from rdt_socket import RdtReceiver

setup_logging()

receiver = RdtReceiver()

try:
    while True:
        data = receiver.rdt_recv()
        print(f"Received reliably: {data.decode('utf-8')}")
except KeyboardInterrupt:
    pass
finally:
    receiver.close()
