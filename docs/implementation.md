# Sprint 0 Implementation Notes

## Testbed & Tunnel Verification (#9, #10)
- **Environment:** `fiveg-lab` Multipass VM (`arm64`) running Docker Compose stack `compose-files/basic/ueransim` with Open5GS (`v2.8.0`) and UERANSIM (`v3.3.0`).
- **UE Tunnel:** `uesimtun0` (`10.45.0.2/16`) established inside `ue` container after initial registration and PDU session setup (`10.45.0.1` on UPF `ogstun`).
- **GTP-U Packet Capture:** ICMP traffic sent via `uesimtun0` toward `10.45.0.1` and `10.33.33.8` (`0%` packet loss) with UDP port `2152` (GTP-U) packets captured to `results/sprint0_gtp_ping.pcap` (5272 bytes).

## Artifacts (#11)
- `results/sprint0_gtp_ping.pcap`: Captured GTP-U (`udp port 2152`) uplink/downlink traffic between gNB (`10.33.33.11`) and UPF (`10.33.33.8`).
