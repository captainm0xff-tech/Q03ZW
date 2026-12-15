# Q03ZW
English device communication protocol for Q03ZW: BLE provisioning, TCP control, and streaming configuration.


## Read the protocol

[Open the English protocol in your browser](https://captainm0xff-tech.github.io/Q03ZW/Q03ZW%20%E8%AE%BE%E5%A4%87%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE_EN.html)

The original V1.0 HTML is unchanged. The optional MOVE profile uses the same extended frame format. Devices must advertise support before clients use it.

## MOVE v1 extension

[Read the specification](MOVE-v1.md) · [Open the browser edition](https://captainm0xff-tech.github.io/Q03ZW/MOVE-v1.html) · [Message examples](move-v1/messages.json) · [Wire vectors](move-v1/vectors.json)

The extension covers independent primary, panorama and cropped program subscriptions, frame-matched crop metadata, sports framing, close-camera control, settings, recording and output recovery. Capability negotiation preserves the base single-stream path.

Run `python3 move-v1/check.py` with Python 3.9 or later to check framing and the synthetic vectors offline. The examples specify expected behavior. They do not certify a firmware or app release.

## License

The English protocol documentation is licensed under [CC BY 4.0](LICENSE).
