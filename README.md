<a id="top"></a>

# Q03ZW 设备通信协议

[网页版 · 搜索与打印](https://captainm0xff-tech.github.io/Q03ZW/)　·　[English](EN.md)　·　[更新记录](CHANGELOG.md)

**V1.0**　·　2026.11.24　·　BLE / TCP / RTSP / SRT / RTMP

[连接相机](#camera-connection) · [帧格式](#frames) · [载荷长度](#payload-lengths) · [蓝牙](#section-008) · [TCP 控制](#section-045) · [网络推流](#network-transmission)

**[第三方设备集成技术说明 ↗](https://captainm0xff-tech.github.io/Q03ZW/integration.html)**　按 A1–B6 查阅配网、控制、加密推流与兼容性。[English](https://captainm0xff-tech.github.io/Q03ZW/integration-en.html) · [在 GitHub 阅读](INTEGRATION.md)

<a id="overview"></a>

## 协议概览

| 章节 | 内容 | 用途 |
|---|---|---|
| 1 | 标准帧与扩展帧 | 组帧与校验 |
| 2 | 蓝牙控制及状态指令 | 发现附近设备、配网、查询网络状态 |
| 3 | TCP 控制协议 | 控制设备、维护心跳、设置图像和音频参数 |
| 4 | TCP 音视频传输 | 局域网音视频传输 |
| 5 | 相机发现与连接 | 从蓝牙扫描、IP 回读、配网到 TCP 连接和 RTSP 预览 |
| 6 | SRT 与 RTMP 网络传输 | 配置推流、回读参数和查询连接状态 |

<a id="version"></a>

## 协议版本

| 序号 | 版本 | 说明 |
|---|---|---|
| 1 | V1.0 (2026.11.24) | 初版 |

<a id="frames"></a>

## 通用帧格式

以下两张表按实际发送顺序排列字段，可据此逐字节组帧、计算校验值。

<a id="standard-frame"></a>

### 标准帧

| 帧头 | TAG | LENGTH | VALUE | 校验 | 帧尾 |
|---|---|---|---|---|---|
| 0x55AA | uint8_t | uint8_t | uint8_t * | TAG、LENGTH、VALUE 逐字节异或，不含帧头和帧尾 | 0xF0 |

<a id="extended-frame"></a>

### 扩展帧

| 帧头 | TAG | EXT_LENGTH | EXT_TAG | HEAD CRC | VALUE | 校验 | 帧尾 |
|---|---|---|---|---|---|---|---|
| 0x55AA | 0x69 | uint16_t，高字节在前 | uint16_t，高字节在前 | 从 TAG 到 EXT_TAG 逐字节异或 | uint8_t * | 除帧头、帧尾和本校验字节外，全部数据逐字节异或 | 0xF0 |

EXT_LENGTH 等于 EXT_TAG、HEAD CRC 和 VALUE 的总字节数。扩展帧允许 VALUE 超过 255 字节。

VALUE 内的多字节数据采用小端序。

<a id="payload-lengths"></a>

### 关键载荷长度

标准帧总长为 VALUE 长度 + 6，扩展帧总长为 VALUE 长度 + 10，EXT_LENGTH 为 VALUE 长度 + 3。扩展头的长度与命令字采用大端序，VALUE 中多字节整数采用小端序。

| 接口 | 结构或载荷 | VALUE 字节数 |
|---|---|---|
| 0x10 | app_control_lens_t | 30 |
| 0x11 | app_control_image_t | 29 |
| 0x12 | app_control_state_t | 30 |
| 0x1a | app_set_time_t | 39 |
| 0x21 / 0x22 | app_set_hdmi_t | 26 |
| 0x30 / 0x31 | app_set_wb_t | 34 |
| 0x36 / 0x37 旧版 | app_set_rtmp_t | 234 |
| 0x36 / 0x37 扩展版 | app_set_rtmp_ext_t | 246 |
| 0x65 请求 | app_set_Pre_t | 26 |
| 0x65 响应 | app_get_pre_t | 30 |
| 0x66 | app_set_networke_t | 75 |
| 0x6a | app_NetCodingParam_t | 38 |
| 0x6c | app_ImageRotateConf_t | 26 |
| EXT 0x01 / 0x02 响应 | app_srt_t | 430 |
| 0x16 本文定义的字段 | dev_send_heartbeat_t | 150 |
| EXT 0x02 请求 | product_sn[24] | 24 |
| BLE 0x01 | app_set_dev_wifi_apmode_t | 34 |
| BLE 0x06 | app_set_dev_wifi_stamodeV2_t | 246 |
| BLE 0x03 | dev_apmode_ok_t | 76 |
| BLE 0x04 | dev_stamode_ok_t | 26 |
| BLE 0x07 | dev_ipV2_t | 246 |

<a id="section-000"></a>

## 1 协议说明

命令帧的主要字段如下。

TAG 标识命令。

LENGTH 表示 VALUE 的字节数，占 8 位，最大为 255。

DATA 的定义见各命令。

载荷大于 255 字节时使用扩展协议。

EXT_LENGTH 为 EXT_TAG、HEAD CRC 和 VALUE 的总长度。

EXT_TAG 指定命令，VALUE 携带相应载荷。

<a id="section-008"></a>

## 2 蓝牙控制与状态指令（BLE）

App 通过 BLE 发现和控制附近的 CPS 设备。载荷通常以设备序列号开头。

```c
#define AP_STA_UUID "ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356"
#define DEV_IP_V2_UUID "90753043-6E40-4590-AFF6-5B48F6412E2F"
```

主要使用以下两个蓝牙特征。

1）向 AP_STA_UUID 写入 TAG 0x01 或 0x06 配置 AP 或 STA 模式。读取时设备返回 0x03 或 0x04。

2）读取 DEV_IP_V2_UUID 时，设备返回 TAG 0x07。

<a id="section-015"></a>

### 2.1 配置 AP 模式（TAG 0x01）

<a id="section-016"></a>

#### 2.1.1 载荷说明

TAG 0x01 将已连接的设备配置为 AP 模式，使用 app_set_dev_wifi_apmode_t。

<a id="section-018"></a>

#### 2.1.2 VALUE 结构定义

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

蓝牙扫描响应的 Device Name 及广播包中都包含 product_sn。

请检查 product_sn 和 workstatus。任一错误都会使设备直接返回且不发通知，联调时应验证这一行为。

1）切换模式期间设备忽略新命令且不通知。

2）请求模式与当前模式相同时，设备直接返回、不执行操作，0x07 状态不变。

3）请求模式不同时，0x07 的 wlan_state 先变为 0x03。成功后变为 0x02，失败为 0。设备保存最后请求的模式，下次启动时按该模式配网。

<a id="section-025"></a>

### 2.3 配置 STA 模式（TAG 0x06）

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

注意事项

1）旧版 STA 命令 0x02 的 SSID 和密码长度有限。新版 0x06 扩展了两者长度。

2）0x06 必须与新版 BLE 特征 90753043-6E40-4590-AFF6-5B48F6412E2F 配合使用。支持该特征即支持扩展长度（20260626）。

<a id="section-030"></a>

### 2.4 AP 配置响应（TAG 0x03）

TAG 为 0x03，可用 sizeof 计算下列结构的载荷长度。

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

### 2.5 STA 配置响应（TAG 0x04）

TAG 为 0x04，可用 sizeof 计算下列结构的载荷长度。

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t workstatus; // 0x01: station mode; 0x02: AP mode; other values currently have no defined meaning
    uint8_t reserved; // Reserved field
} dev_stamode_ok_t;
```

<a id="section-036"></a>

### 2.6 设备 IP 地址响应（TAG 0x07）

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

注意事项

1）旧版 IP 查询命令 0x05 的 SSID 和密码长度有限。0x07 支持扩展长度。

2）0x07 必须与新版 BLE 特征 90753043-6E40-4590-AFF6-5B48F6412E2F 配合使用。支持该特征即支持扩展长度（20260626）。

3）BitMaskByte 的能力位含义如下。

bit4 表示支持扩展网络编码参数 0x6a。

bit5 表示支持 RTMP H.265。

<a id="section-045"></a>

## 3 TCP 控制协议

协议结构按 1 字节对齐（#pragma pack(1)），禁止直接发送编译器默认对齐的结构。参见[载荷长度表](#payload-lengths)。心跳如有本文未定义的尾部字段，按 LENGTH 跳过。

```c
typedef signed char sint8_t;
typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;
#pragma pack(1)
```

蓝牙发现并完成 Wi-Fi 配网后，App 通过 TCP 套接字控制图像参数、工作模式、聚焦、变焦等。帧头、帧尾及校验按第 1 章处理，以下逐项定义 TAG 和 VALUE。

1）设备 19017 端口接收控制命令、固件包，并回传部分命令和固件接收状态。App 建连时和推流状态变化时通过该端口上报推流状态。App 每秒发送一次保活心跳。超过 10 秒未收到心跳，设备断开连接并重新监听。

2）设备通过 19015 端口每秒向 App 发送一次心跳。

3）控制命令、状态响应和设备心跳均须携带 SN。建连时发送 TAG 0x6a 和 0x14 启动编码。

<a id="section-050"></a>

### 3.1 镜头控制（TAG 0x10）

当前 CA 仅处理 ctrlnum 0x1 至 0x4。afmode=2 表示区域聚焦，旧文档中的 Rack 已按实现修正。原说明中的 afmode=3（ToF）在已核查的 CA 中没有对应处理。

TAG 为 0x10，可用 sizeof 计算下列结构的载荷长度。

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

### 3.2 图像控制（TAG 0x11）

对外字段名为 Hue。CA 成员仍叫 wbscene，读写分别使用 CFG_PARAM_E_HUE 和 BSP_SetHue。报文位置、类型、长度均不变。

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

注意事项

1）Hue 表示色调，范围 0 至 14。

同时将亮度、对比度、Hue、饱和度、锐度设为 0xFF 可恢复默认值。

<a id="section-058"></a>

### 3.3 设备状态控制（TAG 0x12）

videofps 填实际帧率。当前 CA 的 CH-NetsVideoFps 仅列出 25、30，默认 30。禁止填 0/1/2。0x6a 及蓝牙 AP/STA 配网转送给 CA 的帧率也遵守此规则。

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

### 3.4 音视频控制（TAG 0x13）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t audiovolume; // Volume
    uint8_t audiomute; // Mute switch: 0: mute disabled; 1: mute enabled
    uint8_t audio_alg_level; // Audio noise reduction level: 0: no algorithm; 1: low; 2: medium; 3: high
} app_control_av_t;
```

<a id="section-062"></a>

### 3.5 App 心跳应答（TAG 0x14）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t pushstream; // Device video streaming status: 0: not streaming; 1: streaming; 2: the app forwards this stream to a server
} app_resp_heartbeat_t;
```

<a id="section-064"></a>

### 3.6 设备心跳（TAG 0x16）

不同固件版本的心跳长度可能不同。同一固件版本长度固定。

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

1）新增字段为 area_af_lock、area_exp_lock、BitMaskByte1、sdRecordTime、ZoomPos 和 FocusPos。

2）BitMaskByte1.bit0=1 表示支持竖屏。

3）BitMaskByte1.bit1=1 表示支持新版 RTMP 协议。支持时 App 全程使用新版，否则使用旧版（2025-10-17）。

4）Q03ZW 竖屏分辨率也通过 devvideoheight 返回。

5）BitMaskByte1.bit2=1 表示支持上电自动录制到 SD 卡（2025-10-20）。

6）BitMaskByte1.bit3=1 表示可通过 0x12 设置编码格式和 fps（2025-10-29）。

7）BitMaskByte1.bit4=1 表示可通过 0x2d 手动曝光、0x64 读取曝光参数，仅限 Q03ZW（2025-11-18）。

8）BitMaskByte1.bit5=1 表示支持通过 0x1f 设置 SRT Caller。

9）当前 CA 未定义也未设置 BitMaskByte1.bit6，该位保持 0。0x10 没有 ctrlnum=0x5 的 PT 控制处理，不能将该位解释为 PT 支持。

10）BitMaskByte1.bit7=1 表示支持通过 0x67 强制格式化 SD 卡。

11）BitMaskByte2 控制功能显示，值 1 表示支持。bit0 至 bit4 依次对应 NDI、RTSP、SRT、SRT Caller、RTMP。

bit5 对应预置位，bit6 对应网络设置开关，bit7 对应 App 关机（TAG 0x18）。

12）BitMaskByte3 的能力位如下。

bit0=1 支持 0x69 扩展协议。

bit1=1 支持 0x6a。

bit2=1 支持 0x6b。

bit3=1 支持 0x6c。

bit4=1 支持 0x6d。

bit5=1 支持 RTMP H.265 推流。

bit6=1 支持 0x6e。

batterycapacity 取 0 至 100，对应显示电量 0 至 100。

batterycapacity=10 表示电量为 10%，应提示用户充电。

<a id="section-089"></a>

### 3.7 固件升级（TAG 0x17）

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

发送 app_update_image_t 后，App 紧接着通过 TCP 发送固件包原始数据，不添加第 1 章的帧格式，期间不得插入其他 TCP 控制包。设备使用 dev_update_state_t 返回升级状态。

<a id="section-093"></a>

### 3.8 恢复出厂设置（TAG 0x18）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_default; // 1: restore factory settings; other values are invalid
    uint8_t power_off; // 1: power off; other values are invalid. Note : check heartbeat capabilities before using this field
} app_set_default_t;
```

<a id="section-095"></a>

### 3.9 录像控制（TAG 0x19）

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

### 3.10 时间同步（TAG 0x1a）

VALUE 固定 39 字节，Tformat 占 15 字节。使用时间戳时先清零结构，填写 mstime、timeZone 和 timeDelta，并把 Tformat.date[14] 明确设为 1。该字节为 0 时 CA 处理 14 位日期字符串。timeZone 是相对 UTC 的整小时偏移，东为正（如 +8），范围 -12 到 +12，无法表示半小时时区。timeDelta 为毫秒单位的 RTT。0 执行基础同步，正值小于 60 且优于上次 RTT 时按 RTT/2+33ms 补偿，负值不校时。

建议使用 mstime 时间戳同步。

App 发往设备的载荷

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

设备也用 TAG 0x1a 应答，结构如下。

```c
typedef struct {
    char product_sn[24]; //char product_sn[24] ="CPS202302281025"
    uint8_t time_state; // 1: date format; 2: timestamp format; 0: invalid
} dev_set_time_state_t;
```

时间同步响应结构

<a id="section-105"></a>

### 3.11 设置 HDMI 输出分辨率（TAG 0x21）

当前 CA 的设置载荷只有 product_sn[24] 和 hdmi_height，共 26 字节，不含 fps，不能设置帧率。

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

### 3.12 读取 HDMI 输出分辨率（TAG 0x22）

当前 CA 的回读响应同样为 26 字节，仅返回 product_sn 和 hdmi_height，不含 fps。

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint16_t hdmi_height; // Video encoding resolution; supports 720/1080/2160
} app_get_hdmi_t;
```

<a id="section-110"></a>

### 3.13 设置防频闪（TAG 0x23）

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

### 3.14 读取防频闪（TAG 0x24）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t freq_mode; // 0: outdoor mode, anti-flicker off; 1: 50 Hz; 2: 60 Hz
} app_get_antiflicker_t;
```

