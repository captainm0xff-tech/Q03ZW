<a id="top"></a>

# Q03ZW Device Communication Protocol

[Web edition · Search & print](https://captainm0xff-tech.github.io/Q03ZW/en.html) · [简体中文](README.md) · [Changelog](CHANGELOG.md)

**V1.0**　·　2026.11.24　·　BLE / TCP / RTSP / SRT / RTMP

[Connect a camera](#camera-connection) · [Frames](#frames) · [Payload sizes](#payload-lengths) · [BLE](#section-008) · [TCP](#section-045) · [Streaming](#network-transmission)

**[Third-party device integration guide ↗](https://captainm0xff-tech.github.io/Q03ZW/integration-en.html)**　Find setup, control, encrypted streaming and compatibility answers in A1–B6. [简体中文](https://captainm0xff-tech.github.io/Q03ZW/integration.html) · [Read on GitHub](INTEGRATION-EN.md)

<a id="overview"></a>

## Protocol overview

| Section | Content | Use case |
|---|---|---|
| 1 | Common and extended frame formats | Understand command framing and checksums |
| 2 | Bluetooth control and status commands | Discover nearby devices, configure networking, and read network status |
| 3 | TCP control protocol | Device control, heartbeats, image and audio parameters |
| 4 | TCP video and audio transport | LAN video and audio frame transport |
| 5 | Camera discovery and connection | Bluetooth discovery, IP readback, network setup, TCP connections, and RTSP preview |
| 6 | SRT and RTMP network transmission | Quick access to SRT and RTMP configuration, readback, and connection status commands |

<a id="version"></a>

## Protocol version

| No. | Version | Notes |
|---|---|---|
| 1 | V1.0 (2026.11.24) | Initial version |

<a id="frames"></a>

## Common Protocol Frame Formats

The following two tables describe the protocol frame formats. Fields are listed in transmission order to support byte-by-byte packet construction and checksum calculation.

<a id="standard-frame"></a>

### Standard frame

| Header | TAG | LENGTH | VALUE | Checksum | Trailer |
|---|---|---|---|---|---|
| 0x55AA | uint8_t | uint8_t | uint8_t * | XOR of TAG, LENGTH, and VALUE; excludes the header and trailer | 0xF0 |

<a id="extended-frame"></a>

### Extended frame

| Header | TAG | EXT_LENGTH | EXT_TAG | HEAD CRC | VALUE | Checksum | Trailer |
|---|---|---|---|---|---|---|---|
| 0x55AA | 0x69 | uint16_t, high byte first | uint16_t, high byte first | XOR from TAG through EXT_TAG | uint8_t * | XOR of all data except the header, trailer, and the checksum field itself | 0xF0 |

EXT_LENGTH is the combined length of EXT_TAG, HEAD CRC, and VALUE. The extended protocol supports VALUE payloads longer than 255 bytes.

**Note: all payload data in VALUE is transmitted in little-endian byte order.**

<a id="payload-lengths"></a>

### Key Payload Lengths

Standard frame size = VALUE + 6; extended frame size = VALUE + 10; EXT_LENGTH = VALUE + 3. The extended header length and TAG are transmitted high byte first; multibyte integers within VALUE are little-endian.

| Interface | Structure or payload | VALUE bytes |
|---|---|---|
| 0x10 | app_control_lens_t | 30 |
| 0x11 | app_control_image_t | 29 |
| 0x12 | app_control_state_t | 30 |
| 0x1a | app_set_time_t | 39 |
| 0x21 / 0x22 | app_set_hdmi_t | 26 |
| 0x30 / 0x31 | app_set_wb_t | 34 |
| 0x36 / 0x37 legacy format | app_set_rtmp_t | 234 |
| 0x36 / 0x37 extended format | app_set_rtmp_ext_t | 246 |
| 0x65 request | app_set_Pre_t | 26 |
| 0x65 response | app_get_pre_t | 30 |
| 0x66 | app_set_networke_t | 75 |
| 0x6a | app_NetCodingParam_t | 38 |
| 0x6c | app_ImageRotateConf_t | 26 |
| EXT 0x01 / 0x02 response | app_srt_t | 430 |
| 0x16 fields defined in this document | dev_send_heartbeat_t | 150 |
| EXT 0x02 request | product_sn[24] | 24 |
| BLE 0x01 | app_set_dev_wifi_apmode_t | 34 |
| BLE 0x06 | app_set_dev_wifi_stamodeV2_t | 246 |
| BLE 0x03 | dev_apmode_ok_t | 76 |
| BLE 0x04 | dev_stamode_ok_t | 26 |
| BLE 0x07 | dev_ipV2_t | 246 |

<a id="section-000"></a>

## 1 Protocol description

A command frame consists of the following parts.

Command identifier (TAG).

LENGTH: the length of VALUE in bytes. This is an 8-bit field with a maximum value of 255.

DATA: see the definitions below.

The extended protocol primarily supports payloads longer than 255 bytes.

EXT_LENGTH: the combined length of EXT_TAG, HEAD CRC, and VALUE.

VALUE: the command-specific payload, identified by EXT_TAG.

<a id="section-008"></a>

## 2 Bluetooth control and status commands (BLE)

The app uses this Bluetooth protocol to discover nearby devices and control nearby CPS devices. The payload generally begins with the device serial number.

```c
#define AP_STA_UUID "ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356"
#define DEV_IP_V2_UUID "90753043-6E40-4590-AFF6-5B48F6412E2F"
```

The following two main Bluetooth characteristics are used:

1\) AP_STA_UUID: write TAG=0x01 or TAG=0x06 to configure AP or STA mode. For read operations, the device returns TAG=0x03 or TAG=0x04.

2\) DEV_IP_V2_UUID: read operation; the device returns TAG=0x07.

<a id="section-015"></a>

### 2.1 App command to configure AP mode (TAG 0x01)

<a id="section-016"></a>

#### 2.1.1 Payload description

TAG 0x01 configures a connected device to use AP mode. The payload structure is app_set_dev_wifi_apmode_t.

<a id="section-018"></a>

#### 2.1.2 VALUE structure definition

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t workstatus; // 0x02: AP mode; other values currently have no defined meaning
    uint8_t frequency_mode; // 0x0: 2.4 GHz band; 0x1: 5 GHz band
    uint8_t set_unit_type; //0 default
    uint16_t devVideoHeight; // Set resolution to 1080
    uint8_t devVideoBitrate; // Set bitrate to 4 (unit: Mbs, as written in the source)
    uint8_t videofps; // Actual frame rate; the current Q03ZW configuration uses 25 or 30, not a 0/1/2 enumeration
    uint8_t CountryCode[3]; //(alpha-2 country codes defined by ISO 3166-1)
} app_set_dev_wifi_apmode_t;
```

product_sn is provided in Device Name in the Bluetooth scan response and is also included in the advertising packet.

Ensure product_sn and workstatus are correct. If either is incorrect, the device returns immediately without any notification; this must be detected during integration testing.

1\) While switching modes, the device ignores incoming commands without any notification.

2\) If the requested mode matches the current network mode, the status returned by TAG 0x07 does not change. The device performs no operation and returns immediately.

3\) If the requested mode differs from the current mode, wlan_state in TAG 0x07 first changes to 0x03. On successful switching it changes to 0x02; on failure it changes to 0. The device saves the last requested mode and uses it to configure the network after the next reboot.

<a id="section-025"></a>

### 2.3 App command to configure STA mode (TAG 0x06)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char wifi_ssid[33];
    char wifi_password[64];
    char wifi_bssid[18]; // BSSID, for example: c2:9f:49:4e:f5:6a
    uint8_t workstatus; // 0x01: station mode; other values currently have no defined meaning
    uint8_t ip_state; // 0x0 dhcp
    char wlan_ip[32];
    char subnetmask[32];
    char gateway[32];
    uint8_t set_unit_type; //0 default
    uint16_t devVideoHeight; // Set resolution to 1080
    uint8_t devVideoBitrate; // Set bitrate to 4
    uint8_t videofps; // Actual frame rate; the current Q03ZW configuration uses 25 or 30, not a 0/1/2 enumeration
    uint8_t distribution_network_sign; // 0: configure the network and resolution; 1: read resolution settings only, without configuring the network
    uint8_t CountryCode[3]; //(alpha-2 country codes defined by ISO 3166-1)
} app_set_dev_wifi_stamodeV2_t;
```

