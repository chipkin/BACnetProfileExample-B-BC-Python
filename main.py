#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see LICENSE. The CAS BACnet Stack itself is
# a separate, commercially licensed product and is not covered by CC0.
# =============================================================================
# BACnet Profile Example - B-BC (BACnet Building Controller) - Python
#
# This example shows how to implement the BACnet "B-BC" device profile (ANSI/ASHRAE
# 135-2024, Annex L.4.1) with the CAS BACnet Stack for Python, the package
# `cas-bacnet-stack`. A building controller reads other devices, raises alarms,
# runs schedules, keeps trend logs, follows the site's time and can be backed up.
#
# Read B-SS (a sensor) and B-ASC (outputs) of this series first: they explain the
# inputs and outputs that this example adds in a few lines.
#
# TWO LAYERS OF THE PACKAGE. `Device` handles the network, the inputs, outputs and
# values, and reading other devices. For everything else - alarms, schedules, logs,
# files - this file calls `raw`, the whole CAS BACnet Stack function by function:
#
#     device.on_stack_thread(raw.BACnetStack_..., ...)   call it; it raises on failure
#     device.serve(object, property, value)              answer a property of such an object
#
# The device:
#
#     Device 389005          "Chipkin Example B-BC"
#     Analog Input 1, Binary Input 1, Multi-State Input 1      Bronze, Emerald, Hot Pink
#     Analog Output 1, Binary Output 1, Multi-State Output 1   Chartreuse, Fuchsia, Indigo
#     Analog Value 1         "Diamond"  the humidity it READS FROM ANOTHER DEVICE, 389002
#     Notification Class 1   "Crimson"  who is told when Diamond leaves 10..90 %
#     Schedule 1             "Saffron"  commands Chartreuse here and Analog Output 1 of 389002
#     Calendar 1             "Cream"    the holidays, on which Saffron does something else
#     Trend Log 1            "Lilac"    records Bronze, and says when it has new records
#     Trend Log Multiple 1   "Magenta"  records Bronze, Diamond and Chartreuse together
#     File 1                 "Ivory"    what a backup reads and a restore writes
#     Network Port 1         "Vermilion"
#
# Any other B-SS or B-SA example of the series can play device 389002: start it with
# --deviceID 389002 on another computer (or see tests/ for one computer).
#
# Keys: h = help, q = quit, up/down = change the Analog Input by +/-1.1.
# Options: python main.py --help
# =============================================================================

import ctypes
import hmac
import sys
import threading
import time
from datetime import datetime, timedelta

from common import cas_example_helper as helper

# The CAS BACnet Stack is a licensed product that this repository does not contain.
# --help and --version work without it; main() says what is missing.
try:
    from cas_bacnet_stack import (BACnetError, Device, DeviceClosedError, ErrorCode, ObjectType, Property, Reliability,
                                  RequestTimeoutError, StatusFlags, TransportError, Units, WriteRefused, raw)
    STACK_INSTALLED = True
except ModuleNotFoundError:
    STACK_INSTALLED = False

# Show print() output immediately, also when it goes to a file or a pipe.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

# -----------------------------------------------------------------------------
# 1. Configuration: CHANGE ALL OF THIS BEFORE YOU SHIP
#
# Clients read everything in this block, and every discovery tool shows it to the
# operator. Left as it is, your product announces itself as a Chipkin demo.
# The full checklist for a new device:
#   https://bacnetstack.com/documentation/getting-started/new-device-checklist/
# -----------------------------------------------------------------------------
APP_NAME = "BACnet B-BC (Building Controller) Example - Python"
APP_VERSION = "1.0.0"

# The device instance and name must both be unique on the whole BACnet internetwork,
# so they must be configurable per unit: here with --deviceID and --deviceName.
DEVICE_INSTANCE = 389005
DEVICE_NAME = "Chipkin Example B-BC"