<a id="section-115"></a>

### 3.15 设置设备名称（TAG 0x25）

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

设备名称采用 UTF-8。修改名称并重新联网后，BLE Local Name 更新为设备名，厂商数据包含 cps 和序列号。名称通过心跳同步到 App。

<a id="section-119"></a>

### 3.16 配置 NDI 许可（TAG 0x26）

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

配置成功后，设备回传状态并自动重启，App 必须弹窗提示。失败时仅返回状态，不重启。将 ndi_license_name 和 ndi_license_id 均设为 "set-default" 可恢复出厂 NDI 许可，设备返回状态后自动重启，App 也须提示。

<a id="section-123"></a>

### 3.17 查询 NDI 许可（TAG 0x27）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    char ndi_license_name[64];
    char ndi_license_id[64];
} app_get_ndi_license_t;
```

<a id="section-125"></a>

### 3.18 设置 TOF 状态（TAG 0x28）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t tof_enable; // 0: off; 1: on
} app_set_tof_t;
```

<a id="section-127"></a>

### 3.19 查询 TOF 状态（TAG 0x29）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t tof_enable; // 0: off; 1: on
} app_get_tof_t;
```

<a id="section-129"></a>

### 3.20 设置宽动态 WDR（TAG 0x2a）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t wdr; // Range: 0~5
} app_set_wdr_t;
```