Notes:

1\) The original STA configuration command uses TAG=0x02. Its SSID and password lengths do not meet general Wi-Fi requirements. TAG=0x06 was added to configure STA mode with longer SSID and password fields.

2\) TAG=0x06 must be used with the new BLE characteristic 90753043-6E40-4590-AFF6-5B48F6412E2F. Support for this characteristic indicates support for the extended SSID and password lengths. (20260626)

<a id="section-030"></a>

### 2.4 Device response to AP configuration (TAG 0x03)

TAG is 0x03. Length can be obtained directly using sizeof on the following payload structure.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char wifi_ssid[30];
    char wifi_password[20];
    uint8_t workstatus; // 0x01: station mode; 0x02: AP mode; other values currently have no defined meaning
    uint8_t reserved; // Reserved field
} dev_apmode_ok_t;
```

<a id="section-033"></a>

### 2.5 Device response to STA configuration (TAG 0x04)

TAG is 0x04. Length can be obtained directly using sizeof on the following payload structure.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t workstatus; // 0x01: station mode; 0x02: AP mode; other values currently have no defined meaning
    uint8_t reserved; // Reserved field
} dev_stamode_ok_t;
```

<a id="section-036"></a>

### 2.6 IP address returned by the device (TAG 0x07)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char wlan_ip[32]; // Wireless IP address
    uint8_t wlan_state; // Wireless interface mode: 0x0: Wi-Fi error; 0x01: station mode; 0x02: AP mode; 0x03: switching modes
    char wifi_ssid[33];
    char wifi_password[64];
    char wifi_bssid[18]; // BSSID, for example: c2:9f:49:4e:f5:6a
    uint8_t ip_state; // 0x0 dhcp 0x1 static ip
    char subnetmask[32];
    char gateway[32];
    uint8_t BitMaskByte; // bit1: RTSP authentication supported
    char DevVersion[8]; // Device firmware version
} dev_ipV2_t;
```

Notes:

1\) The original IP query command uses TAG=0x05. Its SSID and password lengths do not meet general Wi-Fi requirements. TAG=0x07 was added for IP queries with extended SSID and password lengths.

2\) TAG=0x07 must be used with the new BLE characteristic 90753043-6E40-4590-AFF6-5B48F6412E2F. Support for this characteristic indicates support for the extended SSID and password lengths. (20260626)

3\) BitMaskByte definitions:

bit4: extended network encoding parameters supported, TAG=0x6a

bit5: RTMP H.265 supported

<a id="section-045"></a>

## 3 TCP control protocol

Protocol structures use 1-byte packing (#pragma pack(1)); do not transmit structures using the compiler's default alignment. See the [payload length table](#payload-lengths); skip heartbeat bytes beyond the fields defined here according to LENGTH.

```c
typedef signed char sint8_t;
typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;
#pragma pack(1)
```

After discovering the device over Bluetooth and configuring and connecting to Wi-Fi, the app establishes a socket connection and sends control commands over TCP. These commands control image parameters, operating modes, focus, zoom, and other functions. The frame header, trailer, and checksum follow Section 1. The following sections define TAG and VALUE.

1\) The app sends control commands and firmware package data to device port 19017. The device returns reception status for certain control commands and firmware transfers on port 19017. The app also reports streaming status on port 19017 when connecting and whenever the status changes. The app must send a keepalive heartbeat to port 19017 once per second. If the device receives no heartbeat for more than 10 seconds, it disconnects and resumes listening.

2\) The device sends heartbeat data to the app through port 19015 once per second.

3\) App control commands, device status responses, and device heartbeats must all carry the SN. When establishing a connection, send TAG 0x6a and TAG 0x14 to start device encoding.

<a id="section-050"></a>

### 3.1 App lens control command (TAG 0x10)

The current CA handles ctrlnum values 0x1 through 0x4 only. Focus mode afmode=2 selects area focus; the original Rack description has been corrected to match the implementation. The previous Tof description for afmode=3 has no corresponding handler in the reviewed CA code.

TAG is 0x10. Length can be obtained directly using sizeof on the following payload structure.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t afmode; // Current CA handling: 0: auto; 1: manual; 2: area focus; 3 has no handler
    uint8_t focusctrl; // Focus control: 0: stop; 0x21~0x27: far; 0x31~0x37: near
    uint8_t zoomctrl; // Zoom control: 0: stop; 0x21~0x27: tele; 0x31~0x37: wide
    uint8_t presetact; // Preset action: 1: set; 2: clear; 3: call
    uint8_t presetnum; // Preset number; currently supports 1~3
    uint8_t ctrlnum; // 0x1: focus mode; 0x2: focus action; 0x3: zoom; 0x4: preset; current CA has no 0x5 PT handler
} app_control_lens_t;
```

<a id="section-053"></a>

### 3.2 App image control command (TAG 0x11)

This document uses the confirmed external field name Hue. The CA member remains wbscene, but its read and write paths use CFG_PARAM_E_HUE and BSP_SetHue respectively. The field's packet position, type, and length are unchanged.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t brightness; // Brightness: 0~14
    uint8_t contrast; // Contrast: 0~14
    uint8_t Hue;
    uint8_t saturation; // Saturation: 0~14
    uint8_t sharpness; // Sharpness: 0~11
} app_control_image_t;
```

Notes:

1\) Hue: image hue parameter, range 0~14.

Setting brightness, contrast, Hue, saturation, and sharpness all to 0xFF restores the default settings.

<a id="section-058"></a>

### 3.3 App device status control command (TAG 0x12)

videofps carries the actual frame rate. The current CA CH-NetsVideoFps configuration lists 25 and 30 only, with a default of 30; do not send 0/1/2. The same rule applies to TAG 0x6a and frame-rate fields forwarded to CA by Bluetooth AP/STA setup.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t video_type; // Reserved; set to 0
    uint16_t devvideoheight; // Preview video height: 1080
    uint8_t videoCodeRate; // Preview video bitrate; supports 4 Mbps
    uint8_t NetCodingTypeFormat; // 0: H264 1:H265
    uint8_t videofps; // Actual frame rate; the current Q03ZW configuration uses 25 or 30, not a 0/1/2 enumeration
} app_control_state_t;
```

<a id="section-060"></a>

### 3.4 App audio and video control command (TAG 0x13)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t audiovolume; // Volume
    uint8_t audiomute; // Mute switch: 0: mute disabled; 1: mute enabled
    uint8_t audio_alg_level; // Audio noise reduction level: 0: no algorithm; 1: low; 2: medium; 3: high
} app_control_av_t;
```

<a id="section-062"></a>

### 3.5 App heartbeat response command (TAG 0x14)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t pushstream; // Device video streaming status: 0: not streaming; 1: streaming; 2: the app forwards this stream to a server
} app_resp_heartbeat_t;
```

<a id="section-064"></a>

### 3.6 Device heartbeat command (TAG 0x16)

Heartbeat length is not fixed across firmware versions. For a device running the same firmware version, the heartbeat packet length is fixed.

