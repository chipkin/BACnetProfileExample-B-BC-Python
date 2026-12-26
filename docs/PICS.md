# BACnet Protocol Implementation Conformance Statement (PICS)

For the **BACnet B-BC (Building Controller) Python example** - see [README.md](../README.md).

> This describes the example as shipped: a tutorial device that announces itself as a Chipkin demo, not a product. Rewrite it
> when you make your own device. The vendor, model and version rows come from the `CHANGE ALL OF THIS BEFORE YOU SHIP`
> block at the top of `main.py`. The example has **not** been submitted for BTL certification.

## 1. Product description

| | |
|---|---|
| **Vendor Name** | Chipkin Automation Systems |
| **Vendor Identifier** | 389 |
| **Product Name** | CAS BACnet Stack Example - B-BC (Python) |
| **Product Model Number** | CAS BACnet Stack Example - B-BC |
| **Application Software Version** | 1.0.0 |
| **Firmware Revision** | 6.4.0 (the CAS BACnet Stack version) |
| **BACnet Protocol Version** | 1 |
| **BACnet Protocol Revision** | 30 |

**Product Description:** a BACnet/IP building controller. It reads a humidity sensor in another device, raises an alarm on it, runs a schedule with a calendar that commands an output here and in the other device, keeps two trend logs, follows time synchronisation, and supports restart, backup and restore.

## 2. BACnet standardized device profile

**B-BC**, clause L.4.1 of ANSI/ASHRAE 135-2024. The device claims this one profile.

## 3. BIBBs supported