<a id="section-131"></a>

### 3.21 设置背光补偿 BLC（TAG 0x2b）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t blc; // Range: 0~1
} app_set_blc_t;
```

<a id="section-133"></a>

### 3.22 切换图像风格（TAG 0x2c）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t image_style; // 0: default style; 1: beauty style
} app_set_image_style_t;
```

注意事项

1）新版界面的标准、户外、柔和、自定义分别对应 image_style 0x10、0x11、0x12、0x13。当前 ISP 尚未支持户外和柔和，App 暂不显示这两项。

2）旧版 App 继续沿用上面的结构定义。

<a id="section-138"></a>

### 3.23 切换曝光模式（TAG 0x2d）

旧版

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure
    uint8_t value; // Valid when mode=1; range: 0~34
} app_set_spot_light_t;
```

新版，使用前核对心跳能力位

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure; 3: manual exposure
    uint8_t value; // Valid when mode=1; range: 0~34
    uint8_t shutter; // Shutter range: 6~21
    uint8_t gain; // Gain range: 0~14
} app_set_spot_light_t;
```

图像分为 7 列 5 行，共 35 区。曝光仅基于所选区域计算，序号 0 至 34 从左至右、从上至下排列。

<a id="section-145"></a>

### 3.24 设置 USB 工作模式（TAG 0x2f）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t usb_mode; //0 device(UVC) 1 host(POE);
} app_set_usb_mode_t;
```

<a id="section-147"></a>

### 3.25 设置白平衡（TAG 0x30）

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

注意事项

1）设置和回读沿用同一枚举。0x10 日光（CA 5000K）、0x11 白炽灯 3000K、0x12 荧光灯（CA 4500K）、0x13 阴影 7500K、0x14 阴天 6000K、0x15 自定义、0x16 自动。

<a id="section-151"></a>

### 3.26 读取白平衡（TAG 0x31）

mode 与 0x30 一致，取值 0x10 到 0x16。当前回读路径只填写 mode、color_temperature 和 auto_white_balance_lock，其他字段经 memset 清零，不能视为实测值。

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

### 3.27 设置录像码率（TAG 0x32）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps
    uint16_t devvideoheight; // Video format; supports 720/1080
} app_set_CodeRate_t;
```