```c
typedef struct {
    app_control_image_t stImage;
    uint16_t batterycapacity; // batterycapacity=0~100 represents a displayed battery level of 0~100%
    uint8_t chargingstate; // Charging status: 1: charging; 0: not charging
    uint8_t afstate; // 0: auto; 1: manual; 2: area focus
    uint8_t presetstate[3]; // [0] through [2] correspond to presets 1 through 3; each element is 0: not set, 1: set
    uint8_t audiovolume; // Volume
    uint8_t audiomute; // Mute switch: 0: mute disabled; 1: mute enabled
    uint8_t uvcstate; // Upper 4 bits: encoding type, 0: not encoding, 1: H.264, 2: MJPEG, 3: YUY2; lower 4 bits: encoded height, 0: not encoding
    // 1:360 2:720 3:1080 4:2160
    char version[16]; // Software version
    uint16_t devvideoheight; // App preview video height
    uint16_t hdmi_height; // HDMI output height; supports 720/1080/2160
    uint8_t sd_state; // bit7: 0: not recording; 1: recording. bit0~bit6: 0: card inserted normally; 1: SD card absent, prompt the user to insert a card
    // 2: SD card requires formatting; 3: SD card capacity below 1G; 4: SD card error
    uint8_t audio_state; //0 mic; 1 line in
    uint8_t audio_alg_level; // Audio noise reduction level: 0: no algorithm; 1: low; 2: medium; 3: high
    uint8_t gesture_alg_status; // Gesture algorithm switch; reserved
    char dev_name[24]; // Device name, maximum 24 bytes
    uint8_t wdr; // Range: 0~5
    uint8_t blc; // Range: 0~1
    uint8_t image_style; // Image style: 0: default; 1: beauty
    uint8_t spot_light_mode; // Exposure mode
    uint8_t spot_light_value; // Exposure region value
    uint8_t ndi_mode; // Reserved
    uint8_t usb_mode; //0 device(UVC) 1 host(POE) ;
    char eth_ip[32]; // Wired interface IP address; transmit all zeros if no cable is connected
    uint8_t fps; // Actual frame rate; the current configuration uses 25 or 30
    uint8_t hdmi_fps; // Not assigned by the current heart_beat_proc(); remains 0 after initialization and must not be interpreted as a valid frame rate
    uint8_t rtmp_stat; // 0: disconnected; 1: streaming
    uint8_t videoCodeRate; // Preview video bitrate: 2~24Mbps
    uint16_t devVideoheightV2; // Reserved
    uint8_t area_af_lock; // 0: unlock; 1: lock (added for Q03ZW)
    uint8_t area_exp_lock; // 0: unlock; 1: lock (added for Q03ZW)
    uint8_t BitMaskByte1; // bit0: 1 [portrait orientation] (added for Q03ZW)
    uint32_t sdRecordTime; // Unit: seconds (SD card recording time) (added for Q03ZW)
    uint16_t ZoomPos; // Current zoom position (added for Q03ZW)
    uint16_t FocusPos; // Current focus position (added for Q03ZW)
    uint8_t NetCodingType; // 0: H.264; 1: H.265 (added for Q03ZW)
    uint32_t BitMaskByte2;
    uint8_t AudioSource; // 1: LINE IN connector; 2: built-in MIC (added for Q03ZW, 20260603)
    uint8_t BitMaskByte3; // bit0: 1 [0x69 extend protocol]
} dev_send_heartbeat_t;
```

1\) Added fields: area_af_lock, area_exp_lock, BitMaskByte1, sdRecordTime, ZoomPos, and FocusPos.

2\) BitMaskByte1, bit0 = 1, indicates portrait orientation support.

3\) BitMaskByte1, bit1: 1 (bit1 value is 1), indicates support for the new RTMP protocol. The app uses the new protocol for all communication with devices that support it, and otherwise uses the old protocol. (2025-10-17)

4\) For Q03ZW, the portrait resolution is also returned in devvideoheight.

5\) BitMaskByte1, bit2: 1, indicates support for SD card recording at power-on. (2025-10-20)

6\) BitMaskByte1, bit3: 1, indicates support for setting the encoding format and fps using TAG 0x12. (2025-10-29)

7\) BitMaskByte1, bit4: 1, indicates support for manual exposure using TAG 0x2d and exposure parameter retrieval using 0x64. Q03ZW only. (2025-11-18)

8\) BitMaskByte1, bit5: 1, indicates support for setting SRT Caller mode using TAG 0x1f.

9\) BitMaskByte1.bit6 is undefined and not set in the current CA, so it remains 0. TAG 0x10 has no PT control handler for ctrlnum=0x5; this bit must not be interpreted as indicating PT support.

10\) BitMaskByte1, bit7 = 1, indicates support for forced SD card formatting using TAG 0x67.

11\) BitMaskByte2 controls whether each function is displayed; 1 indicates support. bit0: NDI; bit1: RTSP; bit2: SRT; bit3: SRT Caller; bit4: RTMP

bit5: presets; bit6: network settings switch; bit7: app-controlled power-off (TAG 0x18)

12\) BitMaskByte3 definitions:

bit0=1: extended protocol 0x69 supported

bit1=1: command 0x6a supported

bit2=1: command 0x6b supported

bit3=1: command 0x6c supported

bit4=1: command 0x6d supported

bit5=1: RTMP H.265 streaming supported

bit6=1: command 0x6e supported

batterycapacity=0~100 represents a displayed battery level of 0~100.

batterycapacity=10 represents a 10% battery level; prompt the user to charge the device.

<a id="section-089"></a>

### 3.7 App firmware upgrade command (TAG 0x17)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char image_md5[33]; // MD5 of the firmware file
    int32_t image_len; // Firmware file length
} app_update_image_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t update_state; // 0: upgrade successful; 1: upgrade failed; 2: incorrect MD5
} dev_update_state_t;
```

After sending the upgrade command (app_update_image_t), the app immediately sends the firmware package as raw TCP data, without the framing defined in Section 1. Other TCP control packets must not be interleaved. The device returns the upgrade status to the app using dev_update_state_t.

<a id="section-093"></a>

### 3.8 App factory reset command (TAG 0x18)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_default; // 1: restore factory settings; other values are invalid
    uint8_t power_off; // 1: power off; other values are invalid. Note : check heartbeat capabilities before using this field
} app_set_default_t;
```

<a id="section-095"></a>

### 3.9 App recording control command (TAG 0x19)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t start_record; // 0: stop recording; 1: start recording
    uint8_t sd_format; // 0: no operation; 1: format SD card
} app_start_record_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t record_state; // 0: operation successful (recording or formatting); 1: SD card absent, prompt the user to insert a card; 2: formatting required; 3: SD card capacity below 1G; 4: SD card error
} dev_record_state_t;
```

<a id="section-098"></a>

### 3.10 App time synchronization command (TAG 0x1a)

The time synchronization VALUE is fixed at 39 bytes. Tformat occupies 15 bytes: in timestamp mode, clear the structure, fill mstime, timeZone, and timeDelta, and explicitly set Tformat.date[14] to 1. If this byte is 0, CA processes a 14-digit date string. timeZone is an integer offset in hours, positive east of UTC (for example, +8); the accepted range is -12 to +12 and does not represent half-hour time zones. timeDelta is the RTT in milliseconds: 0 performs baseline synchronization; a positive value below 60 is used for RTT/2+33ms compensation only if it improves on the previous RTT. Negative values do not adjust the time.

Synchronize time using the mstime timestamp format.

App-to-device payload

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    union {
        char date[15]; // Date format
        struct {
            unsigned long long mstime; // 64-bit UTC timestamp (time zone 0), in milliseconds
            signed char timeZone; // Integer hours, -12 to +12; positive east of UTC, for example +8 for Beijing time
            short timeDelta; // Previous round-trip time (RTT) in ms; 0: baseline synchronization; a positive value must be below 60 to qualify for compensation
        };
    }Tformat;
} app_set_time_t;
```

The device also replies using TAG 0x1a, with the following structure.

```c
typedef struct {
    char product_sn[24]; //char product_sn[24] ="CPS202302281025"
    uint8_t time_state; // 1: date format; 2: timestamp format; 0: invalid
} dev_set_time_state_t;
```

Time synchronization response structure

<a id="section-105"></a>

### 3.11 App command to set HDMI output resolution (TAG 0x21)

The current CA HDMI set payload contains only product_sn[24] and hdmi_height, totaling 26 bytes. It does not include fps or set the frame rate.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint16_t hdmi_height; // Video encoding resolution; supports 720/1080/2160
} app_set_hdmi_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_hdmi_state_t;
```

<a id="section-108"></a>

### 3.12 App command to read HDMI output resolution (TAG 0x22)

The current CA HDMI read response is also 26 bytes and returns product_sn and hdmi_height only, without fps.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint16_t hdmi_height; // Video encoding resolution; supports 720/1080/2160
} app_get_hdmi_t;
```

