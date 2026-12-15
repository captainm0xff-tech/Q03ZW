"""MOVE v1 offline framing reference. See MOVE-v1.md for command semantics."""
import json
import struct
from functools import reduce
from operator import xor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = struct.Struct("<24sBBHII")
FRAME = struct.Struct("<IIQII4HIHH")
SN = b"EXAMPLE-CAMERA".ljust(24, b"\0")
SESSION = 0x01020304


def require(ok, message="invalid MOVE packet"):
    if not ok:
        raise ValueError(message)


def checksum(b):
    return reduce(xor, b, 0)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def reject(_):
    raise ValueError("integer expected")


def signed(number):
    n = int(number)
    require(-(2**31) <= n < 2**31)
    return n


def read_json(data):
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                     parse_float=reject, parse_int=signed, parse_constant=reject)
    require(type(obj) is dict)
    return obj


def valid_rect(rect):
    x, y, w, h = rect
    return (all(type(n) is int for n in rect) and 1280 <= w <= 3840
            and w % 32 == 0 and w * 9 == h * 16 and not (x % 2 or y % 2)
            and 0 <= x <= 3840 - w and 0 <= y <= 2160 - h)


def check_frame(obj):
    flags = obj["flags"]
    require(0 < obj["epoch"] < 2**31 and obj["reserved"] == 0)
    require(flags & 3 and not flags & ~31)
    require(flags & 1 or obj["wideTs"] == 0)
    require(flags & 2 or obj["eptzTs"] == 0)
    require(not flags & 2 or flags & 4)
    require(valid_rect(obj["rect"]) if flags & 4 else obj["rect"] == [0]*4)


def envelope(tag, kind, status, req, session):
    require(0x4D00 <= tag <= 0x4D0C and kind in (0, 1, 2))
    require((kind == 2) == (tag >= 0x4D0B) == (req == 0))
    require(0 <= status <= 12 and (status == 0 or kind == 1))
    require((session == 0) == (tag == 0x4D00 and (kind == 0 or status != 0)))


def encode(tag, kind, req, obj, session=SESSION, status=0, sn=SN):
    envelope(tag, kind, status, req, session)
    require(len(sn) == 24)
    if tag == 0x4D0B:
        check_frame(obj)
        body = FRAME.pack(obj["epoch"], obj["frame"], obj["captureUs"],
                          obj["wideTs"], obj["eptzTs"], *obj["rect"], obj["rev"],
                          obj["flags"], obj["reserved"])
    else:
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        read_json(body)
    require(len(body) <= 4096)
    value = PREFIX.pack(sn, 1, kind, status, req, session) + body
    head = struct.pack(">BHH", 0x69, 3 + len(value), tag)
    data = head + bytes([checksum(head)]) + value
    return b"\x55\xaa" + data + bytes([checksum(data), 0xF0])


def decode(raw, sn=SN, session=SESSION):
    """Validate one complete example frame. Bind the session from a verified HELLO."""
    require(46 <= len(raw) <= 4142 and raw[:3] == b"\x55\xaa\x69" and raw[-1] == 0xF0)
    length, tag = struct.unpack_from(">HH", raw, 3)
    require(length + 7 == len(raw) and checksum(raw[2:8]) == 0)
    require(checksum(raw[2:-1]) == 0)
    identity, ver, kind, status, req, sid = PREFIX.unpack_from(raw, 8)
    require(identity == sn and ver == 1)
    envelope(tag, kind, status, req, sid)
    require(not sid or sid == session)
    body = raw[44:-2]
    if tag == 0x4D0B:
        require(len(body) == 40)
        epoch, seq, us, wt, et, x, y, w, h, rev, flags, reserved = FRAME.unpack(body)
        obj = dict(epoch=epoch, frame=seq, captureUs=us, wideTs=wt, eptzTs=et,
                   rect=[x, y, w, h], rev=rev, flags=flags, reserved=reserved)
        check_frame(obj)
    else:
        obj = read_json(body)
    return tag, kind, status, req, sid, obj


def split(chunks):
    """For captures containing only MOVE frames. Dispatch other tags separately."""
    data = bytearray()
    for chunk in chunks:
        data.extend(chunk)
        while len(data) >= 8:
            size = int.from_bytes(data[3:5], "big") + 7
            if (data[:3] != b"\x55\xaa\x69" or not 46 <= size <= 4142
                    or checksum(data[2:8]) != 0):
                del data[0]
                continue
            if len(data) < size:
                break
            if data[size-1] != 0xF0 or checksum(data[2:size-1]):
                del data[0]
                continue
            yield bytes(data[:size])
            del data[:size]


def vectors():
    fixtures = json.loads((HERE / "messages.json").read_text("utf-8"))
    records = []

    def add(label, tag, kind, req, body, sid=SESSION, status=0):
        raw = encode(tag, kind, req, body, sid, status)
        require(decode(raw) == (tag, kind, status, req, sid, body))
        records.append(dict(label=label, valid=True, hex=raw.hex()))

    for i, pair in enumerate(fixtures["pairs"], 1):
        tag = pair["extTag"]
        add(f"{tag:04X}-{i}-request", tag, 0, i, pair["request"], 0 if i == 1 else SESSION)
        add(f"{tag:04X}-{i}-response", tag, 1, i, pair["response"])
    for event in fixtures["events"]:
        add(f"{event['extTag']:04X}-event", event["extTag"], 2, 0, event["body"])
    add("4D01-conflict", 0x4D01, 1, 20, dict(reason="conflict", field="mask", retryMs=0), status=6)
    good = bytes.fromhex(records[-3]["hex"])
    require(len(good) == 86 and good[3:7] == bytes.fromhex("004f4d0b"))
    for label, offset in (("header", 7), ("checksum", -2), ("trailer", -1),
                          ("length", 4), ("wrong-SN", 8), ("stale-session", 40),
                          ("invalid-ROI", 68), ("reserved", 82)):
        bad = bytearray(good)
        bad[offset] ^= 1
        if offset >= 8:
            bad[-2] = checksum(bad[2:-2])
        records.append(dict(label=label, valid=False, hex=bad.hex()))
    records.append(dict(label="truncated", valid=False, hex=good[:-1].hex()))
    return records


def main():
    expected = json.loads((HERE / "vectors.json").read_text("utf-8"))
    require(expected == vectors(), "wire vector mismatch")
    accepted = []
    for row in expected:
        raw = bytes.fromhex(row["hex"])
        try:
            decode(raw)
        except ValueError:
            require(not row["valid"], row["label"])
        else:
            require(row["valid"], row["label"])
            accepted.append(raw)
    data = b"".join(accepted)
    require(list(split([data])) == accepted)
    require(list(split(bytes([x]) for x in data)) == accepted)
    require(list(split([b"\0" + bytes.fromhex(expected[-8]["hex"]) + data])) == accepted)
    for n in range(40, 121):
        w, h = 32*n, 18*n
        for x in (0, 3840-w):
            for y in (0, 2160-h):
                require(valid_rect([x, y, w, h]))
    for rect in ([1, 0, 1280, 720], [0, 0, 640, 360], [2562, 0, 1280, 720],
                 [0, 0, 1296, 729], [0, 0, 3840, 2158]):
        require(not valid_rect(rect))
    print(f"{len(accepted)} valid frames, {len(expected)-len(accepted)} rejected frames,"
          " TCP splits and 324 edge crops OK")


if __name__ == "__main__":
    main()