<a id="section-155"></a>

### 3.28 读取录像码率（TAG 0x33）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t videoCodeRate; // Preview video bitrate; supports 2/4/8/16/32 Mbps
    uint16_t devvideoheight; // Video format; supports 360/720/1080/2160
} app_get_CodeRate_t;
```

<a id="section-157"></a>

### 3.29 图像翻转（TAG 0x34）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mountMode; // Mounting orientation: 0: upright; 1: inverted
} app_set_MountMode_t;
```

<a id="section-159"></a>

### 3.30 查询安装方向（TAG 0x35）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mountMode; // Mounting orientation: 0: upright; 1: inverted
} app_get_MountMode_t;
```

<a id="section-161"></a>

### 3.31 配置 RTMP 推流（TAG 0x36）

以不含 NUL 的 300 字节 URL 为例，分三片发送，每片 url_size=300。每片的 url_offset 和内容字节数分别为 (0,128)、(128,128)、(256,44)。每片 LENGTH 均为 246。rtmp_url 尾部未用空间补零，CA 在重组后添加字符串结束符。

设备对每片都用 TAG 0x36 返回 25 字节的 set_rtmp_state_t。set_state=0 表示收到该片，对末片还表示配置已生效。1 表示失败。所有分片到齐后才应用配置。等待本片响应后再发下一片。换连接或分片出错时从 offset=0 重新发送整个 URL，不支持中途续传。另查 0x5c 确认服务器连接状态。

扩展 URL 在同一连接内顺序分片，首片 url_offset=0。后续偏移必须等于已接收的字节数，每片复制 min(128, url_size-url_offset) 字节。所有分片的 url_size、enable、PowerOnPushEn 必须相同。用户名、密码等其他设置取自首片。url_size 可以不含 NUL，也可以包含一个末尾 NUL，但不能超过 512，内嵌 NUL 后不得有数据。

LENGTH 用于区分 234 字节的 app_set_rtmp_t 和 246 字节的 app_set_rtmp_ext_t，当前 CA 拒绝其他长度。BitMaskByte1.bit1 表示扩展 RTMP 支持。URL 须以 rtmp:// 或 rtmps:// 开头，主机、路径均非空，不含空格、控制字符或 DEL。当前 RTMP_URL_CAP 为 512，除结尾 NUL 外最多 511 字节，旧注释中的 4096 不适用。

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

app_set_rtmp_ext_t 在 app_set_rtmp_t 基础上支持超过 128 字节的 URL，兼容已出货设备使用的旧协议。

1）reserve[8] 缩为 reserve[7]，新增 PowerOnPushEn 指示上电推流（2025-10-15）。

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t set_state; // 0: setting successful; 1: setting failed
} set_rtmp_state_t;
```