<a id="section-110"></a>

### 3.13 App command to set anti-flicker parameters (TAG 0x23)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t freq_mode; // 0: outdoor mode, anti-flicker off; 1: 50 Hz; 2: 60 Hz
} app_set_antiflicker_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_antiflicker_state_t;
```

<a id="section-113"></a>

### 3.14 App command to get anti-flicker parameters (TAG 0x24)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t freq_mode; // 0: outdoor mode, anti-flicker off; 1: 50 Hz; 2: 60 Hz
} app_get_antiflicker_t;
```

<a id="section-115"></a>

### 3.15 App command to set the device name (TAG 0x25)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char dev_name[24]; // Device name, maximum 24 bytes; the final byte must be '\0'
} app_set_devname_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_devname_state_t;
```

The device name must use UTF-8. After the name is changed and the network reconnects, the BLE local name is updated to the device name. The BLE manufacturer information contains cps followed by the serial number. The device name is synchronized to the app through heartbeat packets.

<a id="section-119"></a>

### 3.16 App command to configure the NDI license (TAG 0x26)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char ndi_license_name[64];
    char ndi_license_id[64];
} app_set_ndi_license_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_ndi_license_state_t;
```

If NDI license configuration succeeds, the device returns the configuration status and automatically reboots; the app must notify the user with a dialog. On failure, the device only returns the status and does not reboot. Setting both ndi_license_name and ndi_license_id to "set-default" restores the factory NDI license; after returning the status, the device automatically reboots, and the app must notify the user.

<a id="section-123"></a>

### 3.17 App command to get the NDI license (TAG 0x27)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char ndi_license_name[64];
    char ndi_license_id[64];
} app_get_ndi_license_t;
```

<a id="section-125"></a>

### 3.18 App command to set TOF status (TAG 0x28)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t tof_enable; // 0: off; 1: on
} app_set_tof_t;
```

<a id="section-127"></a>

### 3.19 App command to get TOF status (TAG 0x29)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t tof_enable; // 0: off; 1: on
} app_get_tof_t;
```

<a id="section-129"></a>

### 3.20 App command to set WDR (TAG 0x2a)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t wdr; // Range: 0~5
} app_set_wdr_t;
```

<a id="section-131"></a>

### 3.21 App command to set BLC (TAG 0x2b)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t blc; // Range: 0~1
} app_set_blc_t;
```

<a id="section-133"></a>

### 3.22 App command to switch image style (TAG 0x2c)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t image_style; // 0: default style; 1: beauty style
} app_set_image_style_t;
```

Notes:

1\) image_style: the new UI supports four modes, Standard, Outdoor, Pastel, and Custom, corresponding to image_style values 0x10, 0x11, 0x12, and 0x13. Outdoor and Pastel are not currently supported by the ISP, so the app does not display them.

2\) For older app versions, the structure definitions above remain in use.

<a id="section-138"></a>

### 3.23 App command to switch exposure mode (TAG 0x2d)

Old version

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure
    uint8_t value; // Valid when mode=1; range: 0~34
} app_set_spot_light_t;
```

New version; check heartbeat capabilities before use

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure; 3: manual exposure
    uint8_t value; // Valid when mode=1; range: 0~34
    uint8_t shutter; // Shutter range: 6~21
    uint8_t gain; // Gain range: 0~14
} app_set_spot_light_t;
```

The image is divided into 35 regions in a 7-by-5 grid. Exposure is calculated using only the selected region. Region indices 0~34 run from left to right, then top to bottom.

<a id="section-145"></a>

### 3.24 App command to set USB operating mode (TAG 0x2f)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t usb_mode; //0 device(UVC) 1 host(POE);
} app_set_usb_mode_t;
```

<a id="section-147"></a>

### 3.25 App command to set white balance (TAG 0x30)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; //
    uint8_t saturation; // Saturation
    uint16_t color_temperature; // Color temperature
    uint8_t chroma; // Chroma
    uint8_t r_gain; // Red gain
    uint8_t b_gain; // Blue gain
    uint8_t wb_sensitivity; // White balance sensitivity
    uint8_t one_click_trigger; // One-push trigger
    uint8_t auto_white_balance_lock; // Lock in automatic white balance mode: 0: off; 1: on.
} app_set_wb_t;
```

Notes:

1\) Setting and reading mode use the same enumeration: 0x10 Daylight (CA 5000K), 0x11 Tungsten 3000K, 0x12 Fluorescent (CA 4500K), 0x13 Shade 7500K, 0x14 Cloudy 6000K, 0x15 Custom, and 0x16 Automatic.

<a id="section-151"></a>

### 3.26 App command to get white balance (TAG 0x31)

mode matches TAG 0x30 and ranges from 0x10 to 0x16. The active read path fills mode, color_temperature, and auto_white_balance_lock only. Other fields are cleared by memset and must not be treated as actual measurements.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode;
    uint8_t saturation; // Saturation
    uint16_t color_temperature; // Color temperature
    uint8_t chroma; // Chroma
    uint8_t r_gain; // Red gain
    uint8_t b_gain; // Blue gain
    uint8_t wb_sensitivity; // White balance sensitivity
    uint8_t one_click_trigger; // One-push trigger // 0: device; 1: host
    uint8_t auto_white_balance_lock; // Lock in automatic white balance mode: 0: off; 1: on.
} app_get_wb_t;
```

<a id="section-153"></a>

### 3.27 App command to set recording bitrate (TAG 0x32)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps
    uint16_t devvideoheight; // Video format; supports 720/1080
} app_set_CodeRate_t;
```

<a id="section-155"></a>

### 3.28 App command to get recording bitrate (TAG 0x33)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps
    uint16_t devvideoheight; // Video format; supports 360/720/1080/2160
} app_get_CodeRate_t;
```

<a id="section-157"></a>

### 3.29 App command to flip the image (TAG 0x34)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mountMode; // Mounting orientation: 0: upright; 1: inverted
} app_set_MountMode_t;
```

<a id="section-159"></a>

### 3.30 App command to get image mounting orientation (TAG 0x35)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mountMode; // Mounting orientation: 0: upright; 1: inverted
} app_get_MountMode_t;
```

<a id="section-161"></a>

### 3.31 App command to configure RTMP streaming (TAG 0x36)

Example: a 300-byte URL excluding NUL is sent in three fragments, all with url_size=300. The pairs (url_offset, URL bytes in fragment) are (0,128), (128,128), and (256,44); LENGTH is 246 for every fragment. Zero-fill the unused rtmp_url tail. CA terminates the reassembled string.

Every fragment receives a TAG 0x36 set_rtmp_state_t response (25 bytes). set_state=0 means the fragment was accepted; for the final fragment, it also means the configuration was applied. set_state=1 indicates failure. Configuration is not applied until all fragments arrive. Wait for each response before sending the next fragment. After a connection change or fragment error, resend the entire URL from offset=0; resuming from an acknowledged intermediate fragment is unsupported. This acknowledgment does not indicate a successful RTMP server connection; query TAG 0x5c separately.

Extended URL fragmentation: send fragments sequentially over the same connection, starting at url_offset=0. Each subsequent offset must equal the number of bytes already received; copy min(128, url_size-url_offset) bytes per fragment. url_size, enable, and PowerOnPushEn must match across fragments; the username, password, and other settings come from the first fragment. url_size may exclude NUL or include one trailing NUL. Data after an embedded NUL is rejected. url_size must not exceed 512.

LENGTH distinguishes the structures: app_set_rtmp_t is 234 bytes and app_set_rtmp_ext_t is 246 bytes; the current CA rejects other lengths. BitMaskByte1.bit1 indicates extended RTMP protocol support. A valid URL must use rtmp:// or rtmps://, contain a nonempty host and path, and contain no spaces, control characters, or DEL. The current RTMP_URL_CAP is 512, allowing at most 511 URL bytes excluding the terminating NUL, rather than the 4096 bytes mentioned in the old internal buffer comment.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // RTMP switch: 0: off; 1: on
    char rtmp_url[128]; // Streaming URL
    char username[40]; // Username; initially defaults to NULL
    char password[40]; // Password; initially defaults to NULL
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps; currently unused
} app_set_rtmp_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // RTMP switch: 0: off; 1: on
    char rtmp_url[128]; // Streaming URL
    char username[40]; // Username; initially defaults to NULL
    char password[40]; // Password; initially defaults to NULL
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps; currently unused
    uint16_t url_size; // Length of the complete RTMP URL
    uint16_t url_offset; // URLs longer than 128 bytes (rtmp_url[128]) require multiple transmissions. offset is the URL offset, starting at 0
    uint8_t PowerOnPushEn; // 1: stream at power-on; 0: do not stream at power-on
    uint8_t reserve[7];
} app_set_rtmp_ext_t,app_get_rtmp_ext_t;
```

