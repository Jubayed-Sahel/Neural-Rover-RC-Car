# Neural Rover project context

Last updated **2026-12-13**. The active integration branch is `codex/web-rover-workspace`. This file tracks the current project and the evidence available at handoff. Use the links below for operating instructions, wiring, and experimental methods.

## Project and architecture

- **CSE499A hardware baseline.** The four-wheel rover uses a main ESP32 with Arduino firmware for motor control, pan–tilt servos, and WebSocket commands on port 80 at `/ws`. The original ESP32-CAM streams video, controls its flash, and reports its address to the main board over UART. Wiring and the current sketches are in the [root README](README.md) and [Project Car Code](Project%20Car%20Code/).
- **CSE499B browser workspace.** A Windows laptop runs the local Python dashboard. It receives video from a stationary Tapo C212, performs local face recognition for enrolled participants, supports optional Telegram alerts, and relays manual driving commands to the existing main ESP32 firmware. Fall detection is historical. See the [current CSE499B plan](docs/planning/CSE499B_PLAN.md) and [browser workspace guide](laptop-test/README.md).
- **Driving and video.** The dashboard can drive with the video stopped. Driving requires an operator to hold a direction and a live control link. The dashboard keeps the last ESP32 address locally, requires an explicit **Connect** after restart or a lost link, and disables driving when WebSocket replies stop. The paired phone page provides local driving and video. Operators manage dashboard settings on the laptop.
- **Code map.** [web_console.py](laptop-test/web_console.py) serves Mission control and its HTML, CSS, and JavaScript. [phone_remote.py](laptop-test/phone_remote.py) handles pairing and movement leases. [rover_control.py](laptop-test/rover_control.py) manages the ESP32 connection. [rtsp_source.py](laptop-test/rtsp_source.py) handles Tapo video, and [recognition_policy.py](laptop-test/recognition_policy.py) handles temporal confirmation. Older utilities and designs live in [legacy](legacy/) and the [documentation index](docs/README.md).

## Demo setup

- On a new Windows laptop, run `INSTALL_ROVER.bat` while online. Use `CHECK_SETUP.bat` for the offline readiness check and `START_ROVER.bat` for the [local dashboard](http://127.0.0.1:8765/). The project virtual environment is under `laptop-test/.venv` and uses 64-bit Python 3.12.
- Phone 1 hosts the 2.4 GHz **CAR** hotspot. Phone 2 runs Tapo and can open the optional paired rover page. The laptop joins CAR over Wi-Fi and can use Ethernet for internet. Camera preview and driving use the local network. Telegram also requires internet and a paired private chat.
- The [demo runbook](DEMO_RUNBOOK.md) contains the last known device addresses, the procedure for mapping the ESP32 MAC to its current IP from the laptop, and the control and Telegram rehearsal. Hotspot addresses can change. Camera and Telegram credentials, private photos, and recognition templates stay on the devices.

## Verification and open work

| Area | Last verified | Open work |
| --- | --- | --- |
| Laptop software | On 2026-12-13, all 65 automated tests passed before the dashboard and Telegram changes were committed. Earlier checks that day verified the loopback dashboard, dependencies, cached models, one local profile, and valid Tapo settings. | Re-run the automated suite and relevant readiness checks after changes. |
| Tapo preview | Previously verified on CAR with `stream1` at 1920 × 1080 and Phone 1 mobile data off. | Repeat a live preview and recognition check on CAR. On 2026-12-13 the laptop was on `No_Internet`. |
| Physical rover | Dashboard driving previously worked on CAR with the existing firmware. The recent link-loss check passed in automated tests. | Rehearse hold, release, STOP, Escape, and link loss with the wheels raised. Check optional phone pairing on CAR. |
| Telegram | The 2026-12-13 setup check did not find a paired private chat. Automated alerts use test doubles. | Pair the private chat and verify a real message on Phone 2. Test with Ethernet disconnected if demonstrating Phone 1 mobile-data delivery. |
| Research | The current [offline study](docs/reports/publication/neural-rover-offline-study.pdf) and its source are tracked. On 2026-12-13 the runner reproduced all 144 synthetic policy rows and six mock control-fault cases. See the [publication README](docs/reports/publication/README.md). | The laptop's LaTeX installation lacks `IEEEtran.cls`. Physical stopping and real-world recognition accuracy still need field verification. |

Run the regression suite from the repository root with:

```powershell
.\laptop-test\.venv\Scripts\python.exe -m unittest discover -s laptop-test -p 'test_*.py'
node --check laptop-test/web_console.js
```

## Activity log

| Date | Change or check | Result and follow-up |
| --- | --- | --- |
| 2026-12-13 | Prepared the light dashboard and Telegram updates for GitHub. | All 65 automated tests and the JavaScript syntax check passed. Local credential, profile, and interval files remain ignored. |
| 2026-12-13 | Revised the dashboard after design feedback. The current layout uses light surfaces, blue actions, one row of status summaries, and an unobstructed camera view. | All 65 tests passed. Control IDs, accessible labels, and contrast for key controls were checked. Live browser rendering was not verified. |
| 2026-12-13 | Redesigned the browser dashboard with a dark theme, a camera viewfinder, clearer status lights, and a more prominent drive and stop layout. | Verified navigation and label wiring, checked contrast for key controls, and passed all 65 tests on rerun. Live browser rendering was not verified. |
| 2026-12-13 | Added a locally saved **Telegram alert interval** under **Devices & network**. It defaults to one minute between possible-match alerts for each person and updates an active recognition session. | All 65 automated tests passed. Tests covered persistence, live changes, per-person timing, and the dashboard save flow with simulated inputs. Live message receipt remains unverified. |
| 2026-12-13 | Added a persistent **Telegram connected** banner, inline pairing progress and retry feedback, and an explicit test-message result. | Simulated dashboard states covered waiting, retry, confirmation after refresh, and test feedback. All 64 automated tests passed, including the mocked Telegram workflow. Live message receipt remains unverified. |
| 2026-12-13 | Added **Copy code** to the dashboard's Telegram pairing step and updated the demo runbook. | A simulated clipboard check covered copy success, manual selection when the clipboard is unavailable, and resetting the UI when the code changes. All 64 automated tests passed. Live Telegram delivery still needs verification. |
| 2026-12-13 | Added this context file and the root [maintenance instruction](AGENTS.md). | Consolidated the existing runbook, software architecture, research status, and next hardware checks. |
| 2026-12-13 | Pulled `98c0e9a` and checked the updated checkout. | 64 tests, readiness checks, and dashboard smoke check passed. The offline experiment matched the committed results. Live hardware was unverified and paper rebuild was blocked by the missing LaTeX class. |
| 2026-11-23 | Updated the dashboard for the demo and documented the CAR setup. | Saved the ESP32 address across restarts, added link-loss detection and clearer connection controls, and added address lookup help. Tapo preview and dashboard driving worked during the session. |

For future updates, record the date, the files or behavior affected, the checks that ran, and any remaining work. Keep the status table current and place full operating procedures in the runbook.
