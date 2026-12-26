# Tutorial - from the B-BC example to your own device

[README.md](README.md) says what this example is. This document says how to change it. Read `main.py` first: it is short.

- [1. Make it yours](#1-make-it-yours)
- [2. Connect your hardware](#2-connect-your-hardware)
- [3. Add an object](#3-add-an-object)
- [4. Report a fault](#4-report-a-fault)
- [5. Commands and priorities](#5-commands-and-priorities)
- [6. Read another device](#6-read-another-device)
- [7. Use the whole stack](#7-use-the-whole-stack)
- [8. Alarms](#8-alarms)
- [9. Backup and restore](#9-backup-and-restore)
- [10. What the package does for you](#10-what-the-package-does-for-you)
- [11. Review your device](#11-review-your-device)
- [12. Troubleshooting](#12-troubleshooting)

## 1. Make it yours

Change the whole block `CHANGE ALL OF THIS BEFORE YOU SHIP` at the top of `main.py`. Chipkin's vendor identifier, 389, must not leave your
building in a product: [request your own](https://bacnet.org/assigned-vendor-ids/), it is free.

## 2. Connect your hardware

The inputs of this example keep their first value. Sample on a timer and set `point.value`; you may do that from any thread:

```python
temperature.value = read_my_sensor()
```

A client that reads the object gets the last value you set. Nothing else is needed.

## 3. Add an object

One line. The name must be unique in the device; in this series a second object of a type is called "Bronze 2".

```python
humidity = device.add_analog_input(2, "Bronze 2", units=Units.PERCENT_RELATIVE_HUMIDITY, value=45.0)
```

The package serves all its required properties. Then set its value, as in step 2. There are the same methods for binary and multi-state
objects, for outputs and for values.

## 4. Report a fault

When a value cannot be trusted, say so instead of showing an old number as if it were new:

```python
temperature.update(temperature.value, Reliability.OPEN_LOOP)      # keep the last good value
temperature.update(new_value)                                     # good again
```

The FAULT bit of `Status_Flags` follows by itself.

## 5. Commands and priorities

An output has 16 slots, one for each priority. 1 is the highest (life safety), 8 is an operator's manual command, 16 the
lowest. A client writes into a slot, and writes NULL to empty it. The highest slot that is filled wins; with none, the output has its
`Relinquish_Default`. `point.value` is always the winning value: the package keeps the slots.

- To **refuse** a value, give the output `on_write=`, as Analog Output 1 of B-ASC does. It runs before the value is stored, so it must return at once.
- To **act** on a value, give it `on_change=`. It runs on another thread, with the value that now wins, and may take its time.

## 6. Read another device

```python
value = device.read(389002, (ObjectType.ANALOG_INPUT, 1))
value, flags = device.read_many(389002, [((ObjectType.ANALOG_INPUT, 1), Property.PRESENT_VALUE),
                                         ((ObjectType.ANALOG_INPUT, 1), Property.STATUS_FLAGS)])
```

A read waits for the answer, so do it on a thread of your own, as `read_peer` does. Three things can go wrong, and `Diamond` shows
what to do with each: no answer (`RequestTimeoutError`) is a communication failure; an error answer means that the
device has no such value; and a value with the FAULT flag must not be trusted. Keep the last good value in all three, and say why
in `Reliability`.

Prefer `subscribe()` to reading in a loop when the other device supports it: it then tells you when the value changes.

## 7. Use the whole stack

`Device` has methods for the common objects. Everything else is in `raw`: all functions of the CAS BACnet Stack under their C names,
documented at <https://bacnetstack.com/documentation/>. Rules:

- **Call them through `device.on_stack_thread()`.** The stack is not thread-safe; this runs the function on the device's own thread. It
  raises `StackError` with the stack's reason when the function returns false.
- **Answer the properties the stack asks for** with `device.serve()`. When a property of such an object reads as an error, that is what is missing.
- **Keep every callback alive.** The stack stores only its address: the module-level or instance list `callbacks` holds them.
- **Let no exception leave a callback**, and return at once.
- **Order matters** where the comments in `main.py` say so: register a callback before you enable the service that needs it.

## 8. Alarms

Diamond's alarm is three calls in `add_alarm()`: a Notification Class (who is told, at which priority), "this object raises alarms", and the
limits. To raise an alarm on another analog object, repeat the last two for it. Clients may change the recipients; this example does
not store them, so a restart brings back the first one. **A product must store what clients write**: recipients, calendar
dates, schedules.

## 9. Backup and restore

The stack runs the procedure; the example supplies the file. `Ivory` is memory here. A product writes its configuration into the file in
the prepare-backup callback, and loads it in the complete-restore callback - after it has checked it: a client can write anything.

## 10. What the package does for you

`Device` answers Who-Is and Who-Has, serves every required property of every object you add, keeps the priority slots, and checks
the password. It also executes services that a B-BC does not need; the example switches those off (here: the COV services, in `Controller`). **A product may keep them.** ReadPropertyMultiple and
SubscribeCOV make a device much cheaper to talk to, and a profile is a minimum. This example switches them off to show exactly the profile.

## 11. Review your device

- Your own vendor identifier, vendor name, model name and description: the block `CHANGE ALL OF THIS BEFORE YOU SHIP`.
- Instance and name can be set for every unit. The password too, and it is not `example`.
- `Units` of every analog object is right. Nothing can check that for you.
- Every value that can fail reports it in `Reliability`.
- [docs/PICS.md](docs/PICS.md) describes your device, not this one. Read your `Object_List` and `Property_List` with a client and compare.
- The Wire Tests, changed to your objects, pass.

Then see the [checklist for a new device](https://bacnetstack.com/documentation/getting-started/new-device-checklist/).

## 12. Troubleshooting

| What you see | Why |
|---|---|
| No client finds the device | The firewall blocks UDP 47808, or the computer has several networks and the device uses another one: give `--address`. |
| "address already in use" | Another BACnet program has the port. Stop it, or give `--port`. |
| A client on the same computer does not find it | Two programs on one computer cannot share port 47808. Give one of them another port, and the client the device's address. |
| A write is refused | The answer says why: `write-access-denied` for something read-only, `value-out-of-range` for your own check. |
| The device stops answering for a while | Your code blocks a callback: `on_write` or `read` must return at once. |
| Diamond stays at `communication-failure` | No device 389002 answers. The two devices need the same UDP port to find each other by broadcast. |