app_set_rtmp_ext_t extends app_set_rtmp_t to support URLs longer than 128 bytes while remaining compatible with the old protocol used by devices already shipped.

1\) The reserved field is shortened by one byte, from reserve[8] to reserve[7]. PowerOnPushEn is added to indicate whether streaming starts at power-on. (2025-10-15)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_rtmp_state_t;
```

<a id="section-167"></a>

### 3.32 App command to get RTMP streaming information (TAG 0x37)

The read response format depends on the saved configuration: the legacy VALUE is 234 bytes, including videoCodeRate; each extended-format fragment is 246 bytes. Extended responses have increasing url_offset values; the app reassembles them using url_size. An extended response with url_size=0 represents an empty configuration, not a valid streaming URL.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // RTMP switch: 0: off; 1: on
    char rtmp_url[128]; // Streaming URL
    char username[40]; // Username; initially defaults to NULL
    char password[40]; // Password; initially defaults to NULL
    uint8_t videoCodeRate; // Matches the CA read-response structure
} app_get_rtmp_t;
```

<a id="section-169"></a>

### 3.33 App command to set the tally light (TAG 0x38)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Tally light switch: 0: off; 1: on
} app_set_Tally_t;
```

<a id="section-171"></a>

### 3.34 App command to get tally light status (TAG 0x39)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Tally light switch: 0: off; 1: on
} app_get_Tally_t;
```

<a id="section-173"></a>

### 3.35 App command to set point focus parameters (TAG 0x3a)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    float x;
    float y;
} app_set_point_focus_t;
```

<a id="section-175"></a>

### 3.36 App command to force a factory reset (TAG 0x3b)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Forced factory reset switch: 1: enable
} app_set_force_default_t;
```

<a id="section-177"></a>

### 3.37 App command to get basic NDI information (TAG 0x50)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // NDI enabled: 0: disabled; 1: enabled
    uint8_t EncodeProFile; // Encoding quality level: 1: ultra uhd; 2: ultra hd
    //3.high uhd 4.high hd 5.medium uhd 6.medium hd 7.low
    char NdiDeviceName[40]; // NDI device name
    char NdiMainStreamName[40]; // NDI stream name
} app_get_ndi_basic_info_t;
```

<a id="section-179"></a>

### 3.38 App command to get advanced NDI information (TAG 0x52)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "BDG202302281025"; assignment using strcpy is also supported
    char group_name[40];
    uint8_t multicast_enable; // Multicast: 0: disabled; 1: enabled
    char multicast_ip[64]; // Multicast address
    char multicast_netmask[64]; // Multicast netmask
    uint8_t dis_server_enable; // Discovery server: 0: disabled; 1: enabled
    char dis_server_ip[40]; // Discovery server address
} app_get_ndi_high_level_info_t;
```

<a id="section-181"></a>

### 3.39 App command to set basic NDI information (TAG 0x51)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // NDI enabled: 0: disabled; 1: enabled
    uint8_t EncodeProFile; // Encoding quality level: 1: ultra uhd; 2: ultra hd
    //3.high uhd 4.high hd 5.medium uhd 6.medium hd 7.low
    char NdiDeviceName[40]; // NDI device name
    char NdiMainStreamName[40]; // NDI stream name
} app_set_ndi_basic_info_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_ndi_state_t;
```

<a id="section-184"></a>

### 3.40 App command to set advanced NDI information (TAG 0x53)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "BDG202302281025"; assignment using strcpy is also supported
    char group_name[40];
    uint8_t multicast_enable; // Multicast: 0: disabled; 1: enabled
    char multicast_ip[64]; // Multicast address
    char multicast_netmask[64]; // Multicast netmask
    uint8_t dis_server_enable; // Discovery server: 0: disabled; 1: enabled
    char dis_server_ip[40]; // Discovery server address
} app_set_ndi_high_level_info_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_ndi_state_t;
```

<a id="section-187"></a>

### 3.41 App command to get network interface information (TAG 0x56)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "BDG202302281025"; assignment using strcpy is also supported
    char poeNCIp[16]; //poe network card ip addr
    char poeNCMac[18]; // PoE network interface MAC address, for example: c2:9f:49:4e:f5:6a
    char wifiNCIp[16]; //wifi network card ip addr
    char wifiNCMac[18]; // Wi-Fi network interface MAC address, for example: c2:9f:49:4e:f5:6a
    char acDeviceModelOuter[32]; // External model identifier
} app_get_nicinfo_t;
```

<a id="section-189"></a>

### 3.42 App command to get lens information (TAG 0x57)

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "BDG202302281025"; assignment using strcpy is also supported
    float ZoomRatio; // Zoom ratio, including digital zoom
} app_get_control_lens_t;
```

<a id="section-191"></a>

### 3.43 RTMP connection status query (Q03ZW NEW), set: TAG 0x5c, get: TAG 0x5c

```c
//rtmp connect state:
//ConnectState = 1 "RTMP Server Status : Connect to server …"
//ConnectState = 2 "RTMP Server Status : Connection success"
//ConnectState = 3 "RTMP Server Status : Connection timeout"
//ConnectState = 4 "RTMP Server Status : Disconnect with server"
//ConnectState = 5 "RTMP Server Status : RTMP disable"
//ConnectState = 6 "RTMP Server Status : RTMP enable"
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t ConnectState; //rtmp Connection status
    uint8_t reserve[3];
} app_get_rtmp_state_t,app_set_rtmp_state_t;
```

The app queries device status; the device does not report it unsolicited. A query interval of 1 second is recommended.

<a id="section-194"></a>

### 3.44 Region focus (Q03ZW New), set: TAG 0x5f

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t FocusLockState; //device response focus lock state:
    // 0: unlock; 1: lock (indicates that focusing has finished)
    uint8_t reserve[3];
} app_set_focuslock_t;
```

Valid only in region focus mode.

<a id="section-197"></a>

### 3.45 Region exposure compensation (Q03ZW New), set: TAG 0x60

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    sint8_t ExpCompLevel; // App sets the device exposure compensation level (signed value)
    uint8_t applock; //app lock state: 0[unlock] 1[lock]
    uint8_t reserve[2];
} app_set_expcomp_t;
```

Valid only in region exposure mode.

<a id="section-200"></a>

### 3.46 OSD text prompt overlay (Q03ZW New), TAG 0x61

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t OpCode; //Operate Code: 0[Set] 1[Get]
    uint8_t DisplaySw; //prompt switch: 0[OFF] 1[ON]
    char acPromptBuf[64]; //Prompt Content: Only Support ASCII
    uint8_t DisplayPos; //Prompt Display Position: 0[Upper left] 1[Upper right] 2[Lower left] 3[Lower right]
    uint8_t reserve[8];
} app_Osd_SimplePrompt_t;
```

Both set and get operations use TAG=0x61. OpCode identifies the operation.

<a id="section-203"></a>

### 3.47 Absolute zoom and focus position control (Q03ZW New), TAG 0x62

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t OpCode; //Operate Code: 0[Zoom Set] 1[Focus Set] 2[Get]
    uint16_t ZoomRangeMin; //for get Zoom Min
    uint16_t ZoomRangeMax; //for get Zoom Max
    uint16_t FocusRangeMin; //for get Focus Min
    uint16_t FocusRangeMax; //for get Focus Max
    uint16_t ZoomCurPos; //for get or set zoom pos
    uint16_t FocusCurPos; //for get or set focus pos
    uint8_t ZoomSpeed; //Zoom Speed. range 1~7. default speed: 0
    uint8_t FocusSpeed; //focus Speed. not used
    uint16_t reserve[2];
} app_ZF_AbsCtrl_t;
```

