import logging
import sys
from common import setup_logging
from rdt_socket import RdtSender
from time import sleep

setup_logging()

if len(sys.argv) < 2:
    print("Usage: python rdt_sender.py \"message\" [drop=0.2] [corrupt=0.2] [dupe=0.2] [delay=0.2] [max_delay=3.0] [sleep_interval=2.0]")
    sys.exit(1)

msg = sys.argv[1]
sender = RdtSender(
    drop_prob=float(sys.argv[2]) if len(sys.argv) > 2 else 0.9,
    corrupt_prob=float(sys.argv[3]) if len(sys.argv) > 3 else 0.2,
    dupe_prob=float(sys.argv[4]) if len(sys.argv) > 4 else 0.2,
    delay_prob=float(sys.argv[5]) if len(sys.argv) > 5 else 0.2,
    max_delay_sec=float(sys.argv[6]) if len(sys.argv) > 6 else 3.0,
)
sleep_interval=float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
counter=0
try:
    while True:
        counter+=1
        message=f"{msg} #{counter}"
        sender.rdt_send(message.encode('utf-8'))
        logging.info(f"Message #{counter} sent reliably")
        sleep(sleep_interval)
except KeyboardInterrupt:
    pass
finally:
    sender.close()