<a id="top"></a>

# Zoomix Q03ZW — Third-party device integration guide

[Web edition · Search & print](https://captainm0xff-tech.github.io/Q03ZW/integration-en.html) · [简体中文](INTEGRATION.md) · [Protocol reference](EN.md)

**Q03ZW · Protocol V1.0**　For devices that configure a camera, control its settings and receive video directly.

[First connection](#a1) · [LAN control](#a2) · [Encoding](#a3) · [Encrypted SRT](#a4) · [Services and ports](#a5) · [Status and controls](#b1)

**[Open the protocol and packet reference](EN.md#overview)** This guide covers requirements A1–B6. Check the capability flags on the target firmware before using optional commands. Items marked for verification depend on the camera model and firmware build.

<a id="start"></a>

## Integration sequence

1. Discover the camera over BLE, confirm its serial number and obtain its IP address. Change the Wi-Fi configuration only if needed.
2. Open both TCP connections. Check the serial number, version and feature flags in the device heartbeat.
3. Set network encoding parameters. Start RTSP for local preview or configure SRT separately for encrypted delivery.
4. Verify decoded video and audio at the receiver. Check the result after a reconnect and a power cycle.

**Before selecting a camera**　V1.0 provides local control and encrypted streaming. Confirm any requirement for exclusive control, disabling all other network services or a fixed one-second keyframe interval separately.

<a id="required"></a>

## A · Required features

<a id="a1"></a>

### A1 · BLE discovery, pairing and Wi-Fi setup

**Identify the camera.** Filter BLE Manufacturer Specific Data by company ID `0x005D`. The raw bytes start with `5D 00`, followed by the serial number (SN). If the platform supplies the company ID separately, read the SN directly from its data. Names can change and the company ID is only an initial filter. After connecting, check the service UUID and match `product_sn` in `0x07`. Read `acDeviceModelOuter` with [0x56](EN.md#section-187) over the network. The advertisement has no dedicated full model field.

| GATT item | UUID | Operation |
|---|---|---|
| Wi-Fi setup service | `1B7E8251-2877-41C3-B46E-CF057C562023` | Discover after connecting |
| AP / STA configuration | `ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356` | Write 0x01 or 0x06, read 0x03 or 0x04 |
| Network information V2 | `90753043-6E40-4590-AFF6-5B48F6412E2F` | Read 0x07 |

**Framing and pairing.** The [standard frame](EN.md#frames) is `55 AA | TAG | LENGTH | VALUE | XOR | F0`. TAG and LENGTH each occupy one byte. LENGTH counts VALUE bytes. XOR the bytes of TAG, LENGTH and VALUE. Pack payloads on one-byte boundaries and encode multibyte integers in little-endian order. The V2 STA frame is 252 bytes. Verify that the BLE stack can deliver the complete frame. The public protocol does not specify mandatory pairing, bonding, passkeys or encrypted characteristic permissions. Confirm BLE security requirements on the target build before sending credentials.

**Join or change Wi-Fi**

1. Scan on the controller or use a known SSID. V1.0 has no command for requesting a list of nearby networks from the camera.
2. Read [0x07](EN.md#section-036). If the SN and network match and the IP is valid, try connecting first. Use [0x06](EN.md#section-025) to provision devices that expose the V2 characteristic above.
3. Fill the complete structure, including `product_sn[24]`, `wifi_ssid[33]`, `wifi_password[64]`, `wifi_bssid[18]`, country and video settings. Set `workstatus=1`, `distribution_network_sign=0` and `ip_state=0` for DHCP. Brackets indicate field capacity in bytes.
4. Read `0x04` to check STA mode. Read `0x07` again, wait for a valid `wlan_ip`, check the SSID and, if needed, the BSSID. Verify TCP connectivity. Wait during transitions and avoid repeated writes.

| wlan_state | Meaning and next step |
|---|---|
| 0x00 | Wi-Fi error. Wrong credentials, an unreachable access point and a DHCP timeout do not have separate documented codes. |
| 0x01 | STA mode. Check the IP address and connectivity. |
| 0x02 | AP mode. The controller can join the camera hotspot. |
| 0x03 | Switching modes. Read again later. |

To switch networks, send `0x06` with the new settings. To return to the camera hotspot, write [0x01](EN.md#section-015) with `workstatus=2` and use `frequency_mode=0` for 2.4 GHz or `1` for 5 GHz. Check `0x03` and `0x07`. No factory reset is needed. The protocol defines no separate command for a dedicated setup mode.

<a id="a2"></a>

### A2 · Local control API and authentication

The controller connects directly to the Q03ZW using a [binary TCP protocol](EN.md#section-045). V1.0 defines no HTTP or WebSocket control endpoints.

| Camera port | Direction and timing |
|---|---|
| TCP 19017 | The controller sends commands and firmware and receives acknowledgments. During normal operation send 0x14 every second. The camera disconnects after more than 10 seconds without a heartbeat. |
| TCP 19015 | The controller receives the 0x16 device heartbeat, normally once per second. |

The client opens both connections. Use frame lengths to handle partial and combined TCP reads. Parse the heartbeat according to the firmware version. Check the SN and frame checksum. Neither authenticates the controller. The published protocol specifies no API key, token, TLS or challenge-response procedure. See [B4](#b4) for access restrictions.

<a id="a3"></a>

### A3 · Video encoding, latency and audio

BLE setup commands `0x01` and `0x06` can carry basic resolution, bitrate and frame rate settings. Once connected, read `0x16`. If `BitMaskByte3.bit1=1`, use [0x6A](EN.md#section-238) for network video. The earlier [0x12](EN.md#section-058) has fewer fields.

| Parameter | Field and values |
|---|---|
| Codec | `NetCodingTypeFormat` selects 0 for H.264 or 1 for H.265 |
| Resolution | `devvideoheight` accepts 720, 1080 or 2160 |
| Frame rate | Set `videofps` to 25 or 30 fps |
| Maximum bitrate | `CodingMaxRate` accepts 2–24 Mbps |
| Fixed or dynamic bitrate | `CodingMinRate=0` selects a fixed rate at the maximum. A positive value sets the dynamic minimum in kbps. |

The following fields request H.264 at 1080p30 and a fixed 8 Mbps. Include the SN in the full 38-byte payload and zero unused fields.

```text
TAG                  = 0x6A
devvideoheight       = 1080
NetCodingTypeFormat  = 0
videofps             = 30
CodingMaxRate        = 8
CodingMinRate        = 0
```

**Latency and bitrate.** Verify supported combinations, CBR/VBR behavior and end-to-end latency on the chosen output. V1.0 has no independent controls for GOP length, a one-second keyframe interval, B-frames or a low-latency encoder mode. [SRT latency](#a4) applies to transport.

**Audio.** [0x13](EN.md#section-060) adjusts volume and noise reduction. Set `audiomute=1` to mute or `0` to unmute. No separate command removes the audio track or sets its encoding bitrate.

**Preview.** Follow the [startup sequence](EN.md#camera-encoding). Send `0x6A`, then keep sending `0x14` with `pushstream=1`. Play `rtsp://<camera-IP>/ch1` over TCP. Reopen both control connections and the preview session after an IP change.

<a id="a4"></a>

### A4 · SRT control, encryption and viewer count

Check `BitMaskByte3.bit0` for extended frames, `BitMaskByte2.bit2` for SRT and `BitMaskByte2.bit3` for Caller in `0x16`. In the [0x69 extended frame](EN.md#extended-frame), encode EXT_LENGTH and EXT_TAG in big-endian order. Payload integers remain little-endian.

1. Read settings with [EXT_TAG 0x0002](EN.md#section-235). Send only the 24-byte SN as the payload.
2. Edit the required fields and write the full `app_srt_t` using [EXT_TAG 0x0001](EN.md#section-232). VALUE is 430 bytes and EXT_LENGTH is 433.
3. Check `set_state` for 0 on success or 1 on failure. Read the settings back and verify decoding on the receiver. To stop, preserve the other settings and write `enable=0`.

| Field | Use |
|---|---|
| `enable` | 1 on, 0 off |
| `mode` | 0 Listener waits for an incoming connection. 1 Caller connects to the destination in `URL[60]`. |
| `port_num` | Choose an available nonzero UDP port. Exclude the occupied ports in [A5](#a5). |
| `delay` | 20–8000 ms |
| `StreamId[256]` | Stream identifier agreed with the receiver |
| `EncryAesType` | 0 disables encryption, 16 selects AES-128, 24 AES-192 and 32 AES-256 |
| `Passphrase[80]` | The controller can generate the passphrase. Configure the same value on both endpoints. |

**Example configuration.** Start with Listener, UDP 9000, 120 ms and AES-256. Generate a unique 24-character passphrase per camera with a secure random generator using ASCII letters and digits. Keep it out of logs and displays.

The [upstream SRT library](https://github.com/Haivision/srt/blob/master/docs/API/API-socket-options.md#srto_passphrase) specifies 10–80 characters for encryption. The Q03ZW field holds 80 bytes. To leave room for a string terminator and match the reference client, use 10–79 single-byte ASCII letters and digits. Verify the full character set and boundary lengths on the target firmware.

**Simultaneous viewers.** The protocol specifies no maximum number of receivers. Plan for one receiver with downstream distribution if needed. Test concurrent direct connections on the target device before relying on them.

<a id="a5"></a>

### A5 · Network services, ports and shutdown

| Service | Documented network use | Control |
|---|---|---|
| Control and status | TCP 19017 and 19015 accept incoming connections | See [A2](#a2) |
| RTSP | TCP 554 by default for local audio and video preview | `pushstream=0` in `0x14` indicates that the client has stopped requesting video |
| SRT | Listener accepts traffic on the configured UDP port. Caller initiates an outbound connection. | Set `enable=0` in [0x69 / 0x0001](EN.md#srt-network-transmission). |
| RTMP / RTMPS | Outbound stream to the configured URL | Set `enable=0` in [0x36](EN.md#section-161). Also set `PowerOnPushEn=0` in the extended format. Read back with `0x37`. |
| NDI | Depends on licensing and firmware. Confirm port assignments separately. | Set `enable=0` in [0x51](EN.md#section-181). Read back with `0x50`. |

**RTSP access.** [TCP 554](https://www.rfc-editor.org/rfc/rfc2326#section-3.2) serves [live preview](EN.md#camera-rtsp). Stopping preview does not prove the listener has closed. Some builds report an authentication capability. Confirm the bit mapping for the target firmware. V1.0 does not document a complete procedure to disable the listener, set a password or enforce authentication.

**Inventory scope.** The table covers documented traffic. Do not assign ports `12023`, `52380`, `52381` or `59973` to SRT. An occupied port number alone does not establish external reachability. Confirm the full listener inventory, NDI ports, background connections and cloud controls for the target build. V1.0 provides no single command to disable all outbound traffic.

<a id="a6"></a>

### A6 · Persistence after restart, battery depletion and updates

The protocol describes saved Wi-Fi mode, saved network settings via [0x66](EN.md#section-221) and RTMP settings readback via [0x37](EN.md#section-167). AP mode skips 0x66 writes. SRT supports readback. Persistence of image and encoding settings depends on firmware.

Retention of every setting across a restart, complete battery depletion and a firmware update is unconfirmed. Test each event separately. Keep the desired configuration on the controller, check actual values after reconnecting and reapply only writable settings that differ. Reopen TCP and preview sessions.

<a id="a7"></a>

### A7 · Discovering multiple cameras

Keep a separate record for each SN. Discover the SN over BLE, read the IP address and `DevVersion` using `0x07`, then query [0x56](EN.md#section-187) for model, wired and wireless IP and MAC addresses. Confirm the SN and firmware version in `0x16`. Rediscover after address changes to avoid selecting the wrong device by name or stale IP.

V1.0 defines no dedicated mDNS service advertising model, SN and version. LAN-only controllers need a separate address inventory and should check the device identity on connection.

<a id="important"></a>

## B · Important controls and operations

<a id="b1"></a>

### B1 · Battery, network and video status

| Item | How to read it |
|---|---|
| Battery and charging | In [0x16](EN.md#section-064), `batterycapacity` reports 0–100% and `chargingstate=1` indicates charging |
| Firmware version | `version[16]` |
| Preview encoding | `devvideoheight`, `NetCodingType`, `fps` and `videoCodeRate`. Measure actual throughput at the receiver. |
| Lens and recording | `afstate`, `ZoomPos`, `FocusPos`, `sd_state` and `sdRecordTime` |
| RTMP | Read `rtmp_stat` or query [0x5C](EN.md#section-191). A response of `ConnectState=2` means connected. |

V1.0 does not document queries for temperature, Wi-Fi RSSI, live SRT connection state or receiver count. BLE signal strength cannot substitute for Wi-Fi RSSI.

<a id="b2"></a>

### B2 · Lens, exposure and automatic features

| Function | Commands and details |
|---|---|
| Zoom and focus | [0x10](EN.md#section-050) controls zoom, autofocus and manual focus. [0x5F](EN.md#section-194) controls area focus. |
| Absolute positions and zoom ratio | Query the ranges before setting a position via [0x62](EN.md#section-203). [0x57](EN.md#section-189) returns the ratio including digital zoom. |
| Exposure | Set with [0x2D](EN.md#section-138) and read with [0x64](EN.md#section-212). Manual mode requires `BitMaskByte1.bit4=1`. Use `mode=3` with shutter codes 6–21 and gain codes 0–14. |
| White balance | Set with [0x30](EN.md#section-147) and read with 0x31 |
| Anti-flicker | Set with [0x23](EN.md#section-110) and read with 0x24. For `freq_mode` use 0 for off, 1 for 50 Hz or 2 for 60 Hz. |
| Picture | [0x11](EN.md#section-053) adjusts brightness, contrast, hue, saturation and sharpness. Use 0x2A for WDR and 0x2B for backlight compensation. |

The gesture field `gesture_alg_status` is reserved. V1.0 does not document working commands to disable auto framing, gesture control and voice control. Check which of these features exist and their default states on the target build.

<a id="b3"></a>

### B3 · USB-C power and power management

Continuous USB-C operation depends on model, power supply and load. Verify sustained operation on the intended hardware. V1.0 does not specify controls to disable auto-sleep, request a restart, enter standby or wake remotely. The device uses `0x6D` to notify clients of an automatic restart.

When the heartbeat reports `BitMaskByte2.bit7=1`, use [0x18](EN.md#section-093) for remote power-off. **For power-off only, keep `set_default=0` and set `power_off=1`.** Setting `set_default=1` in the same command requests a factory reset.

<a id="b4"></a>

### B4 · Restricting changes to one controller

V1.0 specifies no exclusive binding mechanism covering BLE setup, LAN commands, the app and firmware installation. SRT encryption protects media in transit. To restrict changes to one authorized controller, verify authentication and authorization at every control entry point.

An isolated Wi-Fi network or a VLAN with access controls can limit LAN access. BLE permissions require separate controls.

<a id="b5"></a>

### B5 · Firmware installation from a third-party controller

The controller can transfer compatible official firmware over TCP 19017. Send [0x17](EN.md#section-089) with the SN, `image_md5[33]` and `image_len`, immediately followed by the specified number of raw firmware bytes without additional framing. Do not insert heartbeats or other commands during the transfer.

The `update_state` response gives 0 for success, 1 for failure or 2 for a checksum mismatch. Verify the version with `0x16` after reconnecting. MD5 checks transfer integrity. Obtain firmware through a trusted channel. The [protocol changelog](CHANGELOG.md) covers documentation only. Confirm firmware release notes, distribution and any option to disable automatic updates separately.

<a id="b6"></a>

### B6 · USB-C Ethernet adapters

[0x2F](EN.md#section-145) selects USB mode. Value 0 selects UVC Device and 1 selects Host (labeled PoE in the protocol). Query wired interface information with `0x56` and use [0x66](EN.md#section-221) to read or configure DHCP and static addressing.

Wired configuration prefers `eth1` and then `usb0`. The protocol lists no certified USB-C adapters or chipsets. Confirm simultaneous charging with the intended adapter.

[Back to top](#top) · [Protocol reference](EN.md#overview) · [简体中文](https://captainm0xff-tech.github.io/Q03ZW/integration.html)