# Your BACnet Vendor Identifier. 389 is Chipkin's: request your own (free) at
# https://bacnet.org/assigned-vendor-ids/ and change VENDOR_NAME to match it.
VENDOR_IDENTIFIER = 389
VENDOR_NAME = "Chipkin Automation Systems"
MODEL_NAME = "CAS BACnet Stack Example - B-BC"
DEVICE_DESCRIPTION = ("Chipkin CAS BACnet Stack example - B-BC (Building Controller) profile. Reads another device, alarms on what it "
                      "reads, and has a schedule, a calendar, trend logs, time synchronisation, backup and restore.")

# What a management station must send with DeviceCommunicationControl and ReinitializeDevice. Everyone can read
# this default here, so give every unit its own with --dcc-password.
DEFAULT_DCC_PASSWORD = "example"

STATES = ["On", "Off", "Auto"]

# Diamond's alarm limits, in percent. It returns to normal when it is DEADBAND inside them.
LOW_LIMIT, HIGH_LIMIT, DEADBAND = 10.0, 90.0, 2.0

# The other device: this controller reads its Analog Input 1 (a humidity sensor) once a
# second, and Saffron commands its Analog Output 1.
PEER_INSTANCE = 389002

# Saffron's values, and the priority it commands at: below an operator's manual override.
SCHEDULE_DEFAULT, SCHEDULE_OCCUPIED, SCHEDULE_HOLIDAY = 20.0, 75.0, 5.0
SCHEDULE_PRIORITY = 8

LOG_SIZE = 200                 # records each log keeps
LOG_INTERVAL = 100             # hundredths of a second between two records
LOG_NOTIFY_EVERY = 30          # Lilac reports after this many new records
FILE_MAXIMUM = 4096            # octets that Ivory can hold

# Numbers of the BACnet standard that `raw` takes as they are.
SERVICES = {
    "AcknowledgeAlarm": 0, "ConfirmedEventNotification": 2, "AtomicReadFile": 6, "AtomicWriteFile": 7, "ReinitializeDevice": 20,
    "UnconfirmedEventNotification": 29, "TimeSynchronization": 32, "ReadRange": 35, "UTCTimeSynchronization": 36,
    "GetEventInformation": 39}
COV_SERVICES = {"ConfirmedCOVNotification": 1, "SubscribeCOV": 5, "UnconfirmedCOVNotification": 28, "SubscribeCOVProperty": 38}
NOTIFY_ALARM, NOTIFY_EVENT = 0, 1
FILE_ACCESS_STREAM = 1
DATATYPE_REAL = 4
ANY = 255                      # "any" in a date or a time


# -----------------------------------------------------------------------------
# 2. The device's clock (DM-TS-B, DM-UTC-B)
#
# A management station sets it with TimeSynchronization. The schedule, the calendar,
# the logs and the time stamps of alarms all follow it. This example keeps the
# difference to the computer's clock; a product would set its real-time clock.
# -----------------------------------------------------------------------------
class Clock:
    def __init__(self):
        self.offset = 0.0

    def seconds(self):
        return time.time() + self.offset

    def now(self):
        return datetime.fromtimestamp(self.seconds())

    @staticmethod
    def utc_offset():
        """Minutes from local standard time to UTC: positive west of Greenwich. Summer time is not in it."""
        return time.timezone // 60

    def summer_time(self):
        return time.localtime(self.seconds()).tm_isdst > 0

    def set(self, instance, year, month, day, weekday, hour, minute, second, hundredths):
        """The stack calls this with the new local time, for both synchronisation services."""
        try:
            wanted = datetime(1900 + year, month, day, hour, minute, second)
        except ValueError:  # a field is "any", or there is no such date
            print("TimeSynchronization: ignored, it has no complete date and time")
            return False
        self.offset = wanted.timestamp() - time.time()
        print(f"TimeSynchronization: the device's clock is now {wanted}")
        return True


