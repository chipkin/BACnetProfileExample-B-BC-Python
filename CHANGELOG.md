# Changelog

## [Unreleased]

### Fixed

- `UTC_Offset` and `Daylight_Savings_Status` report the computer's time zone. Before, `UTC_Offset` read 0 while `Local_Time` was local, so time
  stamps and the window of Trend Log 1 were in UTC, and UTCTimeSynchronization set the wrong time.
- Analog Value 1 starts with `Event_State` fault, as its `Reliability` communication-failure requires. Before, it read normal at first.
- Trend Log 1 counts its notifications from record 0: the first comes at record 30, not 32.
- docs/PICS.md lists `Start_Time` and `Stop_Time` of both logs as writable.
- The first recipient of Notification Class 1 is a broadcast on this network (network 0, no address). Before, the alarms went to the
  broadcast address in messages marked as unicast.
- `tests/requirements.txt` keeps bacpypes3 below 0.2, so `sched_e_b_remote_peer.py` passes on Windows too.

### Added

- `tests/veribacnet/`: the VeriBACnet project, with the last result.

## [1.0.0] - 2026-12-25

First version: the B-BC profile in Python on the package `cas-bacnet-stack` 6.4.0. The same objects, names and behaviour
as `BACnetProfileExample-B-BC-CPP`, over BACnet/IP.

A client sees these differences from the C++ example. They come from the package, and the retries from this example's settings for reading the other device:

- Device: `Number_Of_APDU_Retries` 1 (was 3), `Max_Segments_Accepted` 44 (was 16), `Firmware_Revision` 6.4.0 (was 6.4.0.0).
- `COV_Increment` on the analog objects and `Reliability` on AI 1, AO 1, BI 1, BO 1, MSI 1 and MSO 1 are served.
- `State_Text` on MSO 1 is served.
- `Link_Speed` of Network Port 1 reads 0 (unknown), was 1000000000.