Both set and get operations use TAG=0x62. OpCode identifies the operation.

1, OpCode: 0[Zoom Set] 1[Focus Set] 2[Get]

2\) FocusSpeed is not currently supported; set it to 0.

3\) Set ZoomSpeed to 0 to use the device default speed.

<a id="section-209"></a>

### 3.48 Extended SD card command (Q03ZW New), TAG 0x63

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t OpCode; //Operate Code: 0[Set] 1[Get]
    uint8_t PowerOnRecordEn; //Power On Record: 1 enable 0 disbale
    uint8_t reserve[7];
} app_SdCard_Extended_t;
```

1\) This extended SD card command adds PowerOnRecordEn for automatic SD card recording at power-on. Use it together with bit2 of BitMaskByte1 in the heartbeat (TAG 0x16). (2025-10-20)

<a id="section-212"></a>

### 3.49 App command to get exposure mode (Q03ZW New), TAG 0x64

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure; 3: manual exposure
    uint8_t value; // Valid when mode=1; range: 0~34
    uint8_t shutter; // Shutter range: 6~21
    uint8_t gain; // Gain range: 0~14
} app_set_spot_light_t;
```

The image is divided into 35 regions in a 7-by-5 grid. Exposure is calculated using only the selected region. Indices 0~34 run from left to right, then top to bottom. Check heartbeat capabilities before use. To retrieve the parameters, send the request with the fields left empty, as stated in the source.

<a id="section-216"></a>

### 3.50 App camera preset control (Q03ZW New), TAG 0x65

The confirmed preset range is 1 through 5 for setting, clearing, and recalling; 0 is invalid. PreCommand=0/1/2 clears, sets, or recalls a preset respectively, then returns the status of presets 1 through 5, as does PreCommand=3. Preinfo[0] corresponds to preset 1 through Preinfo[4] for preset 5. Preinfo[5] is reserved and currently remains 0.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t PrePosition; // Preset number, range 1 through 5; 0 is invalid
    uint8_t PreCommand; // 0: clear; 1: set; 2: recall; 3: query presets 1 through 5; every operation returns the status array
} app_set_Pre_t;
```

Response structure

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t Preinfo[6]; // [0] through [4] correspond to presets 1 through 5, 0: absent, 1: present; [5] is currently 0
} app_get_pre_t;
```

<a id="section-221"></a>

### 3.51 App network configuration (Q03ZW New), TAG 0x66

This response has no separate set_state field; receiving the structure does not necessarily indicate a successful setting. Invalid static addresses cause set_networke_info to fail. The app should compare the returned address with the requested value and, in DHCP mode, wait for an actual lease.

NetDevType=0 selects wlan0; the wired selection prefers eth1, then usb0. SetOrGet=0 immediately runs ifconfig/routing commands or starts udhcpc and saves the selected interface configuration. SetOrGet=1 is read-only. Both paths read back the selected interface's live IP address, subnet mask, and gateway and return the same structure. Wi-Fi AP mode skips the setting and returns actual AP information with Dhcp=1. Changing a STA address may break the control connection; the app should reconnect using the new address. If Wi-Fi is requested but wlan0 is absent, the implementation attempts a wired interface; verify the actual interface capabilities before calling.

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t SetOrGet; // 0: set; 1: get. NetDevType must also contain a valid value when reading
    uint8_t NetDevType; //0:wifi 1:poe
    uint8_t Dhcp; // 0: DHCP; 1: static
    uint8_t IpAddress[16]; // Static IP address; applies when Dhcp=1 and is ignored when Dhcp=0
    uint8_t SubnetMask[16]; // Subnet mask; applies when Dhcp=1 and is ignored when Dhcp=0
    uint8_t Gateway[16]; // Gateway; applies when Dhcp=1 and is ignored when Dhcp=0
} app_set_networke_t;
```

Both TAG 0x66 set and query operations return app_set_networke_t (75 bytes) using the same TAG. The response contains the selected interface's actual IP address, subnet mask, and gateway, rather than always returning Wi-Fi information. See the additional notes in this section.

<a id="section-224"></a>

### 3.52 Forced SD card formatting (Q03ZW New), TAG 0x67

```c
typedef struct {
    char product_sn[24]; //
    uint8_t OpCode; //Operate Code: 0[Set] 1[Response]
    uint8_t FormatState; // Formatting status: 0: succeed
} app_ForceSdFormat_t;
```

Both set and response operations use TAG=0x67. OpCode identifies the operation. (2026-04-21)

1\) bit7 of BitMaskByte1 in the heartbeat response indicates whether forced SD card formatting is supported.

<a id="section-228"></a>

### 3.53 Extended protocol header, TAG 0x69

```c
typedef struct {
    uint8_t OldTag; // OldTag = 0x69
    uint16_t ExtLength; // Length including ExtTag, HeadXorCrc, and the payload
    uint16_t ExtTag;
    uint8_t HeadXorCrc; // Extended header checksum, excluding this field itself
}app_ExtendedHead_t;
```

1\) The extended protocol supports commands with payloads longer than 255 bytes. See Protocol description near the top of this document. (2026.06.30)

2\) bit0=1 in the added heartbeat field BitMaskByte3 indicates support for the 0x69 extended protocol.

<a id="section-232"></a>

#### 3.53.1 Set SRT parameters, EXT TAG 0x01

This section uses the 0x69 / EXT TAG 0x01 extended frame. The app_srt_t VALUE is 430 bytes and EXT_LENGTH is 433. delay is in milliseconds, range 20 to 8000. The response uses EXT TAG 0x01 and set_srt_state_t (25 bytes; 0: success, 1: failure). Check BitMaskByte3.bit0 first.

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t enable; // SRT enabled: 0: disabled; 1: enabled
    uint16_t port_num; // Port range: 0~65535. Ports 12023, 52380, 52381, and 59973 are already occupied and must not be sent
    uint16_t delay; // SRT latency in ms, range 20 to 8000
    uint8_t mode; // Mode: 0: LISTEN; 1: CALLER
    char URL[60]; // URL used in CALLER mode
    char StreamId[256]; // Stream ID
    char Passphrase[80]; // Passphrase
    uint32_t EncryAesType; // Encryption type: SRT_AES_MODE_E_NONE = 0; SRT_AES_MODE_E_128 = 16
    // SRT_AES_MODE_E_192 = 24 SRT_AES_MODE_E_256 = 32
} app_srt_t;
```

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed. On failure, prompt the user that the port may be occupied and suggest trying another port
} set_srt_state_t;
```

<a id="section-235"></a>

#### 3.53.2 Get SRT parameters, EXT TAG 0x02

The extended query request requires only the 24-byte product_sn, with EXT_LENGTH=27. The response uses EXT TAG 0x02 and returns a 430-byte app_srt_t, with EXT_LENGTH=433. Do not interpret the 130-byte legacy response of standard-frame TAG 0x20 as this response format.

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
} app_get_t;
```

1\) The app sends app_get_t, containing only product_sn[24] with a VALUE length of 24 bytes. The device returns app_srt_t using EXT TAG=0x02, with a VALUE length of 430 bytes.

<a id="section-238"></a>

