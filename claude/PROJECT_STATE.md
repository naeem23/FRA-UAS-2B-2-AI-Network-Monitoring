# PROJECT_STATE: Group 2 AI Network Monitoring

Last updated: 2026-12-19. Update this file at the end of each work session. It is the source of truth for new chats.

## Where we are
Sprint 0 (environment and foundations, 4 Dec - 3 Jan). The 5G network runs and a UE is registered with a PDU session. **Next step: ping through the UE tunnel and see ICMP inside GTP in Wireshark.**

## Decisions
- Topic: Group 2 "AI Network Monitoring". Seminar topic of the student: AI Agents.
- Design (professor asked for an optimized, original solution; suggested webhooks instead of HTTP polling): event-driven push architecture (webhooks to a FastAPI receiver), tiered cascade (rules -> statistical/ML -> LLM on escalation), 5G-signalling-aware monitoring (UE procedure state, cause codes, RAG over Open5GS/3GPP docs), reproducible fault-injection benchmark with ground truth, ablations (webhook vs polling, raw-log LLM vs structured-state LLM, rules vs ML vs LLM). Details: see project instructions.
- Primary signalling source = AMF/SMF/UE logs. Pcap NGAP/NAS parsing is optional (decide at M1).
- LLM: no API account yet. Plan 10-20 EUR, hard spend limit, small model, one interface (`llm.py`). Provider not chosen yet.
- Project plan PDF ("Project Plan - AI Network Monitoring.pdf") was created and should be shared with teammates.
- GitHub tracking: sprints as milestones, labels per area, GitHub Project board. A script `setup_github_tracking.sh` was provided (47 issues, 8 marked done). Not yet confirmed as run.

## Environment facts
- Host: Linux Mint 22.3 (Ubuntu 24.04 base), Docker, VS Code, Wireshark 4.2.2.
- Repo folder: `/media/hemonto/Private/FUAS/Mobile Computing/FRA-UAS-2B-2-AI-Network-Monitoring`
- Compose: `docker compose -f compose-files/basic/ueransim/docker-compose.yaml --env-file=build-files/open5gs.env up -d` (and `down`). Containers: nrf, db, webui, bsf, pcf, udm, nssf, udr, ausf, smf, amf, upf, gnb, ue. Docker networks: open5gs (bridge br-ogs), ueransim_default.
- WebUI: http://localhost:9999 (admin / 1423 per README).
- Subscriber in the database: IMSI 001011234567891 (PLMN 001/01, TAC 1), default Open5GS demo K/OPc, AMF 8000, DNN internet, **slice SST 1, SD 000001** (this was the fix, see below).
- gNB (10.33.33.13) connects to AMF (10.33.33.5) via NGAP/SCTP 38412. UE tunnel interface `uesimtun0`, UE IP 10.45.0.2.
- UE helper commands from `ueransim.md`: `docker exec -it ue bash`, then `ping -I uesimtun0 8.8.8.8`; `nr-cli --dump` lists UEs; `nr-cli <imsi-...> --exec "ps-list"` (UE commands: status, info, ps-list, deregister ...).

## Progress log
- Environment installed (Docker, Compose, MongoDB shell, Wireshark, gtp5g, VS Code), repo cloned, host IP configured.
- PacketRusher example started once (shared DB volume warning).
- Subscriber created in WebUI.
- Wireshark capturing on `any` works. First attempts failed because of wrong interface (bluetooth0, wlp0s20f3) and because the capture started after the registration.
- **Fault found and fixed (first real case for the benchmark, F8):** UE registration failed after Security Mode Command. AMF log: "No Allowed-NSSAI", subscribed S-NSSAI SST 1 SD 0xffffff vs requested SST 1 SD 0x1, then "Registration reject [62]". Wireshark: "Registration reject (No network slices available)", UEContextReleaseCommand. UE then crashed with "Bad constructed NAS message" (symptom only). Fix: set SD 000001 on the subscriber slice in the WebUI, restart UE.
- After the fix: Registration accept, "Initial Registration is successful", "PDU Session establishment is successful PSI[1]", TUN interface uesimtun0 up with 10.45.0.2.

## Sprint 0 status
Done: install environment, clone repo, run PacketRusher, subscriber, Wireshark capture, debug and fix reject, UE registered with PDU session, project plan.
Open: ping through UE tunnel (next), save pcaps and screenshots to `results/`, notes in `docs/implementation.md`, first commit and push and share repo, annotate registration/PDU messages in Wireshark, LLM account with spend limit, learn docker events + minimal FastAPI webhook, learn LLM tool calling, prepare seminar (AI Agents), set up GitHub Project.

## Open questions
- Team size and roles (student asked to ignore for now).
- Date of the student's seminar presentation.
- LLM provider and model.
- Whether capturing NGAP/NAS (pcap parser) is in scope.

## Next step (details)
1. Start Wireshark capture on `any`, filter `gtp || icmp`.
2. `docker exec -it ue bash`, `ip addr show uesimtun0`, `ping -I uesimtun0 8.8.8.8` (and try the core side of the tunnel, e.g. 10.45.0.1). If the internet ping fails but the tunnel works, it is a host NAT/firewall issue.
3. Save capture as `results/wireshark/ueransim-registration-and-ping.pcapng`, plus the failed capture `registration-reject-no-slice.pcapng`; screenshots into `results/screenshots/`; notes in `docs/implementation.md`; commit and push.