# -----------------------------------------------------------------------------
# 3. The file, backup and restore (DM-BR-B)
#
# A management station reads Ivory for a backup and writes it for a restore. Here it is
# a piece of memory: a product keeps its configuration in it, and loads it in
# complete_restore(). The stack calls these functions on its own thread. No exception
# may leave them, and they must return at once.
# -----------------------------------------------------------------------------
class ConfigurationFile:
    def __init__(self, clock):
        self.clock = clock
        self.data = bytearray()
        self.archive = False
        self.modified = clock.now()

    def changed(self):
        self.archive = False  # it has not been backed up since
        self.modified = self.clock.now()

    def read(self, instance, file, start, count, data, length, maximum, end_of_file, error_code):
        part = bytes(self.data[start:start + min(count, maximum)])
        ctypes.memmove(data, part, len(part))
        length[0] = len(part)
        end_of_file[0] = start + len(part) >= len(self.data)
        return True

    def write(self, instance, file, start, data, length, written_at, error_code):
        if start == -1:  # append
            start = len(self.data)
        if start + length > FILE_MAXIMUM:
            return False
        self.data.extend(bytes(max(0, start + length - len(self.data))))
        self.data[start:start + length] = ctypes.string_at(data, length)
        self.changed()
        written_at[0] = start
        return True

    def set_size(self, size):
        """A client writes File_Size: cut the file, or extend it with zeros."""
        if size > FILE_MAXIMUM:
            raise WriteRefused(ErrorCode.VALUE_OUT_OF_RANGE)
        self.data = self.data[:size] + bytearray(max(0, size - len(self.data)))
        self.changed()

    def set_archive(self, value):
        self.archive = bool(value)

    def prepare_backup(self, instance):
        print(f"Backup: Ivory has {len(self.data)} octets")
        return True

    def complete_backup(self, instance):
        print("Backup: finished")
        return True

    def prepare_restore(self, instance):
        print("Restore: ready")
        return True

    def complete_restore(self, instance, aborted):
        print(f"Restore: {'aborted' if aborted else 'finished'}, Ivory has {len(self.data)} octets")
        return True


