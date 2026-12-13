# Neural Rover publication work: current offline study

## Current direction: supersedes the earlier field-evaluation draft

The current paper is **Offline Fault Characterization of Lease-Based Teleoperation and Temporal Identity Confirmation**. Read `neural-rover-offline-study.pdf`; edit `offline-study.tex`. Its research questions concern software state transitions, localhost timing and declared synthetic workloads. No live participants, powered camera, physical rover tests or real messages are required for its scoped claims. Physical testing is optional future validation, not an unfinished requirement of this study.

Run `laptop-test/.venv/Scripts/python.exe laptop-test/offline_policy_study.py` from the repository root to reproduce the new study. The synthetic runner requires no photos, model weights, camera configuration or private face gallery. It saves `experiments/offline-policy-study.json`, including 144 policy/parameter rows, Monte Carlo intervals, six control-fault classes, deadline boundaries and source hashes. Seed 4992026 generates 12,000 unique synthetic encounters, reused across four policies and three sampling intervals for 144,000 encounter-policy-spacing evaluations. Repeated invalid control states are coverage checks, not independent field trials or 600 distinct vulnerability types.

Compile `offline-study.tex` twice using `pdflatex -interaction=nonstopmode -halt-on-error -jobname=neural-rover-offline-study -output-directory docs/reports/publication docs/reports/publication/offline-study.tex` from the repository root. The current author order remains Jubayed Ahmed Sahel, then Fahad Hossain.

At nominal candidate-error probability 0.10 and 150-ms spacing, the default policy falsely confirms 35/1000 synthetic encounters under independent errors and 254/1000 under persistence 0.9. Wilson intervals in JSON quantify Monte Carlo uncertainty only. No simulated rate is presented as real biometric accuracy. Before submission, broader literature comparison, novelty assessment, independent reproduction and contributor agreement remain appropriate.

The remaining sections below document the **earlier direction** and the prior regression/timing run. `main.tex`, `main.pdf`, `neural-rover-paper.pdf` and the physical checklist are historical deliverables, superseded by the offline study.

The paper is framed around the project's operating policies and measured evidence. It is not tailored to the supervisor's research interests. Author order in the working draft is Jubayed Ahmed Sahel, then Fahad Hossain; the complete author/contributor list remains subject to contribution review.

## Current deliverables

- `neural-rover-paper.pdf`: revised research draft including the 6 December 2026 software experiments.
- `main.tex`: editable source of that revised paper.
- `field-experiments.pdf` and `field-experiments.tex`: equipment, participants, measurement procedures, trial counts, and event-log requirements for remaining experiments.
- `experiments/software-results.json`: measured timings, category outcomes, temporal traces, runtime information, and fixture/model hashes.
- `experiments/regression-tests.txt`: complete successful 57-test regression log. Telegram text in this log comes from mocked senders.
- `../../../laptop-test/publication_experiments.py`: reproducible runner, relative to this directory.

The previous `main.pdf` is an earlier draft. It could not be overwritten because another process held it open; use `neural-rover-paper.pdf` for the current version.

## Reproduce software experiments

From the repository root in PowerShell:

```powershell
Set-Location laptop-test
.\.venv\Scripts\python.exe publication_experiments.py
```

Use the project's Python 3.12 environment under `laptop-test/.venv`, not the separate root `.venv`. The latter lacked websocket-client during the initial attempt. No dependencies were changed to obtain the reported run.

The runner loads cached, hash-verified models and the existing public fixtures under `tmp/face-smoke`. It does not download them, load the private face gallery, contact physical devices, or send real messages. It runs the application tests, 30 lease-expiry and 30 explicit-stop trials over an actual localhost WebSocket, one missing-pong fault trial, six deterministic temporal-policy sequences, and 24 processing calls per public-image condition after warm-up. Results overwrite the two experiment output files; preserve a dated copy before another measurement run if you need both runs. Model-call timing varies with host load and orientation scanning.

From the repository root, compile the paper twice to resolve citations:

```powershell
pdflatex -interaction=nonstopmode -halt-on-error -jobname=neural-rover-paper -output-directory docs/reports/publication docs/reports/publication/main.tex
pdflatex -interaction=nonstopmode -halt-on-error -jobname=neural-rover-paper -output-directory docs/reports/publication docs/reports/publication/main.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory docs/reports/publication docs/reports/publication/field-experiments.tex
```

## Interpretation

All 57 regression tests passed in the recorded project-environment run. Lease expiry produced software STOP receipt at median 430.385 ms and p95 435.560 ms over 30 trials. Explicit stop produced median 0.108 ms and p95 0.134 ms over 30 trials. These are local software command timings, not browser, radio, firmware or mechanical stopping measurements. The missing-pong observation has only one trial.

The eight fixture conditions produced 192 dependent model-processing calls, using two source identities. Darkness and blur triggered quality rejection; a different fixture was classified Unknown. Repeated transformed versions of enrollment imagery do not establish held-out recognition accuracy. Six scripted temporal sequences demonstrated suppression of transient labels, reset on unknown/poor input, and failure to reject a persistent wrong candidate.

The physical protocol specifies a feasible pilot target rather than a proven sufficient sample size. Participant/session separation, unknown identities, policy ablations, uncertainty reporting, physical stopping, actual phone delivery, and sustained all-device runs still need to be completed before submission.