| BIBB | Description |
|---|---|
| [DS-RP-A](https://bacnetstack.com/documentation/bibbs/ds-rp-a/) | Reads another device with ReadProperty |
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Answers ReadProperty |
| [DS-RPM-A](https://bacnetstack.com/documentation/bibbs/ds-rpm-a/) | Reads another device with ReadPropertyMultiple |
| [DS-RPM-B](https://bacnetstack.com/documentation/bibbs/ds-rpm-b/) | Answers ReadPropertyMultiple |
| [DS-WP-A](https://bacnetstack.com/documentation/bibbs/ds-wp-a/) | Writes another device (the schedule does) |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Takes WriteProperty |
| [DS-WPM-B](https://bacnetstack.com/documentation/bibbs/ds-wpm-b/) | Takes WritePropertyMultiple |
| [AE-N-I-B](https://bacnetstack.com/documentation/bibbs/ae-n-i-b/) | Sends alarm and event notifications |
| [AE-ACK-B](https://bacnetstack.com/documentation/bibbs/ae-ack-b/) | Takes AcknowledgeAlarm |
| [AE-INFO-B](https://bacnetstack.com/documentation/bibbs/ae-info-b/) | Answers GetEventInformation |
| [AE-CRL-B](https://bacnetstack.com/documentation/bibbs/ae-crl-b/) | Lets clients write the recipient list |
| [SCHED-E-B](https://bacnetstack.com/documentation/bibbs/sched-e-b/) | Runs a schedule that writes this and another device |
| [T-VMT-I-B](https://bacnetstack.com/documentation/bibbs/t-vmt-i-b/) | Keeps trend logs of its own values |
| [T-ATR-B](https://bacnetstack.com/documentation/bibbs/t-atr-b/) | Says when a log has new records, and answers ReadRange |
| [DM-DDB-A](https://bacnetstack.com/documentation/bibbs/dm-ddb-a/) | Finds other devices with Who-Is |
| [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Answers Who-Is with I-Am |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Answers Who-Has with I-Have |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | DeviceCommunicationControl |
| [DM-TS-B](https://bacnetstack.com/documentation/bibbs/dm-ts-b/) | Takes TimeSynchronization |
| [DM-UTC-B](https://bacnetstack.com/documentation/bibbs/dm-utc-b/) | Takes UTCTimeSynchronization |
| [DM-RD-B](https://bacnetstack.com/documentation/bibbs/dm-rd-b/) | ReinitializeDevice: restarts |
| [DM-BR-B](https://bacnetstack.com/documentation/bibbs/dm-br-b/) | Backup and restore |

## 4. Application services supported

| Service | Notes |
|---|---|
| ReadProperty, ReadPropertyMultiple | Answers both, and sends both to device 389002. |
| WriteProperty, WritePropertyMultiple | Takes both. The schedule sends WriteProperty to device 389002. |
| Who-Is / I-Am, Who-Has / I-Have | Also broadcasts an I-Am at start-up, and looks for device 389002 with Who-Is. |
| ConfirmedEventNotification, UnconfirmedEventNotification | Sent to the recipients of Notification Class 1. |
| AcknowledgeAlarm, GetEventInformation | For Diamond's alarm. |
| ReadRange | Of the `Log_Buffer` of both logs. |
| AtomicReadFile, AtomicWriteFile | Of File 1. |
| TimeSynchronization, UTCTimeSynchronization | Set the device's clock. |
| DeviceCommunicationControl, ReinitializeDevice | With the password. |

Services the device initiates: ReadProperty, ReadPropertyMultiple and Who-Is (to device 389002), WriteProperty (the schedule), event notifications, I-Am, I-Have.

The deprecated value `disable` of DeviceCommunicationControl is refused with `service-request-denied`.

## 5. Segmentation capability

Segmented requests and segmented responses are both supported (`Segmentation_Supported` = `segmented-both`), up to 44 segments.
`Max_APDU_Length_Accepted` is 1476.

## 6. Data link layer options

**BACnet/IP**, UDP port 47808 by default, `--port` to change it. The example is no BBMD and does not register as a foreign device.

## 7. Device address binding

Dynamic: the device finds device 389002, and notification recipients that are named by device instance, with Who-Is. No static binding.

## 8. Networking options

None: the device is not a router.

## 9. Character sets supported

UTF-8.

## 10. Objects and properties

No object can be created or deleted over the network. The instance and the `Object_Name` of the Device object are set at start-up
with `--deviceID` and `--deviceName`.

The lists below were read from the running example with a BACnet client. The writable properties are those whose write the example accepted.

### Analog Input 1 "Bronze"

Object_Identifier, Object_Name, Object_Type, COV_Increment, Event_State, Out_Of_Service, Present_Value, Reliability, Status_Flags, Units, Property_List.

Writable: none.

### Analog Output 1 "Chartreuse"

Object_Identifier, Object_Name, Object_Type, COV_Increment, Event_State, Out_Of_Service, Present_Value, Priority_Array, Reliability, Relinquish_Default, Status_Flags, Units, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Analog Value 1 "Diamond"

Object_Identifier, Object_Name, Object_Type, Acked_Transitions, Notification_Class, COV_Increment, Deadband, Event_Enable, Event_State, High_Limit, Limit_Enable, Low_Limit, Notify_Type, Out_Of_Service, Present_Value, Reliability, Status_Flags, Time_Delay, Units, Event_Time_Stamps, Event_Detection_Enable, Event_Algorithm_Inhibit, Time_Delay_Normal, Reliability_Evaluation_Inhibit, Property_List.

Writable: **Event_Algorithm_Inhibit**, **Reliability_Evaluation_Inhibit**.

### Binary Input 1 "Emerald"

Object_Identifier, Object_Name, Object_Type, Event_State, Out_Of_Service, Polarity, Present_Value, Reliability, Status_Flags, Property_List.

Writable: none.

### Binary Output 1 "Fuchsia"

Object_Identifier, Object_Name, Object_Type, Event_State, Out_Of_Service, Polarity, Present_Value, Priority_Array, Reliability, Relinquish_Default, Status_Flags, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Calendar 1 "Cream"

Object_Identifier, Object_Name, Object_Type, Date_List, Present_Value, Property_List.

Writable: **Date_List**.

### Device 389005 "Chipkin Example B-BC"

Object_Identifier, Object_Name, Object_Type, APDU_Segment_Timeout, APDU_Timeout, Application_Software_Version, Daylight_Savings_Status, Description, Device_Address_Binding, Firmware_Revision, Local_Date, Local_Time, Max_APDU_Length_Accepted, Model_Name, Number_Of_APDU_Retries, Object_List, Protocol_Object_Types_Supported, Protocol_Services_Supported, Protocol_Version, Segmentation_Supported, System_Status, UTC_Offset, Vendor_Identifier, Vendor_Name, Protocol_Revision, Backup_Failure_Timeout, Configuration_Files, Database_Revision, Last_Restore_Time, Max_Segments_Accepted, Backup_And_Restore_State, Backup_Preparation_Time, Restore_Completion_Time, Restore_Preparation_Time, Property_List.

Writable: **Backup_Failure_Timeout**.

### File 1 "Ivory"

Object_Identifier, Object_Name, Object_Type, Archive, File_Access_Method, File_Size, File_Type, Modification_Date, Read_Only, Property_List.

Writable: **Archive**, **File_Size**.

### Multi State Input 1 "Hot Pink"

Object_Identifier, Object_Name, Object_Type, Event_State, Number_Of_States, Out_Of_Service, Present_Value, Reliability, State_Text, Status_Flags, Property_List.

Writable: none.

### Multi State Output 1 "Indigo"

Object_Identifier, Object_Name, Object_Type, Event_State, Number_Of_States, Out_Of_Service, Present_Value, Priority_Array, Reliability, Relinquish_Default, State_Text, Status_Flags, Current_Command_Priority, Property_List.

Writable: **Present_Value**.

### Notification Class 1 "Crimson"

Object_Identifier, Object_Name, Object_Type, Ack_Required, Priority, Recipient_List, Property_List.

Writable: **Recipient_List**.

### Schedule 1 "Saffron"

Object_Identifier, Object_Name, Object_Type, Effective_Period, Exception_Schedule, List_Of_Object_Property_References, Out_Of_Service, Present_Value, Priority_For_Writing, Reliability, Status_Flags, Weekly_Schedule, Schedule_Default, Property_List.

Writable: **Schedule_Default**.

### Trend Log 1 "Lilac"

Object_Identifier, Object_Name, Object_Type, Acked_Transitions, Notification_Class, Event_Enable, Event_State, Notify_Type, Reliability, Status_Flags, Buffer_Size, Client_COV_Increment, Event_Time_Stamps, Log_Buffer, Log_Device_Object_Property, Enable, Log_Interval, Notification_Threshold, Records_Since_Notification, Record_Count, Start_Time, Stop_Time, Stop_When_Full, Total_Record_Count, Last_Notify_Record, Logging_Type, Trigger, Event_Detection_Enable, Event_Algorithm_Inhibit, Reliability_Evaluation_Inhibit, Property_List.

Writable: **Enable**, **Start_Time**, **Stop_Time**, **Log_Interval**, **Record_Count**, **Event_Algorithm_Inhibit**, **Reliability_Evaluation_Inhibit**.

### Trend Log Multiple 1 "Magenta"

Object_Identifier, Object_Name, Object_Type, Event_State, Status_Flags, Buffer_Size, Log_Buffer, Log_Device_Object_Property, Enable, Log_Interval, Record_Count, Start_Time, Stop_Time, Stop_When_Full, Total_Record_Count, Logging_Type, Trigger, Property_List.

Writable: **Enable**, **Start_Time**, **Stop_Time**, **Log_Interval**, **Record_Count**.

### Network Port 1 "Vermilion"

Object_Identifier, Object_Name, Object_Type, Out_Of_Service, Reliability, Status_Flags, APDU_Length, IP_Address, IP_Default_Gateway, IP_DNS_Server, BACnet_IP_Mode, IP_Subnet_Mask, BACnet_IP_UDP_Port, BBMD_Accept_FD_Registrations, BBMD_Broadcast_Distribution_Table, BBMD_Foreign_Device_Table, Changes_Pending, Command, FD_BBMD_Address, FD_Subscription_Lifetime, Link_Speed, MAC_Address, Network_Number, Network_Number_Quality, Network_Type, Protocol_Level, Command_Validation_Result, Property_List.

Writable: **FD_Subscription_Lifetime**.