### 3.54 Network stream encoding parameters (Q03ZW New), TAG 0x6a

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t video_type; // Unused
    uint16_t devvideoheight; // Preview video height: 720, 1080, 2160
    uint8_t CodingMaxRate; // Maximum encoding bitrate: 2~24 Mbps
    uint8_t NetCodingTypeFormat; // Encoding format: 0: H.264; 1: H.265
    uint8_t videofps; // Actual frame rate; the current Q03ZW configuration uses 25 or 30
    uint16_t CodingMinRate; // Minimum encoding bitrate in Kbps, for example: 700 Kbps. A value of 0 selects a fixed bitrate determined by CodingMaxRate
    uint8_t Reseved[6];
} app_NetCodingParam_t;
```

1\) TAG=0x6a is added to configure network encoding parameters. The old command is TAG=0x12.

2\) CodingMaxRate corresponds to videoCodeRate in the old command.

3\) CodingMinRate sets the minimum dynamic bitrate. Set it to 0 to disable dynamic bitrate.

4\) bit1=1 of BitMaskByte3 in the TAG=0x16 heartbeat indicates support for TAG=0x6a.

5\) bit4 of BitMaskByte in the TAG=0x07 BLE IP response indicates support for extended network encoding parameters, TAG=0x6a.

<a id="section-245"></a>

### 3.55 Image mirror and flip (Q03ZW New), TAG 0x6c

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t SetOrGet; // 0: Get ability 1: Get Vaule 2: Set Value Mirror 3: Set Value Filp
    uint8_t RotateState; // SetOrGet: Set --------- bit0: 1 Mirror On; 0 Mirror Off
    // bit0: 1 Flip On; 0 Flip Off
} app_ImageRotateConf_t;
```

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t SetOrGet; // 0: capabilities; 1: state; 2: mirror setting result; 3: flip setting result
    uint8_t RotateState; // SetOrGet: Get ability ---------- bit0: 1 Support Mirror;
    // bit1: 1 Support Flip
    // SetOrGet: Get Vaule ---------- bit0: 1 Mirror On; 0 Mirror Off
    // bit1: 1 Flip On; 0 Flip Off
    // SetOrGet: Set Value ---------- 0: ok ; !0 fail
} app_ImageRotateResp_t;
```

1\) app_ImageRotateConf_t is the control command sent by the app.

SetOrGet=0: query device mirror and flip capabilities. bit0=1: mirror supported; bit1=1: flip supported.

SetOrGet=1: query the current mirror and flip status. bit0 represents mirror; bit1 represents flip.

SetOrGet=2: control mirroring. RotateState=1: enable; RotateState=0: disable.

SetOrGet=3: control flipping. RotateState=1: enable; RotateState=0: disable.

2\) app_ImageRotateResp_t is the device response to the app.

SetOrGet=0: RotateState returns mirror and flip capabilities. Repeated queries are unnecessary because these capabilities do not change dynamically.

SetOrGet=1: RotateState returns the current status. bit0 represents mirror; bit1 represents flip.

SetOrGet=2: RotateState returns the mirror setting result. 0: success; nonzero: failure.

SetOrGet=3: RotateState returns the flip setting result. 0: success; nonzero: failure.

3\) bit3=1 of BitMaskByte3 in the TAG=0x16 heartbeat indicates support for TAG=0x6c.

4\) Display mirror and flip controls according to the capabilities returned with SetOrGet=0. The current CA returns RotateState=0x03, indicating support for both mirror and flip; the old mirror-only comment does not apply.

<a id="section-260"></a>

### 3.56 Automatic device reboot notification (Q03ZW New), TAG 0x6d

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t SetOrGet; // 1: Device To APP(Notify)
    // 2: App To Device(Response)
    uint8_t RebootCause; // 1: VideoFps
} app_DeviceReboot_t;
```

1\) For a device-initiated reboot notification, SetOrGet=1 indicates a device-to-app message. RebootCause=1 indicates a reboot caused by a frame rate change.

2\) The app must respond to the device with SetOrGet=2 and the same RebootCause as the received message.

3\) bit4=1 of BitMaskByte3 in the TAG=0x16 heartbeat indicates support for TAG=0x6d.

<a id="section-265"></a>

### 3.57 Lens self-check (Q03ZW New), TAG 0x6e

```c
typedef enum tagLENS_SELF_CHECK_E
{
    LENS_SELF_CHECK_EXEC_OK, // Execution ok
    LENS_SELF_CHECK_INIT_FAIL, // initialization failure
    LENS_SELF_CHECK_RUNNING, // running
    LENS_SELF_CHECK_EXEC_FAIL, // Execution failed
    LENS_SELF_CHECK_NOT_SUPPORT, // Command not supported
}LENS_SELF_CHECK_E;
```

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t SetOrGet; // 1: App To Device
    uint8_t Status; // Lens SelfCheck Status: LENS_SELF_CHECK_E
} app_LensSelfCheck_t;
#pragma pack()
```

1\) Both app-to-device commands and device-to-app responses use app_LensSelfCheck_t. (2026.09.22)

2\) For an app command, SetOrGet=1 and Status may be set to 0.

3\) For a device response, SetOrGet=1. See LENS_SELF_CHECK_E for status details.

4\) bit6=1 of BitMaskByte3 in the TAG=0x16 heartbeat indicates support for TAG=0x6e.

<a id="section-272"></a>

## 4 TCP video and audio stream transport

After adding a device, the app retrieves preview video over TCP using standard RTSP. URL format: rtsp://ip/ch1.

<a id="camera-connection"></a>

## 5 Camera Discovery and Connection

Recommended sequence: discover the camera over Bluetooth → read its IP address and Wi-Fi information → repeat Bluetooth network setup if necessary → establish TCP control and heartbeat connections → send TAG 0x6a to configure encoding → send TAG 0x14 with pushstream=1 to start encoding → start RTSP live preview. The following procedure assumes that the phone and camera use the same Wi-Fi network.

<a id="camera-discovery"></a>

### 5.1 Bluetooth Discovery and Device Identification

1. Enable Bluetooth, obtain the scan and connection permissions required by the phone's operating system, and scan for nearby BLE devices.
2. Parse the advertisement's Manufacturer Specific Data and initially filter devices by manufacturer ID `0x005D`. The manufacturer data contains the camera's SN string, for example `CPS202302281025`. In the raw advertising field, the manufacturer ID is encoded as the two bytes `5D 00`, followed by the SN. If the phone's Bluetooth API provides the manufacturer ID separately, read the SN directly from the corresponding data value.
3. Use the advertised Local Name to display the device name and the SN to distinguish devices. Names can be changed and are not unique identifiers; the `CPS` prefix alone does not identify the target camera.
4. After the user selects a device, establish a BLE connection and discover its GATT services. Confirm that the network setup service and characteristics listed below are present. Then read `product_sn` from the IP characteristic and verify that it matches the selected device's advertised SN. Use that same SN in subsequent commands.

| Purpose | UUID | Operation |
|---|---|---|
| Camera Wi-Fi setup service | 1B7E8251-2877-41C3-B46E-CF057C562023 | Discover the service after connection |
| AP/STA network setup characteristic AP_STA_UUID | ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356 | Write network setup commands; read the network-mode response |
| IP and network information characteristic DEV_IP_V2_UUID | 90753043-6E40-4590-AFF6-5B48F6412E2F | Read the TAG 0x07 response frame |

Parse the advertised manufacturer data during discovery, then discover the services after connecting. The service UUID does not have to appear in the advertisement for the camera to be discovered. The manufacturer ID is an initial filter, GATT services and characteristics confirm the interface, and the SN identifies the selected device.

<a id="camera-network"></a>

### 5.2 Reading the IP Address and Bluetooth Network Setup

Perform a GATT read on `DEV_IP_V2_UUID` to receive a complete TAG 0x07 protocol frame with VALUE structured as `dev_ipV2_t`. Validate the header, length, checksum, and trailer, then parse `product_sn`, `wlan_ip`, `wlan_state`, `wifi_ssid` and `wifi_bssid`. For the data format, see [2.6 Device IP Address Response](#section-036).

When the camera is in STA mode (`wlan_state=0x01`), returns a valid IP address, and reports Wi-Fi information matching the phone's current network, use that IP address to establish the TCP connections. Use the SSID to check the target network and the BSSID when the specific access point must be identified. Even with a matching SSID, verify network reachability through an actual TCP connection.

If no valid IP address is available, or the camera's Wi-Fi information does not match the phone's current Wi-Fi network, repeat Bluetooth network setup:

1. Write to `AP_STA_UUID` using TAG 0x06 with VALUE structured as `app_set_dev_wifi_stamodeV2_t`. Fill in the target camera SN, the phone's current Wi-Fi SSID and password, and the required network parameters. Set `workstatus=0x01`, `distribution_network_sign=0`; for DHCP, set `ip_state=0`. Field definitions are provided in [2.3 STA Network Setup Command](#section-025).
2. Wait for the device to switch networks, then read the IP characteristic again. Continue waiting while the network is switching (`wlan_state=0x03`) or the IP address is not ready. If an error or connection timeout occurs, check the network setup parameters.
3. You can read `AP_STA_UUID` for a TAG 0x04 response confirming STA mode. Determine whether a usable IP address is available from the subsequent TAG 0x07 response. Verify the SN, IP address, and Wi-Fi information before establishing the TCP connections.

<a id="camera-tcp"></a>

### 5.3 Establishing TCP Control and Heartbeat Connections

After obtaining the camera IP address, the app should initiate and maintain two TCP connections to the same camera:

| Connection | Camera port | Purpose |
|---|---|---|
| Control connection | 19017 | Send control commands, including TAG 0x6a and TAG 0x14, and receive the corresponding status responses. |
| Heartbeat connection | 19015 | Receive device TAG 0x16 heartbeats, normally once per second, to update device status. |

The app initiates both connections to the camera's listening ports. Send TAG 0x14 over the control connection on 19017; receive device heartbeats on 19015. Parse complete protocol frames from the TCP byte stream, handling coalesced and fragmented frames. Verify that heartbeats and status responses carry the target device SN. Heartbeat length may vary by firmware version but is fixed for a given version.

<a id="camera-encoding"></a>

### 5.4 Setting Encoding Parameters and Starting Encoding

1. Send TAG 0x6a over the control connection on 19017, with VALUE structured as `app_NetCodingParam_t`, specifying the target SN, preview resolution, codec, frame rate, and bitrate. `NetCodingTypeFormat` is 0 for H.264 and 1 for H.265; `videofps` carries the actual frame rate, 25 or 30; `CodingMaxRate` is in Mbps, and `CodingMinRate` is in Kbps; 0 disables dynamic bitrate. Set reserved fields to 0. For the complete definition, see [3.54 Network Encoding Parameters (TAG 0x6a)](#section-238).
2. Next, send TAG 0x14 over the same control connection, with VALUE structured as `app_resp_heartbeat_t`. Fill in the target `product_sn` and set `pushstream=1` to request encoding and preview streaming. The field to set to 1 is `pushstream`. For the data format, see [3.5 App Heartbeat Reply (TAG 0x14)](#section-062).
3. During preview, maintain both connections and reply with TAG 0x14 at the heartbeat interval, keeping `pushstream=1`. Receive heartbeats on 19015 and send replies on 19017.

<a id="camera-rtsp"></a>

### 5.5 RTSP Live Preview

After configuring and starting encoding, construct the RTSP URL using the camera IP address:

`rtsp://<camera-IP>/ch1`