# -----------------------------------------------------------------------------
# 4. The controller: the device and its objects
# -----------------------------------------------------------------------------
class Controller:
    def __init__(self, device, password):
        self.device = device
        self.password = password
        self.restart = threading.Event()
        self.clock = Clock()
        self.file = ConfigurationFile(self.clock)
        self.add_points()
        self.add_callbacks()
        self.add_alarm()
        self.add_schedule_and_calendar()
        self.add_file()
        self.add_logs()
        for service in SERVICES.values():
            self.call(raw.BACnetStack_SetServiceEnabled, service, True)
        for service in COV_SERVICES.values():  # `Device` has them; a B-BC does not need them, a product may keep them
            self.call(raw.BACnetStack_SetServiceEnabled, service, False)

    def call(self, function, *arguments):
        """Call one stack function for this device. It raises StackError, with the reason, when the stack refuses."""
        self.device.on_stack_thread(function, self.device.instance, *arguments)

    def name(self, object_type, name):
        self.device.serve((object_type, 1), Property.OBJECT_NAME, name)

    def add_points(self):
        device = self.device
        self.bronze = device.add_analog_input(1, "Bronze", units=Units.DEGREES_CELSIUS, value=21.5)
        device.add_binary_input(1, "Emerald")
        device.add_multi_state_input(1, "Hot Pink", states=STATES)
        device.add_analog_output(1, "Chartreuse", units=Units.DEGREES_CELSIUS, relinquish_default=20.0, on_change=self.show_change)
        device.add_binary_output(1, "Fuchsia", on_change=self.show_change)
        device.add_multi_state_output(1, "Indigo", states=STATES, on_change=self.show_change)
        self.diamond = device.add_analog_value(1, "Diamond", units=Units.PERCENT, value=50.0)
        self.name(ObjectType.NETWORK_PORT, "Vermilion")

    @staticmethod
    def show_change(point, value):
        print(f"{point.name} is now {value}")

    def add_callbacks(self):
        """What the stack asks this application, beyond what `Device` answers. Register before enabling the services."""
        device, clock, file = self.device, self.clock, self.file
        for register, function in (
                (raw.BACnetStack_RegisterCallbackGetSystemTime, lambda: int(clock.seconds())),
                (raw.BACnetStack_RegisterCallbackSetSystemTime, clock.set),
                (raw.BACnetStack_RegisterCallbackAcknowledgeAlarm, self.acknowledge_alarm),
                (raw.BACnetStack_RegisterCallbackReinitializeDevice, self.reinitialize),
                (raw.BACnetStack_RegisterCallbackReadFile, file.read),
                (raw.BACnetStack_RegisterCallbackWriteFile, file.write),
                (raw.BACnetStack_RegisterCallbackPrepareBackup, file.prepare_backup),
                (raw.BACnetStack_RegisterCallbackCompleteBackup, file.complete_backup),
                (raw.BACnetStack_RegisterCallbackPrepareRestore, file.prepare_restore),
                (raw.BACnetStack_RegisterCallbackCompleteRestore, file.complete_restore)):
            device.on_stack_thread(register, function)
        this_device = (ObjectType.DEVICE, device.instance)
        # The stack makes local time from the last two: for time stamps, logs, schedules and UTCTimeSynchronization.
        for property_id, value in ((Property.LOCAL_DATE, lambda: clock.now().date()), (Property.LOCAL_TIME, lambda: clock.now().time()),
                                   (Property.UTC_OFFSET, clock.utc_offset), (Property.DAYLIGHT_SAVINGS_STATUS, clock.summer_time)):
            self.call(raw.BACnetStack_SetPropertyEnabled, ObjectType.DEVICE, device.instance, property_id, True)
            device.serve(this_device, property_id, value)

    def acknowledge_alarm(self, instance, process, object_type, object_instance, *rest):
        """An operator has seen an alarm. The stack keeps the acknowledgement; this only says whether there is such an alarm."""
        if (object_type, object_instance) != (ObjectType.ANALOG_VALUE, 1):
            rest[-1][0] = ErrorCode.VALUE_OUT_OF_RANGE  # the last argument is the error code to answer
            return False
        print("AcknowledgeAlarm: Diamond")
        return True

    def reinitialize(self, instance, state, password, length, error_code):
        """ReinitializeDevice: restart (0 and 1), backup and restore (2 to 6), activate changes (7)."""
        given = ctypes.string_at(password, length) if length else b""
        if not hmac.compare_digest(given, self.password.encode()):
            error_code[0] = ErrorCode.PASSWORD_FAILURE
            return False
        if state in (0, 1):
            self.restart.set()  # main() restarts, after this has been answered
        return True  # the stack does the rest of backup and restore

    # --- Alarms (AE-N-I-B, AE-ACK-B, AE-INFO-B, AE-CRL-B) --------------------
    def add_alarm(self):
        """Diamond outside LOW_LIMIT..HIGH_LIMIT is an alarm, which goes to the recipients in Crimson."""
        to_offnormal, to_fault, to_normal = 100, 50, 200  # priorities: 0 is the most urgent, 255 the least
        self.call(raw.BACnetStack_AddNotificationClassObject, 1, to_offnormal, to_fault, to_normal, True, False, True)
        self.name(ObjectType.NOTIFICATION_CLASS, "Crimson")
        # The first recipient: everyone on this network, every day, at any time. An operator can write others.
        every_day, process, confirmed = 0x7F, 1, False
        self.call(raw.BACnetStack_AddRecipientToNotificationClass, 1, every_day, 0, 0, 0, 0, 23, 59, 59, 99, process, confirmed,
                  True, True, True, False, 0, True, 0, None, 0)  # network 0 and no address: a broadcast on this network
        self.call(raw.BACnetStack_SetPropertyWritable, ObjectType.NOTIFICATION_CLASS, 1, Property.RECIPIENT_LIST, True)
        self.call(raw.BACnetStack_SetAlarmsAndEventsForObjectEnabled, ObjectType.ANALOG_VALUE, 1, 1, NOTIFY_ALARM,
                  True, False, True, True, True)
        delay = 0  # seconds that Diamond must be outside before it is an alarm
        self.call(raw.BACnetStack_SetIntrinsicOutOfRangeAlgorithm, ObjectType.ANALOG_VALUE, 1, LOW_LIMIT, HIGH_LIMIT, DEADBAND,
                  True, True, delay, False, 0, True)
        # Nothing has been read yet. Set this after the alarm: the stack then sees the fault, and Event_State follows.
        self.diamond.reliability = Reliability.COMMUNICATION_FAILURE

    # --- Schedule and calendar (SCHED-E-B) -----------------------------------
    def add_schedule_and_calendar(self):
        # Cream: a list of dates. 25 December of every year; clients can write others.
        self.call(raw.BACnetStack_AddObject, ObjectType.CALENDAR, 1)
        self.call(raw.BACnetStack_AddCalendarObject, 1)
        self.name(ObjectType.CALENDAR, "Cream")
        every_year = 0
        self.call(raw.BACnetStack_AddCalendarDateEntry, 1, every_year, 12, 25, ANY)
        self.call(raw.BACnetStack_SetPropertyWritable, ObjectType.CALENDAR, 1, Property.DATE_LIST, True)

        # Saffron: SCHEDULE_DEFAULT, from Monday 08:00 SCHEDULE_OCCUPIED, on Cream's dates SCHEDULE_HOLIDAY.
        self.call(raw.BACnetStack_AddObject, ObjectType.SCHEDULE, 1)
        self.call(raw.BACnetStack_AddScheduleObject, 1)
        self.name(ObjectType.SCHEDULE, "Saffron")
        self.device.serve((ObjectType.SCHEDULE, 1), Property.OUT_OF_SERVICE, False)
        self.device.serve((ObjectType.SCHEDULE, 1), Property.RELIABILITY, Reliability.NO_FAULT_DETECTED)
        for commanded_device in (self.device.instance, PEER_INSTANCE):  # the stack finds the other device by itself
            self.call(raw.BACnetStack_AddScheduleObjectPropertyReference, 1, commanded_device, ObjectType.ANALOG_OUTPUT, 1,
                      Property.PRESENT_VALUE, False, 0)
        self.call(raw.BACnetStack_SetSchedulePriorityForWriting, 1, SCHEDULE_PRIORITY)
        self.call(raw.BACnetStack_SetScheduleDefault, 1, DATATYPE_REAL, 0, SCHEDULE_DEFAULT)
        self.call(raw.BACnetStack_SetScheduleEffectivePeriod, 1, every_year, 1, 1, every_year, 12, 31)
        monday, highest = 0, 1
        self.call(raw.BACnetStack_AddScheduleWeeklyTimeValue, 1, monday, 8, 0, 0, 0, DATATYPE_REAL, 0, SCHEDULE_OCCUPIED)
        exception = ctypes.c_uint32()
        self.call(raw.BACnetStack_AddScheduleExceptionEventWithCalendarReference, 1, 1, highest, ctypes.byref(exception))
        self.call(raw.BACnetStack_AddScheduleExceptionTimeValue, 1, exception.value, 0, 0, 0, 0, DATATYPE_REAL, 0, SCHEDULE_HOLIDAY)

    # --- The file (DM-BR-B) --------------------------------------------------
    def add_file(self):
        file, ivory = self.file, (ObjectType.FILE, 1)
        self.call(raw.BACnetStack_AddFileObject, 1, True, True, FILE_ACCESS_STREAM)
        self.name(ObjectType.FILE, "Ivory")
        self.device.serve(ivory, Property.FILE_TYPE, "application/octet-stream")
        self.device.serve(ivory, Property.READ_ONLY, False)
        self.device.serve(ivory, Property.MODIFICATION_DATE, lambda: file.modified)
        self.device.serve(ivory, Property.FILE_SIZE, lambda: len(file.data), on_write=file.set_size)
        self.device.serve(ivory, Property.ARCHIVE, lambda: file.archive, on_write=file.set_archive)
        self.call(raw.BACnetStack_SetPropertyWritable, ObjectType.FILE, 1, Property.ARCHIVE, True)
        seconds_to_prepare, abandoned_after = 5, 120
        self.call(raw.BACnetStack_SetBackupAndRestoreEnabled, seconds_to_prepare, seconds_to_prepare, seconds_to_prepare,
                  abandoned_after, True)

    # --- Trend logs (T-VMT-I-B, T-ATR-B) -------------------------------------
    def add_logs(self):
        # Lilac records Bronze for ten minutes from now. Set the time before the interval.
        self.call(raw.BACnetStack_AddTrendLogObject, 1, ObjectType.ANALOG_INPUT, 1, Property.PRESENT_VALUE, False, 0, LOG_SIZE, False, 0)
        self.name(ObjectType.TREND_LOG, "Lilac")
        start = self.clock.now()
        moments = []
        for moment in (start, start + timedelta(minutes=10)):
            moments += [moment.hour, moment.minute, moment.second, 0, moment.year - 1900, moment.month, moment.day, ANY]
        self.call(raw.BACnetStack_SetTrendLogStartStopTime, ObjectType.TREND_LOG, 1, *moments)
        # It tells Crimson's recipients after every LOG_NOTIFY_EVERY records, so that they can fetch them with ReadRange.
        self.call(raw.BACnetStack_SetAlarmsAndEventsForObjectEnabled, ObjectType.TREND_LOG, 1, 1, NOTIFY_EVENT,
                  True, False, True, True, True)
        self.call(raw.BACnetStack_SetIntrinsicBufferReadyAlgorithm, ObjectType.TREND_LOG, 1, LOG_NOTIFY_EVERY, 0, True)
        # Start logging last: a record written before the line above would shift the count of the notifications.
        self.call(raw.BACnetStack_SetTrendLogTypeToPolled, ObjectType.TREND_LOG, 1, True, False, LOG_INTERVAL)

        # Magenta records three values together.
        self.call(raw.BACnetStack_AddTrendLogMultipleObject, 1, LOG_SIZE)
        self.name(ObjectType.TREND_LOG_MULTIPLE, "Magenta")
        for logged in (ObjectType.ANALOG_INPUT, ObjectType.ANALOG_VALUE, ObjectType.ANALOG_OUTPUT):
            self.call(raw.BACnetStack_AddLoggedObjectToTrendLogMultiple, 1, logged, 1, Property.PRESENT_VALUE, False, 0, False, 0)
        self.call(raw.BACnetStack_SetTrendLogTypeToPolled, ObjectType.TREND_LOG_MULTIPLE, 1, True, False, LOG_INTERVAL)

    # -------------------------------------------------------------------------
    # 5. Reading the other device (DS-RP-A, DS-RPM-A)
    #
    # On a thread of its own, because a read waits for the answer. Diamond keeps the last
    # good value, and its Reliability says whether that can still be trusted.
    # -------------------------------------------------------------------------
    def read_peer(self):
        humidity = (ObjectType.ANALOG_INPUT, 1)
        polls = 0
        while not self.restart.is_set():
            polls += 1
            try:
                if polls % 2:  # both ways, to show them; a product needs only the second
                    value = self.device.read(PEER_INSTANCE, humidity, timeout=1.0)
                    if self.diamond.reliability != Reliability.UNRELIABLE_OTHER:
                        self.set_diamond(value, Reliability.NO_FAULT_DETECTED)
                else:
                    value, flags = self.device.read_many(PEER_INSTANCE, [(humidity, Property.PRESENT_VALUE),
                                                                         (humidity, Property.STATUS_FLAGS)], timeout=1.0)
                    if isinstance(value, BACnetError):
                        raise value
                    if not isinstance(flags, BACnetError) and StatusFlags(*flags).fault:  # the other device distrusts its own sensor
                        self.set_diamond(self.diamond.value, Reliability.UNRELIABLE_OTHER)
                    else:
                        self.set_diamond(value, Reliability.NO_FAULT_DETECTED)
            except RequestTimeoutError:  # not found, or silent
                self.set_diamond(self.diamond.value, Reliability.COMMUNICATION_FAILURE)
            except DeviceClosedError:
                return
            except BACnetError as error:  # it answered, and has no value
                print(f"PEER: {error}")
                self.set_diamond(self.diamond.value, Reliability.UNRELIABLE_OTHER)
            self.device.wait(1.0)

    def set_diamond(self, value, reliability):
        if reliability != self.diamond.reliability:
            print(f"PEER: device {PEER_INSTANCE}: {Reliability(reliability).name}; Diamond = {value:.2f}")
        self.diamond.update(value, reliability)