<a id="section-167"></a>

### 3.32 查询 RTMP 推流信息（TAG 0x37）

按保存的配置返回。旧版 VALUE 为 234 字节，含 videoCodeRate。扩展版每片 246 字节，按 url_offset 递增，App 结合 url_size 重组。扩展响应中 url_size=0 表示空配置。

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

### 3.33 设置 Tally 指示灯（TAG 0x38）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Tally light switch: 0: off; 1: on
} app_set_Tally_t;
```

<a id="section-171"></a>

### 3.34 查询 Tally 指示灯（TAG 0x39）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Tally light switch: 0: off; 1: on
} app_get_Tally_t;
```

<a id="section-173"></a>

### 3.35 设置点聚焦参数（TAG 0x3a）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    float x;
    float y;
} app_set_point_focus_t;
```

<a id="section-175"></a>

### 3.36 强制恢复出厂设置（TAG 0x3b）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t enable; // Forced factory reset switch: 1: enable
} app_set_force_default_t;
```

<a id="section-177"></a>

### 3.37 读取 NDI 基础信息（TAG 0x50）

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

### 3.38 读取 NDI 高级信息（TAG 0x52）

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

### 3.39 设置 NDI 基础信息（TAG 0x51）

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

### 3.40 设置 NDI 高级信息（TAG 0x53）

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

### 3.41 查询网络接口信息（TAG 0x56）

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

### 3.42 查询镜头信息（TAG 0x57）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "BDG202302281025"; assignment using strcpy is also supported
    float ZoomRatio; // Zoom ratio, including digital zoom
} app_get_control_lens_t;
```

<a id="section-191"></a>

### 3.43 RTMP 连接状态查询（TAG 0x5c）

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

由 App 主动查询，设备不主动上报，建议每秒一次。

<a id="section-194"></a>

### 3.44 区域聚焦（TAG 0x5f）

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t FocusLockState; //device response focus lock state:
    // 0: unlock; 1: lock (indicates that focusing has finished)
    uint8_t reserve[3];
} app_set_focuslock_t;
```

仅在区域聚焦模式有效。

<a id="section-197"></a>

### 3.45 区域曝光补偿（TAG 0x60）

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    sint8_t ExpCompLevel; // App sets the device exposure compensation level (signed value)
    uint8_t applock; //app lock state: 0[unlock] 1[lock]
    uint8_t reserve[2];
} app_set_expcomp_t;
```

仅在区域曝光模式有效。

<a id="section-200"></a>

### 3.46 OSD 文字提示叠加（TAG 0x61）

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

设置和查询均用 TAG 0x61，OpCode 区分操作。

<a id="section-203"></a>

### 3.47 变焦与聚焦绝对位置控制（TAG 0x62）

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

设置和查询均用 TAG 0x62，OpCode 区分操作。

1）OpCode=0 设置变焦，1 设置聚焦，2 查询。

2）暂不支持 FocusSpeed，请填 0。

3）ZoomSpeed=0 使用设备默认速度。

<a id="section-209"></a>

### 3.48 SD 卡扩展命令（TAG 0x63）

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t OpCode; //Operate Code: 0[Set] 1[Get]
    uint8_t PowerOnRecordEn; //Power On Record: 1 enable 0 disbale
    uint8_t reserve[7];
} app_SdCard_Extended_t;
```

1）新增 PowerOnRecordEn 控制上电自动录制，配合心跳 0x16 中 BitMaskByte1.bit2 使用（2025-10-20）。

<a id="section-212"></a>

### 3.49 查询曝光模式（TAG 0x64）

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t mode; // 0: average; 1: region exposure; 2: center exposure; 3: manual exposure
    uint8_t value; // Valid when mode=1; range: 0~34
    uint8_t shutter; // Shutter range: 6~21
    uint8_t gain; // Gain range: 0~14
} app_set_spot_light_t;
```

图像按 7 列 5 行分成 35 区，只用选中区域测光。0 至 34 从左到右、从上到下排列。调用前检查心跳能力。查询参数时按原定义将请求字段留空。

<a id="section-216"></a>

### 3.50 相机预置位控制（TAG 0x65）

设置、清除、调用的有效预置位为 1 至 5，0 无效。PreCommand=0/1/2 分别清除、设置、调用，随后与 PreCommand=3 一样返回 1 至 5 号预置位状态。Preinfo[0] 到 Preinfo[4] 依次对应 1 至 5 号，Preinfo[5] 保留，当前为 0。

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t PrePosition; // Preset number, range 1 through 5; 0 is invalid
    uint8_t PreCommand; // 0: clear; 1: set; 2: recall; 3: query presets 1 through 5; every operation returns the status array
} app_set_Pre_t;
```

响应结构

