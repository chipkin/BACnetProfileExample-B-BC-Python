# B-BC Wire Tests

Python scripts that start the example on `127.0.0.1` and talk to it as a BACnet client. They use the series' shared harness in
[`../wiretest/`](../wiretest/README.md). They are the tests of `BACnetProfileExample-B-BC-CPP`, started in another way.

```bash
python tests/run_wire_tests.py [--port 47838] [--exe main.py]
```

They need the example to run, so they need the licensed package. The run takes about two minutes; two of the scripts need `python -m pip install -r tests/requirements.txt` first. Of those two, `sched_e_b_remote_peer.py` passes on Linux only: on Windows, bacpypes3 0.2.2 does not see the write that it waits for (`controller_test.py` checks the same there).

| Script | What it proves |
|---|---|
| `discovery_test.py` | Who-Is, `Object_List`, then every property that every object lists reads as a value. |
| `configuration_test.py` | `--deviceID` and `--deviceName` change the identity; a bad name keeps the default; `--help` lists every option. |
| `controller_test.py` | **What a B-BC is for.** It reads the other device both ways, raises and clears the alarm, and the schedule writes the other device. |
| `failure_mode_test.py` | **When it fails.** The other device goes silent and comes back. |
| `rpm_fallback_test.py` | The other device does not know ReadPropertyMultiple. |
| `trend_retrieval_test.py` | The log says that it has new records, and ReadRange returns them. |
| `trend_log_write_test.py` | A client stops, clears and changes the logs. |
| `time_sync_test.py` | Both time services set the clock, and the clock keeps running. |
| `file_test.py` | A client reads, writes, cuts and extends the file. |
| `dcc_test.py` | DeviceCommunicationControl and its password. |
| `sched_e_b_remote_peer.py` | The schedule writes the other device after a change of its default (uses bacpypes3). |
| `calendar_reference_check.py` | A date added to the calendar makes the schedule take its holiday value (uses bacpypes3). |

One script alone: `python tests/discovery_test.py`. Each check prints `[PASS]` or `[FAIL]` with what it saw; the exit code is 0
when all passed.
