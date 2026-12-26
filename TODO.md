# TODO - known gaps

- **Only BACnet/IP.** The package also has MS/TP, and a separate package BACnet/SC; this example shows neither.
- **The program ends with the terminal.** A product runs as a service.
- **Nothing is stored.** The recipients, the calendar, the schedule, the logs and the file are lost when the program ends.
- **Alarm acknowledgement and the full backup and restore sequence** have no Wire Test.
- **On one computer the example does not find a device 389002 by itself**: two programs cannot share a UDP port, so broadcasts do not reach it. The tests announce it directly.