```c
typedef struct {
    char product_sn[24]; // char product_sn[24] = "CPS202302281025"; assignment using strcpy is also supported
    uint8_t Preinfo[6]; // [0] through [4] correspond to presets 1 through 5, 0: absent, 1: present; [5] is currently 0
} app_get_pre_t;
```

<a id="section-221"></a>

### 3.51 网络配置（TAG 0x66）

响应没有单独的 set_state 字段。收到结构后仍须验证结果。无效静态地址会导致 set_networke_info 失败。App 应比对回读和请求地址，DHCP 模式还需等待实际租约。

NetDevType=0 选择 wlan0，有线优先 eth1，其次 usb0。SetOrGet=0 立即执行 ifconfig 和路由命令或启动 udhcpc，并保存设置。SetOrGet=1 只读。两条路径均读回所选接口的实时 IP、子网掩码、网关并返回同一结构。Wi-Fi AP 模式跳过设置，返回 Dhcp=1 和实际 AP 信息。更改 STA 地址可能断开控制连接，App 应使用新地址重连。指定 Wi-Fi 但找不到 wlan0 时会尝试有线接口，调用前请确认实际接口能力。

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

0x66 设置和查询均用同一 TAG 返回 75 字节的 app_set_networke_t。响应为所选接口的实际 IP、子网掩码和网关，接口可能为有线或无线。

<a id="section-224"></a>

### 3.52 强制格式化 SD 卡（TAG 0x67）

```c
typedef struct {
    char product_sn[24]; //
    uint8_t OpCode; //Operate Code: 0[Set] 1[Response]
    uint8_t FormatState; // Formatting status: 0: succeed
} app_ForceSdFormat_t;
```

设置和应答均用 0x67，以 OpCode 区分操作（2026-04-21）。

1）心跳的 BitMaskByte1.bit7 指示是否支持强制格式化。

<a id="section-228"></a>

### 3.53 扩展协议头（TAG 0x69）

```c
typedef struct {
    uint8_t OldTag; // OldTag = 0x69
    uint16_t ExtLength; // Length including ExtTag, HeadXorCrc, and the payload
    uint16_t ExtTag;
    uint8_t HeadXorCrc; // Extended header checksum, excluding this field itself
}app_ExtendedHead_t;
```

1）扩展协议支持超过 255 字节的载荷，见[协议说明](#section-000)（2026.06.30）。

2）心跳中 BitMaskByte3.bit0=1 表示支持 0x69 扩展协议。

<a id="section-232"></a>

#### 3.53.1 设置 SRT 参数（EXT TAG 0x01）

使用 0x69 / EXT TAG 0x01。app_srt_t 的 VALUE 为 430 字节，EXT_LENGTH 为 433。delay 的单位为毫秒，范围 20 至 8000。响应为 EXT TAG 0x01 和 25 字节 set_srt_state_t，0 成功，1 失败。先检查 BitMaskByte3.bit0。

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

#### 3.53.2 查询 SRT 参数（EXT TAG 0x02）

请求仅含 24 字节 product_sn，EXT_LENGTH=27。响应为 EXT TAG 0x02 和 430 字节 app_srt_t，EXT_LENGTH=433。标准帧 0x20 的旧响应为 130 字节，解析时请区分。

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
} app_get_t;
```

1）App 发送仅含 product_sn[24] 的 app_get_t，VALUE 长 24 字节。设备返回 EXT TAG=0x02 的 app_srt_t，VALUE 长 430 字节。

<a id="section-238"></a>

### 3.54 网络流编码参数（TAG 0x6a）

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

1）新增 0x6a 设置网络编码参数，旧命令为 0x12。

2）CodingMaxRate 对应旧命令的 videoCodeRate。

3）CodingMinRate 设置动态码率下限。0 关闭动态码率。

4）0x16 心跳中 BitMaskByte3.bit1=1 表示支持 0x6a。

5）BLE IP 响应 0x07 的 BitMaskByte.bit4 表示支持 0x6a 扩展网络编码参数。

<a id="section-245"></a>

### 3.55 水平镜像与垂直翻转（TAG 0x6c）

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

1）App 发送 app_ImageRotateConf_t 结构。

SetOrGet=0 查询能力。bit0=1 支持水平镜像，bit1=1 支持垂直翻转。

SetOrGet=1 查询当前状态。bit0 表示水平镜像，bit1 表示垂直翻转。

SetOrGet=2 控制水平镜像。RotateState=1 开启，0 关闭。

SetOrGet=3 控制垂直翻转。RotateState=1 开启，0 关闭。

2）设备返回 app_ImageRotateResp_t。

SetOrGet=0 时 RotateState 返回两项能力。能力不会动态变化，无需反复查询。

SetOrGet=1 时 RotateState 返回当前状态。bit0 表示水平镜像，bit1 表示垂直翻转。

SetOrGet=2 时 RotateState 返回镜像设置结果。0 成功，非零失败。

SetOrGet=3 时 RotateState 返回翻转设置结果。0 成功，非零失败。

3）0x16 心跳中 BitMaskByte3.bit3=1 表示支持 0x6c。

4）按能力查询结果显示两个控件。当前 CA 返回 RotateState=0x03，镜像和翻转均支持，旧版仅支持镜像的注释不适用。

<a id="section-260"></a>

### 3.56 设备自动重启通知（TAG 0x6d）

```c
typedef struct {
    char product_sn[24]; //char product_sn[24]
    uint8_t SetOrGet; // 1: Device To APP(Notify)
    // 2: App To Device(Response)
    uint8_t RebootCause; // 1: VideoFps
} app_DeviceReboot_t;
```

1）设备主动通知时 SetOrGet=1。RebootCause=1 表示帧率变化导致重启。

2）App 应答须将 SetOrGet 置 2，并原样返回 RebootCause。

3）0x16 心跳中 BitMaskByte3.bit4=1 表示支持 0x6d。

<a id="section-265"></a>

### 3.57 镜头自检（TAG 0x6e）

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

1）App 下发和设备应答均使用 app_LensSelfCheck_t（2026.09.22）。

2）App 指令中 SetOrGet=1，Status 可设为 0。

3）设备应答中 SetOrGet=1，状态详见 LENS_SELF_CHECK_E。

4）0x16 心跳中 BitMaskByte3.bit6=1 表示支持 0x6e。

<a id="section-272"></a>

## 4 TCP 音视频传输

添加设备后，App 通过标准 RTSP 使用 TCP 获取预览，地址格式为 `rtsp://ip/ch1`。

