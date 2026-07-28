# Reliable Data Transfer (RDT) over UDP

## Overview
This project implements a Reliable Data Transfer protocol over UDP.
Since UDP does not provide reliability mechanisms such as delivery confirmation,
ordering, or retransmission, this project adds reliability features on top of UDP.

## Features
- Packet sequencing using sequence numbers
- Acknowledgment (ACK) mechanism
- Timeout detection
- Packet retransmission
- Handling packet loss and delay simulation

## Technologies
- Python
- UDP Socket Programming
- Networking Concepts

## Implementation Details
The protocol ensures reliable communication by tracking transmitted packets,
waiting for acknowledgments, and retransmitting lost packets when necessary.

The implementation simulates unreliable network conditions and evaluates
the behavior of the reliable transport mechanism.

## How to Run

```bash
python sender.py