Use a player or decoder that supports the selected codec, establish an RTSP session, and select TCP transport for audio and video. RTSP uses a separate connection; keep the control connection on 19017 and heartbeat connection on 19015 active. If the IP address or Wi-Fi network changes during preview, read the network information again, reestablish the TCP connections, and resume using the sequence TAG 0x6a → TAG 0x14 (pushstream=1) → RTSP.

<a id="network-transmission"></a>

## 6 SRT and RTMP Network Transmission

This chapter provides quick access to SRT and RTMP configuration, readback, and status queries. Structure definitions, fields, and frame formats are linked to Chapter 3. Before using these interfaces, follow [Chapter 5](#camera-connection) to establish the camera's network connection. Send all control commands over TCP 19017 and include the target camera SN.

<a id="network-command-index"></a>

### 6.1 Command Quick Reference

| Function | Command | Data format | Chapter 3 reference |
|---|---|---|---|
| Configure / enable / disable SRT | TAG 0x69 / EXT TAG 0x01 | `app_srt_t`; extended frame | [3.53.1 Set SRT Parameters](#section-232) |
| Read SRT configuration | TAG 0x69 / EXT TAG 0x02 | Request: `app_get_t`; response: `app_srt_t` | [3.53.2 Get SRT Parameters](#section-235) |
| Configure / start / stop RTMP streaming | TAG 0x36 | `app_set_rtmp_ext_t`; standard frame with extended payload format | [3.31 Configure RTMP Streaming](#section-161) |
| Read RTMP configuration | TAG 0x37 | Extended configurations are returned as `app_get_rtmp_ext_t` fragments | [3.32 Get RTMP Streaming Information](#section-167) |
| Query RTMP connection status | TAG 0x5c | `app_set_rtmp_state_t` / `app_get_rtmp_state_t` | [3.43 RTMP Connection Status Query](#section-191) |

SRT uses the TAG 0x69 extended frame, with EXT TAG selecting the operation. RTMP's extended payload format still uses standard-frame TAG 0x36 and TAG 0x37, with VALUE containing the extended structure. These are different uses of the term extended; construct each frame according to its referenced section.

<a id="srt-network-transmission"></a>

### 6.2 SRT Configuration and Readback

Use [3.53.1](#section-232) (TAG 0x69 / EXT TAG 0x01) to configure SRT, including `enable`, `mode`, port, latency, destination address, Stream ID, password, and AES encryption type. Listener and Caller share the same command and are selected by `mode`:

| Mode | Field value | Connection behavior |
|---|---|---|
| Listener | `mode=0` | The camera listens on the configured port and waits for the receiver to connect. |
| Caller | `mode=1` | The camera initiates a connection to the configured destination address and port. |

1. Read the configuration: send [TAG 0x69 / EXT TAG 0x02](#section-235) with only `product_sn[24]`; the device returns the complete SRT configuration.
2. Start transmission: fill in the complete configuration, set `enable=1`, and send EXT TAG 0x01. `delay` is in ms, range 20 to 8000; fill in the other fields as defined in Chapter 3.
3. Check the result: parse the setting response with the same EXT TAG 0x01. `set_state=0` indicates success; 1 indicates failure. Send EXT TAG 0x02 to read back the configuration if required.
4. Stop transmission: retain the required configuration, set `enable=0`, and send EXT TAG 0x01 again.

The setting response reports the parameter-setting result; the read command returns the configuration. Confirm an established SRT transmission connection using the receiver's connection and stream reception status. TAG 0x5c queries RTMP status.

<a id="rtmp-network-transmission"></a>

### 6.3 RTMP Streaming and Connection Status

Use [3.31](#section-161) (TAG 0x36) and `app_set_rtmp_ext_t` to configure the streaming URL, authentication, streaming switch, and startup option. Each fragment has a VALUE length of 246 bytes. `enable=1` enables streaming; 0 disables it. `PowerOnPushEn=1` enables streaming at startup; 0 disables streaming at startup.

1. Configure and start streaming: fill in the target SN, a valid streaming URL, and authentication information. Set `enable=1`, configure `PowerOnPushEn` as required, and send TAG 0x36.
2. Send URL fragments: each fragment carries up to 128 URL bytes. Start with `url_offset=0` and increase the offset for subsequent fragments. Keep `url_size` and the control fields consistent throughout the configuration. Wait for the current fragment's setting response before sending the next fragment. The complete URL supports up to 511 content bytes. See [3.31](#section-161).
3. Read the configuration: send [TAG 0x37](#section-167) and use `url_size`, `url_offset` to reassemble the extended configuration URL and check the address, streaming switch, and startup option.
4. Confirm the connection: send [TAG 0x5c](#section-191) and read `ConnectState`; 2 indicates a successful connection. Interpret other values according to Section 3.43. The device does not push this status automatically; querying once per second is recommended.
5. Stop streaming: send TAG 0x36 using the same extended payload format, set `enable=0`, and set the startup streaming option as required.

A successful TAG 0x36 setting response and a successful RTMP server connection are separate steps. Use TAG 0x5c to check the server connection and TAG 0x37 to read the saved streaming configuration.

[Back to top](#top) · [CC BY 4.0](LICENSE)