<a id="camera-connection"></a>

## 5 相机发现与连接

手机与相机接入同一 Wi-Fi 时，先通过蓝牙发现相机，回读 IP 和 Wi-Fi 信息，必要时重新配网。建立 TCP 控制与心跳连接，依次发送 0x6a 和 pushstream=1 的 0x14，再启动 RTSP 实时预览。

<a id="camera-discovery"></a>

### 5.1 蓝牙发现与设备识别

1. 开启蓝牙，取得系统要求的扫描和连接权限，扫描附近 BLE 设备。
2. 解析厂商数据 Manufacturer Specific Data，用厂商 ID 0x005D 初筛。原始广播中前两个字节为 5D 00，之后是相机 SN，如 CPS202302281025。手机 API 已拆出厂商 ID 时，直接从对应数据取 SN。
3. 用 Local Name 展示名称，以 SN 区分设备。名称可改，单凭 CPS 前缀也无法确认相机。
4. 选定设备后连接 BLE，发现 GATT 服务并核实以下服务和特征。读取 IP 特征中的 product_sn，确认与广播 SN 一致，后续命令沿用该 SN。

| 用途 | UUID | 操作 |
|---|---|---|
| 相机 Wi-Fi 配网服务 | 1B7E8251-2877-41C3-B46E-CF057C562023 | 建连后发现服务 |
| AP/STA 配网特征 AP_STA_UUID | ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356 | 写入配网命令，读取模式响应 |
| IP 与网络信息特征 DEV_IP_V2_UUID | 90753043-6E40-4590-AFF6-5B48F6412E2F | 读取 0x07 响应帧 |

扫描时解析厂商数据，连接后发现服务。广播中不一定出现服务 UUID。厂商 ID 用于初筛，GATT 服务及特征用于确认接口，SN 用于区分设备。

<a id="camera-network"></a>

### 5.2 读取 IP 与蓝牙配网

