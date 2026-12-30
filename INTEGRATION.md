<a id="top"></a>

# Zoomix Q03ZW — 第三方设备集成技术说明

[网页版 · 搜索与打印](https://captainm0xff-tech.github.io/Q03ZW/integration.html) · [English](INTEGRATION-EN.md) · [完整协议](README.md)

**Q03ZW · 协议 V1.0**　适用于需要直接配置摄像机、控制拍摄和接收视频的第三方设备。

[首次配网](#a1) · [局域网控制](#a2) · [编码参数](#a3) · [加密 SRT](#a4) · [服务与端口](#a5) · [状态与控制](#b1)

**[查看完整协议与报文定义](README.md#overview)**　本页按 A1–B6 说明集成步骤。请先读取目标固件的能力位。标为“待确认”的项目需要针对实际机型与固件版本验证。

<a id="start"></a>

## 接入顺序

1. 通过 BLE 找到摄像机，核对序列号并取得 IP。仅在需要时更换 Wi-Fi。
2. 建立两条 TCP 连接，检查设备心跳里的序列号、版本及功能位。
3. 设置网络编码参数。需要本地预览时启动 RTSP，需要加密传输时单独配置 SRT。
4. 用接收端确认实际视频和音频，记录断线重连及断电后的结果。

**集成边界**　V1.0 提供本地控制与加密推流接口。若项目要求控制器独占、完全关闭其他网络服务或固定 1 秒关键帧间隔，请在选型阶段单独确认这三项。

<a id="required"></a>

## A · 必需项

<a id="a1"></a>

### A1 · BLE 发现、配对与 Wi-Fi 配置

**识别摄像机**　从 BLE 广播的 Manufacturer Specific Data 读取厂商 ID `0x005D`。原始字节为 `5D 00`，其后为 SN。若系统已将厂商 ID 单独返回，直接读取对应数据中的 SN。设备名称可改，厂商 ID 仅用于初筛。连接后核对服务 UUID 和 `0x07` 中的 `product_sn`。完整型号需联网后用 [0x56](README.md#section-187) 读取 `acDeviceModelOuter`，广播没有独立的完整型号字段。

| GATT 项目 | UUID | 操作 |
|---|---|---|
| Wi-Fi 配网服务 | `1B7E8251-2877-41C3-B46E-CF057C562023` | 连接后发现 |
| AP / STA 配置 | `ACA0EF7C-EEAA-48AD-9508-19A6CEF6B356` | 写入 0x01 或 0x06，读取 0x03 或 0x04 |
| 网络信息 V2 | `90753043-6E40-4590-AFF6-5B48F6412E2F` | 读取 0x07 |

**报文与配对**　[标准帧](README.md#frames) 为 `55 AA | TAG | LENGTH | VALUE | XOR | F0`。TAG 和 LENGTH 各占 1 字节，LENGTH 为 VALUE 字节数。逐字节异或 TAG、LENGTH 和 VALUE。载荷按 1 字节对齐，多字节整数用小端序。新版 STA 配置帧共 252 字节，需确认 BLE 链路能传送完整帧。公开协议未规定强制配对、绑定、配对码及特征加密权限。传送网络凭据前，须核实目标固件的 BLE 安全要求。

**连接或更换 Wi-Fi**

1. 控制端扫描网络或使用已知 SSID。V1.0 没有让摄像机返回附近热点列表的命令。
2. 读取 [0x07](README.md#section-036)。若 SN、目标网络与可用 IP 均匹配，先尝试直接连接。支持上述 V2 特征的设备使用 [0x06](README.md#section-025) 配网。
3. 按完整结构填写 `product_sn[24]`、`wifi_ssid[33]`、`wifi_password[64]`、`wifi_bssid[18]`、地区和视频参数。设置 `workstatus=1`、`distribution_network_sign=0`，DHCP 使用 `ip_state=0`。方括号表示字段字节容量。
4. 读取 `0x04` 确认 STA 模式。再读 `0x07`，等待 `wlan_ip` 有效，核对 SSID 和必要时的 BSSID，并验证 TCP 可达。切换期间等待，避免重复写入。

| wlan_state | 意义与处理 |
|---|---|
| 0x00 | Wi-Fi 错误。协议未细分密码错误、热点不可达和 DHCP 超时。 |
| 0x01 | STA 模式。继续核实 IP 和连接。 |
| 0x02 | AP 模式。可连接相机热点。 |
| 0x03 | 正在切换。稍后重读。 |

换网可重新提交 `0x06`。要切回摄像机热点，写入 [0x01](README.md#section-015)，设置 `workstatus=2`，`frequency_mode=0` 选 2.4 GHz，`1` 选 5 GHz。通过 `0x03` 和 `0x07` 确认。无需恢复出厂设置。协议未另设独立的配网模式命令。

<a id="a2"></a>

### A2 · 局域网控制 API 与认证

Q03ZW 使用[二进制 TCP 协议](README.md#section-045)。第三方控制器直接连接摄像机。V1.0 没有定义 HTTP 或 WebSocket 控制端点。

| 摄像机端口 | 数据方向与时序 |
|---|---|
| TCP 19017 | 客户端发送控制命令和升级包，接收相应回执。正常控制期间每秒发送一次 0x14，超过 10 秒未收到心跳时设备断开连接。 |
| TCP 19015 | 客户端接收 0x16 设备心跳，通常每秒一次。 |

两条连接均由客户端发起。按长度处理 TCP 拆包和粘包，按版本解析心跳。用 SN 匹配设备并检查报文校验。SN 和 XOR 校验不能证明控制端身份。公开协议未定义 API 密钥、令牌、TLS 或挑战应答流程。访问隔离见 [B4](#b4)。

<a id="a3"></a>

### A3 · 视频编码、时延与音频

BLE 配网命令 `0x01` 和 `0x06` 可携带基础分辨率、码率和帧率。联网后读取 `0x16`，在 `BitMaskByte3.bit1=1` 时使用 [0x6A](README.md#section-238) 配置网络视频。旧版 [0x12](README.md#section-058) 可用字段较少。

| 参数 | 字段和取值 |
|---|---|
| 编码 | `NetCodingTypeFormat` 取 0 为 H.264，1 为 H.265 |
| 分辨率 | `devvideoheight` 取 720、1080 或 2160 |
| 帧率 | `videofps` 填 25 或 30，单位 fps |
| 最高码率 | `CodingMaxRate` 为 2–24 Mbps |
| 固定或动态码率 | `CodingMinRate=0` 按最高码率固定。正值指定动态码率下限，单位为 kbps。 |

例如，以下字段组合请求 H.264、1080p30、固定 8 Mbps。发送时仍需按协议填写 SN 和完整的 38 字节载荷，未使用字段填零。

```text
TAG                  = 0x6A
devvideoheight       = 1080
NetCodingTypeFormat  = 0
videofps             = 30
CodingMaxRate        = 8
CodingMinRate        = 0
```

**时延和码率**　请在所选输出上验证实际组合、CBR/VBR 行为和端到端延时。V1.0 未提供独立的 GOP 或 1 秒关键帧间隔、B 帧开关及编码器低延时设置。[SRT 延时](#a4)仅针对传输。

**音频**　[0x13](README.md#section-060) 可调音量、降噪，`audiomute=1` 静音，`0` 恢复声音。协议未提供删除音轨或设置音频编码码率的独立命令。

**预览**　按[启动流程](README.md#camera-encoding)发送 `0x6A`，再发送 `0x14` 并保持 `pushstream=1`，随后通过 TCP 播放 `rtsp://<camera-IP>/ch1`。更换 IP 后重新建立两条控制连接和预览会话。

<a id="a4"></a>

### A4 · SRT 启停、加密与并发

检查 `0x16` 中的 `BitMaskByte3.bit0`（扩展协议）、`BitMaskByte2.bit2`（SRT）及 `BitMaskByte2.bit3`（Caller）。使用 [0x69 扩展帧](README.md#extended-frame)，EXT_LENGTH 和 EXT_TAG 用大端序，载荷仍为小端序。

1. 用 [EXT_TAG 0x0002](README.md#section-235) 读取配置，请求载荷仅含 24 字节 SN。
2. 修改所需字段，用 [EXT_TAG 0x0001](README.md#section-232) 发送完整的 `app_srt_t`，VALUE 为 430 字节，EXT_LENGTH 为 433。
3. 检查 `set_state`，0 成功，1 失败。回读配置并在接收端确认可解码。停止时保留其他配置，设置 `enable=0` 后写回。

| 字段 | 用法 |
|---|---|
| `enable` | 1 开，0 关 |
| `mode` | 0 Listener，摄像机监听。1 Caller，摄像机主动连接 `URL[60]` 所指定的目标。 |
| `port_num` | 选可用的非零 UDP 端口，避开 [A5](#a5) 所列占用端口 |
| `delay` | 20–8000 ms |
| `StreamId[256]` | 由接收端约定的流标识 |
| `EncryAesType` | 0 关闭加密，16 为 AES-128，24 为 AES-192，32 为 AES-256 |
| `Passphrase[80]` | 由控制端生成，在摄像机和接收端配置相同口令 |

**建议配置**　可从 Listener、UDP 9000、120 ms、AES-256 开始。每台摄像机使用安全随机源生成独立的 24 位 ASCII 字母数字口令，避免记录或显示口令。

[上游 SRT 库](https://github.com/Haivision/srt/blob/master/docs/API/API-socket-options.md#srto_passphrase)规定加密口令为 10–80 个字符。Q03ZW 字段为 80 字节。为保留字符串结尾并兼容参考客户端，建议使用 10–79 位单字节 ASCII 字母和数字。完整字符集和边界长度须在目标固件验证。

**并发观看**　协议未规定最大接收端数量。可先按单个接收端设计，多人观看时由接收端分发。若需多个直连接收端，应以目标设备的并发测试为准。

<a id="a5"></a>

### A5 · 网络服务、端口与关闭方式

| 服务 | 已知网络用途 | 控制方式 |
|---|---|---|
| 控制与状态 | TCP 19017、19015，摄像机接收入站连接 | 见 [A2](#a2) |
| RTSP | 默认 TCP 554，本地音视频预览 | `0x14` 的 `pushstream=0` 表示客户端停止请求视频 |
| SRT | Listener 监听配置的 UDP 端口，Caller 主动连接目标 | [0x69 / 0x0001](README.md#srt-network-transmission) 设置 `enable=0` |
| RTMP / RTMPS | 按目标 URL 向外推流 | [0x36](README.md#section-161) 设置 `enable=0`，扩展版同时设 `PowerOnPushEn=0`，用 `0x37` 回读 |
| NDI | 取决于许可及固件，固定端口清单待确认 | [0x51](README.md#section-181) 设置 `enable=0`，用 `0x50` 回读 |

**RTSP 访问限制**　[TCP 554](https://www.rfc-editor.org/rfc/rfc2326#section-3.2) 用于[实时预览](README.md#camera-rtsp)。停止预览不能证明端口已关闭。部分固件提供认证能力标志，能力位的解释须按固件核实。V1.0 未明确提供关闭监听、设置密码或强制认证的完整接口。

**清单范围**　以上为协议定义的网络用途。SRT 禁用端口号为 `12023`、`52380`、`52381`、`59973`。占用标记不能证明端口对外开放。完整监听清单、NDI 端口、后台外连和云服务停用方式均需按目标固件核实。V1.0 没有统一关闭全部外连的命令。

<a id="a6"></a>

### A6 · 设置在重启、耗尽电量及升级后的保留情况

协议记录了 Wi-Fi 工作模式的保存行为、[0x66](README.md#section-221) 的网络配置保存及 [0x37](README.md#section-167) 的 RTMP 配置回读。AP 模式跳过 0x66 写入。SRT 可回读，图像和编码参数的保留范围取决于固件。

尚无法保证所有设置都能跨正常重启、电池耗尽和固件升级保留。应分别验证这三种情况。控制端可保存目标配置，重新连接后核对实际值，只补写有差异的可配置项。TCP 会话与预览需重新建立。

<a id="a7"></a>

### A7 · 多摄像机发现

以 SN 为每台相机维护独立记录。通过 BLE 广播发现 SN，用 `0x07` 取得 IP 和 `DevVersion`，再用 [0x56](README.md#section-187) 读取型号、无线和有线 IP 及 MAC。连接后用 `0x16` 核对 SN 和固件版本。IP 变化时重新发现，避免按设备名或旧 IP 误连。

V1.0 尚未定义包含型号、SN 和版本的专用 mDNS 服务。仅使用局域网的控制器需另行维护设备地址，并在连接后核对身份信息。

<a id="important"></a>

## B · 设备控制与运维

<a id="b1"></a>

### B1 · 电池、网络和视频状态

| 项目 | 查询方式 |
|---|---|
| 电量、充电状态 | [0x16](README.md#section-064) 中 `batterycapacity` 为 0–100%，`chargingstate=1` 表示充电中 |
| 固件版本 | `version[16]` |
| 预览编码 | `devvideoheight`、`NetCodingType`、`fps`、`videoCodeRate`。实际传输速率需从接收端测量。 |
| 镜头与录像 | `afstate`、`ZoomPos`、`FocusPos`、`sd_state`、`sdRecordTime` |
| RTMP | `rtmp_stat`，或 [0x5C](README.md#section-191) 的 `ConnectState=2` 表示已连接 |

温度、Wi-Fi RSSI、SRT 实际连接状态和接收端数量没有明确的 V1.0 查询接口。BLE 信号强度无法代替 Wi-Fi RSSI。

<a id="b2"></a>

### B2 · 镜头、曝光及自动功能

| 功能 | 命令及说明 |
|---|---|
| 变焦、聚焦 | [0x10](README.md#section-050) 支持变焦、自动和手动聚焦。[0x5F](README.md#section-194) 控制区域聚焦。 |
| 绝对位置与倍率 | [0x62](README.md#section-203) 先查询范围再设置位置。[0x57](README.md#section-189) 返回含数字变焦的倍率。 |
| 曝光 | [0x2D](README.md#section-138) 设置，[0x64](README.md#section-212) 查询。手动模式要求 `BitMaskByte1.bit4=1`，设置 `mode=3`，快门 6–21、增益 0–14，均为协议档位。 |
| 白平衡 | [0x30](README.md#section-147) 设置，0x31 查询 |
| 防频闪 | [0x23](README.md#section-110) 设置，0x24 查询。`freq_mode` 为 0 关闭，1 选 50 Hz，2 选 60 Hz。 |
| 画面 | [0x11](README.md#section-053) 调亮度、对比度、色调、饱和度和锐度。0x2A 调宽动态，0x2B 调背光补偿。 |

手势字段 `gesture_alg_status` 为预留项。V1.0 未定义关闭自动构图、手势和语音控制的一组可用命令。交付前需核实目标固件是否提供这些功能及其默认状态。

<a id="b3"></a>

### B3 · USB-C 供电与电源管理

USB-C 连续运行能力取决于机型、电源规格和负载，需做持续运行验证。V1.0 未明确提供禁止自动休眠、主动重启、待机或唤醒接口。`0x6D` 用于设备自动重启通知。

如心跳 `BitMaskByte2.bit7=1`，可以通过 [0x18](README.md#section-093) 远程关机。**只关机时必须保持 `set_default=0` 并设置 `power_off=1`。** 同一命令的 `set_default=1` 会请求恢复出厂设置。

<a id="b4"></a>

### B4 · 是否可以只允许一台控制器修改设置

V1.0 没有覆盖 BLE 配网、局域网命令、App 和升级接口的独占绑定机制。SRT 加密用于保护媒体传输。若项目要求只允许指定设备修改设置，需另行核实所有控制入口的身份认证与授权。

可使用隔离的 Wi-Fi 或带访问控制的 VLAN 限制局域网访问。BLE 权限仍需独立处理。

<a id="b5"></a>

### B5 · 从第三方控制器更新固件

支持通过 TCP 19017 主动传输适配的官方固件。按 [0x17](README.md#section-089) 发送 SN、`image_md5[33]` 和 `image_len`，紧接着发送指定长度的原始固件，不再加协议帧。传输期间不得插入心跳或其他控制报文。

`update_state` 返回 0 成功、1 失败、2 校验不匹配。重新连接后用 `0x16` 核对版本。MD5 用于传输校验，请通过受信渠道获取固件。[协议更新记录](CHANGELOG.md)仅涵盖文档变化。产品固件发行日志、获取方式和关闭自动更新的选项需另行确认。

<a id="b6"></a>

### B6 · USB-C 以太网适配器

[0x2F](README.md#section-145) 选择 USB 工作模式，0 为 UVC Device，1 为 Host（协议标注 PoE）。用 `0x56` 查询有线网络信息，用 [0x66](README.md#section-221) 查询或设置 DHCP 和静态地址。

有线网络配置会优先使用 `eth1`，其次为 `usb0`。协议没有列出经过认证的 USB-C 网卡或芯片型号，同时供电能力也需按具体适配器确认。

[返回顶部](#top) · [完整协议](README.md#overview) · [English](https://captainm0xff-tech.github.io/Q03ZW/integration-en.html)
