# Implementation notes

## Sprint 0: environment and first end-to-end test (2026-12-19)

### Test network
- Docker Compose scenario `compose-files/basic/ueransim/docker-compose.yaml` (Open5GS core + UERANSIM gNB/UE).
- gNB 10.33.33.13 connects to AMF 10.33.33.5 via NGAP/SCTP 38412. UPF is 10.33.33.12.
- Subscriber: IMSI 001011234567891, PLMN 001/01, TAC 1, DNN internet, slice SST 1 / SD 000001.

### Fault F8: subscription slice mismatch (first benchmark case)
- Symptom: UE registration failed after Security Mode Command; the UE then crashed with "Bad constructed NAS message" (a symptom, not the cause).
- Root cause (AMF log): "No Allowed-NSSAI". The subscriber had S-NSSAI SST 1 / SD 0xffffff, the UE requested SST 1 / SD 0x1. The AMF sent "Registration reject [62]".
- Wireshark: Registration reject (No network slices available), then UEContextReleaseCommand.
- Fix: set SD 000001 on the subscriber slice in the WebUI, restart the UE.
- Evidence: `results/wireshark/registration-reject-no-slice.pcapng` (if saved).

### Successful registration
- Registration accept, PDU session PSI[1] established, interface `uesimtun0` with 10.45.0.2/16, MTU 1400.

### Ping through the UE tunnel
- Command in the `ue` container: `ping -I uesimtun0 -c 5 8.8.8.8`
- Result: 5/5 replies, 0% loss, RTT min/avg/max 4.76/6.01/6.99 ms.
- Wireshark (interface `any`, filter `gtp || icmp`): ICMP is carried inside GTP-U (UDP 2152).
  - Downlink UPF -> gNB: TEID 0x00000001
  - Uplink gNB -> UPF: TEID 0x00005dd8
  - Both packets carry the PDU Session container extension header (0x85).
- Between UPF (10.33.33.12) and the internet, the source address is translated to the host address 10.100.43.172.
- Capturing on `any` shows each packet twice (bridge + veth). Wireshark's "no response found" is a false alarm from this.
- Files: `results/wireshark/ueransim-ping-gtp.pcapng` (filtered), `results/screenshots/ping-icmp-in-gtp.png`.