通过 GATT 读取 DEV_IP_V2_UUID，取得完整 TAG 0x07 帧，载荷为 dev_ipV2_t。校验帧头、长度、校验和帧尾，解析 product_sn、wlan_ip、wlan_state、wifi_ssid、wifi_bssid。格式见 [2.6 设备 IP 地址响应](#section-036)。

相机为 STA（wlan_state=0x01）、IP 有效且 Wi-Fi 信息与手机当前网络匹配时，使用此 IP 建立 TCP 连接。用 SSID 核对网络，如要确认某个接入点再比对 BSSID。即使 SSID 相同，也要通过实际 TCP 连接确认可达。

尚无有效 IP 或网络不匹配时，通过蓝牙重新配网。

1. 向 AP_STA_UUID 写入 0x06，载荷为 app_set_dev_wifi_stamodeV2_t。填入相机 SN、手机当前 Wi-Fi 的 SSID、密码及所需网络参数。设置 workstatus=0x01、distribution_network_sign=0，DHCP 时 ip_state=0。见 [2.3 配置 STA](#section-025)。
2. 等待切网，然后重读 IP 特征。切换中（wlan_state=0x03）或 IP 未就绪时继续等待。遇到错误或超时应核对配网参数。
3. 可读 AP_STA_UUID 的 0x04 响应确认 STA 模式。随后以 0x07 为准，确认有可用 IP，并核对 SN、IP 和 Wi-Fi 信息后再建立 TCP 连接。

<a id="camera-tcp"></a>

### 5.3 建立 TCP 控制与心跳连接

获得相机 IP 后，App 应主动建立并维持到同一台相机的两条 TCP 连接。

| 连接 | 相机端口 | 用途 |
|---|---|---|
| 控制连接 | 19017 | 发送 0x6a、0x14 等控制命令，接收状态响应。 |
| 心跳连接 | 19015 | 接收设备 0x16 心跳，通常每秒一次，用于更新设备状态。 |

在 19017 上发送 0x14，在 19015 上接收设备心跳。按字节流还原完整协议帧，处理粘包和分包。检查心跳及状态响应里的 SN。心跳长度可能随固件版本变化，同一版本长度固定。

<a id="camera-encoding"></a>

### 5.4 设置编码参数与启动编码

1. 在 19017 发送 0x6a，按 app_NetCodingParam_t 填写目标 SN、预览分辨率、编码格式、帧率和码率。NetCodingTypeFormat 为 0 选 H.264，为 1 选 H.265。videofps 填 25 或 30。CodingMaxRate 单位为 Mbps，CodingMinRate 为 Kbps，0 关闭动态码率。保留字段填 0。见 [3.54 网络流编码参数](#section-238)。
2. 随后在同一连接发送 0x14，载荷为 app_resp_heartbeat_t。填写 product_sn 并设置 pushstream=1 请求开始编码和预览。见 [3.5 App 心跳应答](#section-062)。
3. 预览期间保持两条连接，按心跳间隔持续回复 0x14，保持 pushstream=1。19015 接收，19017 回复。

<a id="camera-rtsp"></a>

### 5.5 RTSP 实时预览

完成配置并启动编码后，用相机 IP 构造 RTSP 地址。

`rtsp://<camera-IP>/ch1`

选择支持相应编码格式的播放器或解码器，建立独立 RTSP 会话，音视频采用 TCP 传输。保持 19017 和 19015 两条连接。预览时若 IP 或 Wi-Fi 改变，应重读网络信息，重建 TCP，按 0x6a → 0x14（pushstream=1）→ RTSP 恢复预览。

<a id="network-transmission"></a>

## 6 SRT 与 RTMP 网络传输

本章汇总推流配置、回读和状态查询。结构与帧格式见第 3 章。按[第 5 章](#camera-connection)完成联网后，通过 TCP 19017 发送全部控制命令，并携带目标相机 SN。

<a id="network-command-index"></a>

### 6.1 命令速查

| 功能 | 命令 | 数据格式 | 第 3 章定义 |
|---|---|---|---|
| 设置、启停 SRT | TAG 0x69 / EXT TAG 0x01 | app_srt_t，扩展帧 | [3.53.1 设置 SRT](#section-232) |
| 读取 SRT 配置 | TAG 0x69 / EXT TAG 0x02 | 请求 app_get_t，应答 app_srt_t | [3.53.2 读取 SRT](#section-235) |
| 配置、启停 RTMP | TAG 0x36 | app_set_rtmp_ext_t，标准帧携带扩展载荷 | [3.31 配置 RTMP](#section-161) |
| 读取 RTMP 配置 | TAG 0x37 | 扩展配置以 app_get_rtmp_ext_t 分片返回 | [3.32 查询 RTMP](#section-167) |
| 查询 RTMP 连接状态 | TAG 0x5c | app_set_rtmp_state_t / app_get_rtmp_state_t | [3.43 查询状态](#section-191) |

SRT 用扩展帧 TAG 0x69，以 EXT TAG 选择操作。RTMP 的扩展载荷仍通过标准帧 0x36 和 0x37 传输，扩展结构放在 VALUE 中。请分别按相应章节组帧。

<a id="srt-network-transmission"></a>

### 6.2 SRT 配置与回读

使用 [3.53.1](#section-232) 的 0x69 / EXT TAG 0x01 配置 enable、mode、端口、延时、目标地址、Stream ID、密码和 AES 加密类型。Listener 和 Caller 共用命令，通过 mode 区分。

| 模式 | 字段值 | 连接行为 |
|---|---|---|
| Listener | mode=0 | 相机监听所设端口，等待接收端连接。 |
| Caller | mode=1 | 相机主动连接所设目标地址与端口。 |

1. 读取配置时，发 [0x69 / EXT TAG 0x02](#section-235)，仅携带 product_sn[24]，设备返回完整配置。
2. 启动传输时，填入完整配置，设置 enable=1，发送 EXT TAG 0x01。delay 单位为毫秒，范围 20 至 8000，其他字段见第 3 章。
3. 解析同为 EXT TAG 0x01 的响应。set_state=0 成功，1 失败。需要时用 EXT TAG 0x02 回读。
4. 停止时保留所需配置，设置 enable=0，再发 EXT TAG 0x01。

设置响应只说明参数写入结果，读取命令只返回配置。SRT 实际连接和收流情况以接收端为准。0x5c 用于 RTMP。

<a id="rtmp-network-transmission"></a>

### 6.3 RTMP 推流与连接状态

使用 [3.31](#section-161) 的 0x36 和 app_set_rtmp_ext_t 设置 URL、认证信息、推流开关和上电选项。每片 VALUE 为 246 字节。enable=1 启用，0 禁用。PowerOnPushEn=1 上电推流，0 不启用。

1. 填写目标 SN、有效 URL 和认证信息，设置 enable=1，按需配置 PowerOnPushEn，发送 0x36。
2. 每片最多 128 字节 URL 内容。从 url_offset=0 开始依次递增，保持 url_size 和控制字段一致。每片收到响应后才发下一片。URL 正文最多 511 字节。见 [3.31](#section-161)。
3. 通过 [0x37](#section-167) 回读，按 url_size 和 url_offset 重组 URL，检查地址、推流开关和上电选项。
4. 通过 [0x5c](#section-191) 查询 ConnectState。2 表示已连接，其他值见 3.43。设备不主动推送，建议每秒查询一次。
5. 停止时沿用同一扩展格式发送 0x36，enable=0，并按需设置上电推流选项。

0x36 返回成功仅代表参数设置成功。服务器连接状态以 0x5c 为准，保存的参数可用 0x37 回读。

[返回顶部](#top) · [英文原版许可](LICENSE)
