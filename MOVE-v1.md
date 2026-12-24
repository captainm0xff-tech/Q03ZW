---
title: MOVE v1 · Q03ZW protocol extension
layout: default
---

# MOVE v1 · Multi-view cameras

**Protocol 1.0 · 2026-12-15 · Optional extension to [Q03ZW V1.0](Q03ZW%20%E8%AE%BE%E5%A4%87%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE_EN.html)**

This specification defines an interoperable target. A published command does not imply support in a shipping camera or app. Implementations MUST negotiate capabilities. **MUST**, **SHOULD** and **MAY** express requirements, recommendations and options.

[Negotiation](#negotiation) · [Wire format](#wire-format) · [Subscriptions](#subscriptions) · [Frame matching](#frame-matching) · [Controls](#controls) · [Recording and output](#recording-and-output) · [Recovery](#recovery) · [Examples](#examples)

## Negotiation

1. Keep the base BLE discovery, provisioning, heartbeat and clock procedures. Identify a device by its 24-byte product SN, never by display name. Query 0x07 before configuring a known network. Do not submit 0x06 again while association or DHCP is pending. A masked credential is never an input. Verify the connected SN on 0x16 over TCP 19015.
2. MOVE v1 allocates **BitMaskByte3 bit 7** of 0x16. Do not extend the heartbeat length to signal support. Send HELLO on the control socket (TCP 19017) only when that field is present and both bit 0 (extended framing) and bit 7 (MOVE) are set. Bits 1–6 retain their meanings. Do not probe by model or by guessing stream paths.
3. Send HELLO once per control connection with session 0. A successful reply creates one nonzero session bound to that socket and SN. Verify the echoed request ID, SN and chosen version before any mutation. Repeated identical HELLO gets the same session. A new connection gets a different session. Session IDs provide correlation only. Retain existing device access controls and RTSP authentication.
4. On missing bits, unsupported version or HELLO timeout, keep the base path, including the original single RTSP preview where supported. Do not advertise multiple roles. On identity mismatch, close the connection. Do not retry an access denial through a less restricted path.
5. Keep sending 0x14 once per second under the base contract. On a negotiated socket it maintains liveness and the legacy preview alone. It never cancels MOVE subscriptions or recording. Use pushstream=0 when no legacy preview is requested. Legacy 0x12/0x6A setup, 0x19 recording, 0x1A time exchange and extended SRT commands 0x0001/0x0002 keep their layouts. A legacy request that would disrupt a reserved MOVE resource MUST fail without changing it. Do not issue competing writes from both paths.

## Wire format

Use §3.53 extended frames exclusively. All offsets are zero-based. No alignment padding.

```text
55 AA | 69 | length:u16BE | extTag:u16BE | headXor:u8 | VALUE | xor:u8 | F0
length = 3 + bytes(VALUE)                 total = length + 7
headXor = XOR(69 through extTag, inclusive)
xor     = XOR(69 through end of VALUE, including headXor)
```

For MOVE, VALUE is a 36-byte prefix followed by 0–4096 bytes of body. Length is 39–4135. Total is at most 4142 bytes. Both XOR fields MUST be checked, even when the outer XOR simplifies to XOR(VALUE). XOR detects some corruption and provides no authentication. Accumulate fragmented frames and consume coalesced frames by length. Embedded F0 and 55 AA are data. Reject invalid header XOR or impossible length before allocating the body. Resynchronize on the next valid header after a framing error. Never apply malformed frames.

| Offset in VALUE | Size | Field |
|---|---:|---|
| 0 | 24 | Exact product SN bytes from the validated heartbeat, NUL padded on the right when shorter |
| 24 | 1 | Version 1 |
| 25 | 1 | Kind 0 request, 1 response, 2 unsolicited event |
| 26 | 2 | Status u16LE, zero for requests, events and successful replies |
| 28 | 4 | Request ID u32LE, nonzero and increasing within a connection, echoed on reply, zero for events |
| 32 | 4 | Session u32LE, zero only for HELLO requests and failed HELLO responses |
| 36 | variable | UTF-8 JSON object or the fixed FRAME payload below |

JSON has no BOM, duplicate keys, trailing data or floating point values. Use signed 32-bit integers unless a field specifies another range. Booleans are JSON booleans. All times ending in Ms are milliseconds. Identifiers are opaque ASCII strings of 1–64 characters from letters, digits, dot, underscore and hyphen unless specified otherwise. Empty strings indicate absent identifiers only where shown. Ignore unknown response fields. Reject unknown request fields, enum values and invalid ranges. All fields in the [message pairs](move-v1/messages.json) are required for their operation unless identified as optional or conditional here. Order and whitespace do not matter except for byte-identical retries. Every successful command uses its request's extTag and returns the resulting state. A read uses `{"op":"get"}` plus any required selector.

| EXT_TAG | Operation | Direction |
|---|---|---|
| 0x4D00 | HELLO, negotiate version and capabilities | Request / response |
| 0x4D01 | STREAMS, replace or read independent subscriptions | Request / response |
| 0x4D02 | ROI, set or read panorama framing | Request / response |
| 0x4D03 | COURT, sport and playing area | Request / response |
| 0x4D04 | CLOSE, tracking mode, target and state | Request / response |
| 0x4D05 | LEASE, exclusive interactive control | Request / response |
| 0x4D06 | MOTION, bounded manual pan, tilt and zoom | Request / response |
| 0x4D07 | SETTINGS, discover, read or set parameters | Request / response |
| 0x4D08 | RECORD, device media jobs and storage | Request / response |
| 0x4D09 | ROUTE, device output jobs | Request / response |
| 0x4D0A | STATUS, reconcile current state | Request / response |
| 0x4D0B | FRAME, one actual crop for a source frame | Device event only |
| 0x4D0C | CHANGED, state invalidation | Device event only |

### Transaction rules

The device processes commands in arrival order. One request ID has exactly one outcome. Cache the last 64 results per connection for at least 10 seconds, retaining additional entries as needed for that interval. Replaying the same bytes and ID returns the original reply without reapplying the command or extending a timer. A changed request with that ID or an expired older ID gets STALE. Reconnect before ID wrap. Request IDs are distinct from configuration revisions and frame numbers.

Default response deadline is 1000 ms. Retry a read once with identical bytes. For writes, obtain state after an uncertain result. Never replay motion, lease acquisition, recording start or output start automatically. A client MAY resend a stop with a new ID for the same lease or job. Reads have no side effects. A rejected operation leaves state unchanged. On an invalid SN or session drop the frame without disclosing state. Unknown MOVE commands on a valid session receive UNSUPPORTED. A version-1 HELLO with no common version receives UNSUPPORTED. Ignore unknown event tags.

Error bodies use `{"reason":"conflict","field":"mask","retryMs":0}`. Reason is a stable identifier. Field may be empty. RetryMs is a nonnegative hint, zero means no suggested delay. The numeric status is authoritative.

| Code | Meaning | Client action |
|---:|---|---|
| 1 | UNSUPPORTED | Disable the missing feature |
| 2 | INVALID | Correct fields or encoding |
| 3 | BUSY | Keep existing consumers, inspect capacity or ownership |
| 4 | STALE | Read current revision, epoch or ownership |
| 5 | NOT_READY | Wait for ready state, never fabricate a frame |
| 6 | CONFLICT | Resolve an incompatible combination |
| 7 | NO_MEDIA | Check removable storage |
| 8 | FULL | Free space through a separate user action |
| 9 | READ_ONLY | Change storage or permissions |
| 10 | DENIED | Stop, require authorized access |
| 11 | FAILED | Inspect status, report device failure |
| 12 | NOT_FOUND | Refresh job, setting or source identity |

## Subscriptions

**HELLO** request lists acceptable versions, currently `[1]`. The reply contains version, supported feature names, role descriptors, permitted simultaneous role masks and supported sports. The `streams` and `status` features are mandatory. Optional names are `frame`, `roi`, `court`, `close`, `lease`, `motion`, `settings`, `record`, `route` and `changed`. Advertise lease for any interactive writes. Advertise frame with roi for synchronized overlay. A role can be supported and temporarily unavailable. Descriptors list the current encoded profile, codec (`h264` or `h265`), width and height in pixels, whole fps and audio (`none`, `silent` or `aac`). Confirm actual tracks using RTSP SDP. A capture rate or silent AAC track is no evidence of live microphone audio.

| Role | Mask bit value | Purpose | Encoded target |
|---|---:|---|---|
| close | 1 | Full-view primary camera, independently selectable for preview and output | 1920×1080 at 30 fps recommended |
| wide | 2 | Full panorama for the preview, thumbnail and court editor | 1280×720 at 30 fps recommended |
| eptz | 4 | Clean cropped panorama for the program | 1280×720 required, 30 fps target |

The dual-camera profile uses two uncropped 3840×2160 sources at 30 fps. Only the panorama produces the eptz derivative. The three roles represent **two** selectable camera cards. A complete three-role implementation supports every mask from 0 to 7. A limited implementation lists the exact valid combinations including 0. Never infer combinations from single-role support.

**STREAMS** get returns the active mask and tracks for this session. Set replaces the whole session mask atomically. Example: 2 for panorama preview, 6 for that preview plus its clean program, 7 to add the close thumbnail, 1 for close alone. An unavailable role or unsupported combination leaves the previous set intact. A successful response includes one track per set bit. Each track has its role, a session-bound RTSP path and readiness. Use TCP interleaved RTSP on the connected device and advertised port (1–65535). A path starts with one slash, contains only ASCII letters, digits, slash, underscore, dot and hyphen, has no dot segments, and is at most 192 bytes. No host, query or credentials. Never guess a path. Use existing authentication separately.

Use one pull and one decoder per visible role. Share wide between both local views. An independent device output or compressed relay need not consume an app decoder. Reference-count preview, recording and live consumers. Never close a stream still in use. Preserve unchanged tracks and RTSP sessions across a mask change. Resource admission includes other clients and device jobs. Release only this session's subscriptions on disconnect or after three missed heartbeat intervals. Device jobs have independent lifetimes.

Each successful mask change, restart or RTP timeline discontinuity starts a new positive 31-bit **epoch**. No-op writes preserve the epoch. Scope it to the session. Never reuse an epoch in a session. The STREAMS reply or a CHANGED event precedes FRAME events for a new epoch. On a spontaneous change without CHANGED, discard unexpected frames and query STREAMS. On any epoch change clear old associations, retain unchanged pulls and refresh affected tracks. Do not claim a source is live until its decoder renders advancing pictures.

## Frame matching

**FRAME** is an unsolicited event on the same control socket. Send one event per encoded panorama source frame represented in at least one subscribed wide or eptz track when the frame feature is enabled. No close-only events. The 40-byte binary body below follows the common prefix, so VALUE is 76 bytes, length is 79 and the entire packet is 86 bytes. All numbers in this body are unsigned little-endian.

| Body offset | Type | Meaning |
|---|---|---|
| 0 | u32 | Current STREAMS epoch |
| 4 | u32 | Panorama source frame sequence, increasing with gaps permitted |
| 8 | u64 | Capture time in device monotonic microseconds (not UTC) |
| 16 | u32 | Actual wide video RTP timestamp when flag 1 is set |
| 20 | u32 | Actual eptz video RTP timestamp when flag 2 is set |
| 24, 26, 28, 30 | four u16 | Applied left, top, width, height in full panorama pixels |
| 32 | u32 | ROI configuration revision applied to this frame |
| 36 | u16 | Flags, bit values 1 wide present, 2 eptz present, 4 valid crop, 8 automatic, 16 target lost |
| 38 | u16 | Reserved, write zero |

At least one presence bit is set. Zero absent timestamps. RTP timestamp zero is valid when present. A valid crop is mandatory for eptz. With wide alone, flag 4 reports an actual device-computed crop even if the program encoder is idle. Clear flag 4 and zero the four coordinates when unavailable. Automatic tracking can change the rectangle without changing the configuration revision. Increase the epoch before sequence wrap. Video uses a 90000 Hz RTP clock per track. An emitted picture has a unique timestamp within its track's matching window. Account for modulo 2^32 wrap and decoder reordering. A changed SSRC or new PLAY timeline invalidates the old association.

Match a decoded frame by session, epoch, role and its original RTP timestamp. Retain the mapping through depacketization, decoding and rendering. Decoder output order, rewritten push PTS, wall time, polling and arrival order are insufficient. Both valid timestamps in one event refer to the same exposure. A dropped encoded picture has no timestamp on its missing role. A repeated encoded picture requires a new timestamp and event with the same sequence and capture time, identical crop, and only the repeated role present. Duplicate events must be identical for an already mapped picture.

Bound the client cache to 120 pictures per track and 2 seconds, whichever expires first. Evict old entries and discard unmatched late metadata. Do not delay the program for metadata. If the current wide frame has no matching valid rectangle, hide the actual frame overlay and report unsynchronized status. Draw a pending drag separately. Map source edges into each view's actual content rectangle after orientation, mirroring and letterboxing. Never burn controls, targets, guide lines or the ROI into eptz or close. User-selected program graphics belong in a downstream compositor.

## Controls

Rectangles are integer arrays `[left,top,width,height]` in upright, unmirrored, distortion-corrected 3840×2160 **source** pixels, origin top left, right and bottom exclusive. Reject nonpositive size and overflow. A target on close uses the close image plane. Only a calibrated device maps between lenses.

Interactive writes carry the current lease token. Configuration writes also carry `ifRev` equal to the last read revision for that resource. A successful change increments its positive revision, an identical write preserves it. Reject stale writes with STALE. Revisions are independent for ROI, court, close and each setting. On reset or impending signed 31-bit wrap invalidate sessions and negotiate again. Read state before editing. A successful write acknowledges configuration. Only FRAME identifies the crop visible in a particular picture.

### LEASE and MOTION

- LEASE operations are `acquire`, `renew`, `release` and `get`. One interactive owner per device. Acquire requests no token. Renew and release carry the token returned to this session. State contains `owned`, `token` (empty for any nonowner) and remaining `ttlMs`. Grant 3000 ms from acceptance, renew every 1000 ms while in use. Deny concurrent acquisition with BUSY. Tokens are session-bound and must never be logged. They do not grant device access.
- MOTION `move` carries signed pan, tilt and zoom velocities from −1000 through 1000, positive right, down and zoom in. Only close manual mode accepts movement. Clamp the normalized pan/tilt vector to unit magnitude. Refresh at 100 ms intervals while held. A device MUST stop by 300 ms without a fresh command, including on partial frames or repeated IDs. `stop` needs the owner's token, no velocities, is idempotent and takes priority over queued movement. Return the applied values and remaining watchdog time. Zero means stopped.
- Stop on release, cancel, background, focus loss, mode exit, lease expiry and connection loss. On lease loss abort outstanding manual motion immediately. A stopped manual view holds its pose. Never resume movement by reconnecting or replaying an old command. Tracking modes may run autonomously according to their selected mode.

### ROI

`get` reads mode, actual rectangle, validity, target state and configuration revision. `set` accepts `manual` with rect or `auto` without rect. `reset` requests manual full frame. Set and reset require token and ifRev. Auto requires a supported configured sport. Return NOT_READY if a required model or calibration is missing. Valid target states are `idle`, `searching`, `locked` and `lost`. When invalid, return a zero rectangle. No person selection on panorama.

For the 16:9 720p output use width = 32 × n and height = 18 × n, integer n from 40 to 120. Left and top are even. Rectangles must fit. Reject noncanonical requests with INVALID. The app converts desired zoom z in [1,3] using n = floor(120/z + 0.5), clamps the centered origin to the image, then rounds down to even. Effective zoom is 120/n. Full frame is [0,0,3840,2160], center 2× is [960,540,1920,1080], bottom right 3× is [2560,1440,1280,720]. Coalesce drag updates to at most ten writes per second with one outstanding write. Retain the final position and use the latest acknowledged revision. Cancel restores the saved configuration only if ownership and revision still match.

Legacy products may expose 0x5D/0x5E. Those messages do not establish MOVE support. The legacy width, height, left, top ordering and main/sub-stream selector MUST NOT be reinterpreted as a MOVE rectangle or camera ID. A legacy query has no display-frame association.

### COURT

`get` reads sport, composition, area, points, confirmation, revision and mapping. `set` replaces the task atomically with token and ifRev. Sport is `basketball` or `football` from HELLO. Composition is `action` or `overview`. Area is `full` or `half`. Points are four [x,y] edge pairs in the full wide plane, far left, far right, near right, near left. Allow edges through x=3840 and y=2160. Require a convex clockwise polygon in screen coordinates, strictly positive successive cross products and area at least the advertised minAreaPx2. Reject crossings or repeated points. Empty points mean unconfirmed. `reset` clears the polygon and preserves the selected task. No configured sport is returned as an empty string. Skipping a step does not confirm a field.

A change of sport must first clear the old field. Moving the base invalidates confirmation and advances the revision, detected by the device or reported by a client reset. Panning the close lens or cropping wide preserves the polygon. Persist the last accepted task and confirmation across a normal restart. Mapping fields are read-only: `valid` and `version`, zero when unavailable. The factory mapping is independent of court confirmation. Unsupported sports never substitute another model.

### CLOSE

`get` returns the state in the examples. `set` uses token, ifRev and one mutually exclusive mode. `follow` additionally requires the current positive mapVersion, valid mapping, both cameras ready and valid position feedback. Otherwise reject without moving. `independent` accepts an optional close-plane target rectangle. An omitted target starts in idle. A new box replaces the previous target upon release. `manual` takes no target and accepts MOTION. An optional zoomPermille sets an absolute optical zoom in thousandths of 1× within the range reported by SETTINGS. Leaving a mode stops previous motion and clears obsolete target state.

Status includes mode, target (empty when none), targetState as for ROI, positionValid, moving, focused, stable, zoomPermille and reason (empty when healthy). A lost mapping stops follow motion and reports `mappingLost`. Independent tracking remains selectable. Report `targetLost` on loss. Never infer lock from command acceptance. Automatic direction must exclude moving, unstable, unfocused, lost or unavailable close views. An app may select an online view manually for adjustment.

### SETTINGS

`list` enumerates keys by scope (`global`, `wide`, `close`) with an opaque cursor. Start with an empty cursor and finish when next is empty. `get` reads a key. `set` carries token, ifRev, scope, key, value and persist. A true persist requests durable storage, rejected if unsupported. The response reports actual and default values, revision, writable, canPersist and saved (current value equals durable value). Integer settings specify min, max and positive step from min. Enum settings specify a nonempty choices array of identifiers. Boolean settings accept only true or false. Omit inapplicable range and choice fields. Unsupported keys are unavailable. Read back on failure. Never translate one camera's limits into the other's.

| Scope | Standard keys when available |
|---|---|
| global | inputQuality (enum), shared across both inputs |
| wide, close independently | style, whiteBalance, exposureMode, lossPolicy (enum), sharpness, contrast, saturation, hue, brightness, exposureCompensation, trackingSensitivity, smoothing (integer steps) |
| close only | focusMode (enum), autoZoom (boolean), zoomPermille (integer), zoomTravelMs (integer) |

The panorama settings apply to both wide and its derived program. Settings survive app reconnection according to the returned state. A change requiring a stream restart must be rejected if it would interrupt an active incompatible job.

#### Optical zoom travel time

Discover `zoomTravelMs` with SETTINGS (0x4D07) in the `close` scope. A client must see `settings` in HELLO and find the key in `list` before offering a speed control. This optional setting affects optical zoom from wide to tele and back, including full-scale watch input. It does not change panorama ePTZ. Support for this setting does not imply support for MOTION or absolute zoom commands.

The value is the requested full-stroke time in milliseconds at maximum input. Smaller values are faster. In the MOVE 1×–18× profile the range is 6000–30000 inclusive, step 1000, default 6000. Display 6–30 seconds. Offer 25 positions, with 6 seconds at the fast end. Partial moves and slower input have different durations. The target includes acceleration and deceleration. Actual travel may take longer for focus or mechanical protection. Settling and fine autofocus are separate. A settings write never starts motion. A move snapshots the setting when it starts, so a mid-move change applies on the next start.

1. Send `{"op":"list","scope":"close","cursor":""}` and follow pagination. Hide the control if absent.
2. Send `{"op":"get","scope":"close","key":"zoomTravelMs"}`. Use the returned integer bounds, step, value and revision. A read needs no lease.
3. Acquire LEASE (0x4D05). On slider release send one `set` with that token and the last revision. In this profile `persist` must be false. The setting is shared across reconnects until reboot. Both `canPersist` and `saved` are false. Release the lease when finished.
4. Display the acknowledged value. An identical write preserves the revision. For STALE read the setting and check ownership. INVALID includes off-step and out-of-range values. Unsupported persistence returns UNSUPPORTED. After a timeout read back before considering another write.

Example request with a placeholder lease token

```json
{"op":"set","scope":"close","key":"zoomTravelMs","value":12000,"persist":false,"ifRev":1,"token":"demo-owner"}
```

Successful response

```json
{"scope":"close","key":"zoomTravelMs","value":12000,"rev":2,"type":"integer","min":6000,"max":30000,"step":1000,"default":6000,"writable":true,"canPersist":false,"saved":false}
```

## Recording and output

RECORD concerns camera storage. ROUTE concerns camera-originated transmission. Neither controls app composition or a phone-local recording. Each type supports `list` (cursor as for SETTINGS), `get` and `stop` by job, and `start` by unique client-generated job ID. Use a fresh random 128-bit value rendered as 32 lowercase hex digits. Start takes role and job. ROUTE additionally takes a preconfigured `destination` identifier, never a URL or stream key. Discover authorized identifiers and supported roles through STATUS. A device may expose destinations provisioned by existing RTMP or SRT commands, but must not assume those commands select a camera role.

Each job has exactly one role. RECORD accepts any advertised recordable role. ROUTE accepts only close or eptz. Refuse unavailable or incompatible combinations before disrupting an existing job. Starting the same job with identical arguments returns its current state without starting another job. Reusing it with different arguments returns CONFLICT. Do not reuse completed IDs. Keep active jobs and recent terminal results discoverable across client reconnects for at least 60 seconds after termination. Stop is idempotent for known jobs. Device jobs continue independently of app subscriptions, control lease or foreground state until explicitly stopped, completed or failed. Device access authorization still applies. Empty list cursor is a new query. Responses contain jobs and next.

Job states are `starting`, `running`, `stopping`, `completed`, `failed`. Show active only after running is confirmed. Each job reports elapsedMs and reason. RECORD reports fileId (empty until allocated), audio and storage errors. ROUTE reports destination. STATUS reports card state `absent`, `ready`, `full`, `readOnly` or `fault`, and freeMiB. Keep legacy 0x19 and 0x16 SD bit 7 scoped to the legacy recording. Never synthesize multiple job states from that bit.

Program recording and app streaming use the selected clean eptz or close input plus intentional program layers and the chosen audio mix. Source recording stays attached to its original source through cuts. The full wide picture is never a silent replacement for eptz. When eptz fails, indicate loss and require explicit selection or an enabled eligible director policy. Smart and timed direction are app-level, mutually exclusive, and do not change tracking control. Keep scores, graphics and audio continuous. No independent camera route inherits app overlays.

## Recovery

**STATUS** get returns current epoch, active mask, readyMask (ready subscriptions), revisions, mapping, card state, routable destinations, recordable roles and active job counts. The counts cover starting, running and stopping. Use paginated job reads for details. **CHANGED** identifies a resource and its revision, zero for an unversioned resource. Resource is one of streams, roi, court, close, lease, settings, record, route, storage. For streams use the new epoch. Coalesce repeated notifications and read actual state. Events may be lost. Never treat them as a durable log. Without notifications poll relevant state at 1 Hz while visible, with additional reads after changes.

Revalidate SN, negotiate again and read STATUS after reconnect. Read the affected resources and job lists before restoring only the desired media consumers. Never replay configuration, start, stop, movement, model selection or director changes on reconnect. Network errors, input loss, recording and control state remain separate. Retry connections after 1, 2, 4 and then at most 8 seconds. Back off after repeated failures. Never log credentials, full device identifiers, lease tokens, private endpoints or raw provisioning frames.

## Examples

- [Decoded examples for every command](move-v1/messages.json) use synthetic data. GET requests for settings and jobs include their selectors. All other GET requests carry only op. Successful SET, RESET and GET return the same resource shape. The subscription path examples have no meaning outside their session.
- [Byte-exact vectors](move-v1/vectors.json) include HELLO, simultaneous subscriptions, manual crop, frame events, an error, and negative cases.
- [Offline reference and checks](https://github.com/captainm0xff-tech/Q03ZW/blob/main/move-v1/check.py) run with `python3 move-v1/check.py` from the repository root. No network or hardware is used.

For acceptance, exercise a legacy-only peer, all supported masks, one subscription for two wide windows, independent teardown, simultaneous close preview plus wide plus clean eptz, automatic tracking and manual edge cases. Compare the actual frame number and crop with a receiver recording. Inject reordering, missing metadata, RTP wrap, stale sessions and an encoder restart. Verify watchdog stop, reconnect during recording, job conflict rejection and isolation of each output. A conforming codec alone cannot prove camera behavior.