# -----------------------------------------------------------------------------
# 6. main(): read the options, create the device, and restart it when it is told to
# -----------------------------------------------------------------------------
def run(options, password):
    """Run the device until it is told to stop (returns False) or to restart (returns True)."""
    with Device(**options) as device:  # leaves the network at the end, whatever happens
        controller = Controller(device, password)
        threading.Thread(target=controller.read_peer, daemon=True).start()
        print(f'Device {device.instance} ("{device.name}") ready on {device.address}. Press h for help, q to quit.')
        while device.wait(0.2):  # False: Ctrl+C
            if controller.restart.is_set():
                device.wait(0.5)  # let the answer to ReinitializeDevice leave first
                print("ReinitializeDevice: restarting")
                return True
            key = helper.poll_key()
            if key == helper.KeyCommand.QUIT:
                break
            if key == helper.KeyCommand.HELP:
                helper.print_help(APP_NAME, APP_VERSION)
            elif key in (helper.KeyCommand.ARROW_UP, helper.KeyCommand.ARROW_DOWN):
                controller.bronze.value += 1.1 if key == helper.KeyCommand.ARROW_UP else -1.1
                print(f"Analog Input 1 (Bronze) = {controller.bronze.value:.1f}")
    return False


def main(argv):
    if helper.handle_help_and_version_args(argv, APP_NAME, APP_VERSION, show_device_name_cli_option=True):
        return 0
    if not STACK_INSTALLED:
        helper.print_missing_stack_library()
        return 1
    helper.print_version(APP_NAME, APP_VERSION)

    instance = helper.parse_device_id_arg(argv, DEVICE_INSTANCE)
    name = helper.parse_device_name_arg(argv, DEVICE_NAME)
    port = helper.parse_port_arg(argv, 47808)
    address = helper.parse_text_arg(argv, "--address", None)
    password = helper.parse_text_arg(argv, "--dcc-password", DEFAULT_DCC_PASSWORD)
    if password == DEFAULT_DCC_PASSWORD:
        print("Warning: the password is the example's default, which everyone can read. Set your own with --dcc-password.")
    print("FYI: DeviceCommunicationControl and ReinitializeDevice: each requires a password (--dcc-password).")

    options = dict(instance=instance, name=name, vendor_id=VENDOR_IDENTIFIER, vendor_name=VENDOR_NAME, model_name=MODEL_NAME,
                   description=DEVICE_DESCRIPTION, software_version=APP_VERSION, address=address, port=port, password=password,
                   request_retries=1)
    try:
        while run(options, password):
            pass
    except (TransportError, ValueError) as error:  # the port is in use, or an option is wrong; the text says which
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print("Goodbye.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    finally:
        helper.restore_input()
