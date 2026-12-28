# DECODE demo guide

**Start with [the two reference paths](sta/trending_paths_code_a.json) and [one recorded session](analysis/analyze_session.py).** The question is whether a Developer's reading order resembles that of novice or experienced programmers. The Interviewer runs the session. The Developer reads one Java snippet.

## Follow the two branches

| Step | Open | What to show |
|---|---|---|
| 1 · Offline | [Reference readers](dataset/batch_fixations.py) → [3×3 grid](sta/convert.py) | Peitek data, one row per fixation. Out-of-image points are dropped by default. |
| 2 · Offline | [STA with tolerance](sta/sta_tolerance.py) → [tolerance selection](sta/tolerance_sweep.py) → [save_paths](sta/predict.py) | Build a path for each group and snippet. Six consecutive B fixations count as six, with their durations. |
| 3 · Saved paths | [A · LengthOfLast](sta/trending_paths_code_a.json) · [B · InsertSort](sta/trending_paths_code_b.json) | These JSON files are the reference models. No STA training runs during an interview. |
| 4 · Meeting | [Room entry](web/decode.js) → [Interviewer](web/interviewer.js) · [Developer](web/session.js) | [Consent](web/consent.js), [calibration](web/calibration.js), [code](web/code.js), final check and [recording](web/recording.js). |
| 5 · Server | [DecodeSessions](server/Decode.js) → [analyse](analysis/analyze_session.py) | When the video is ready, save the event timeline and queue analysis if enabled. |
| 6 · Webcam | [gaze-nc](analysis/gaze_nc.py) → [calibration](analysis/calibration.py) → [I-DT](analysis/idt.py) → [AOIs](analysis/code_grid.py) | Calibrate the model with nine targets, convert millimetres to visual angles for I-DT and map each fixation back to the code panel. |
| 7 · Compare | [predict](sta/predict.py) → [classify](sta/compare.py) | Collapse repeats for the comparison string. Calculate Levenshtein similarity to both paths. A tie gives an undecided result. |
| 8 · Report | [HTML template](analysis/report.html) → [PDF and email](server/Decode.js) | Show the two similarities and the reliability warning. A similarity percentage does not measure classification accuracy. |

## Set up and run

| | Once, and after a pull that changes packages | Start |
|---|---|---|
| macOS | `scripts/macos/setup.sh` | `scripts/macos/run.sh` |
| Windows | `powershell -ExecutionPolicy Bypass -File scripts\windows\setup.ps1` | `powershell -ExecutionPolicy Bypass -File scripts\windows\run.ps1` |

Setup installs the missing programs, the packages and the gaze model (1.2 GB). On macOS the link is public. On Windows both people need Tailscale in the same network. Add `--local` to the start command for the same Wi-Fi.

## Invite with a link

`node src/server/open.js` starts the meeting server with a public link; `--local` keeps it in the same Wi-Fi; `--address=<Tailscale IP>` serves people in the same Tailscale network and needs no coturn (Windows). Open `http://localhost:3010/decode/open.html` on that computer, enter the Interviewer’s report address when prompted, press **Open session** and send the link. The Developer needs only a browser and a webcam. In the meeting the Interviewer presses **DECODE**, chooses the code and presses **Start**. Setup, room rules and limits: [DEC-86](../docs/dec-86-uzaktan-baglanti.md).

### Report delivery

The launcher enables recording and automatic analysis. It reads a private JSON object from `~/.config/decode/mail.json` on the server. Keep it outside Git with owner-only permissions (0600). Set `name` to the sender display name, `address` to the full Gmail address and `password` to a [Google app password](https://support.google.com/accounts/answer/185833). To change accounts, replace those three values and restart the launcher. Use secure input. Never paste credentials into chat or logs.

Check the address in the DECODE panel before **Start**. Keep the server running through analysis and SMTP acceptance. A missing configuration leaves the PDF on the server. Analysis, PDF and SMTP failures have separate messages. SMTP acceptance cannot confirm inbox delivery. There is no automatic resend or restart recovery.

Run `node experiments/dec-70/report-test.js --check-text` with Chrome, the analysis environment and pdftotext installed. Omit `--check-text` to check attachment bytes without extracting PDF text. The test uses synthetic gaze and a loopback SMTP sink.

## Decisions and limits

- Session analysis uses [gaze-nc](analysis/gaze_model.py) with ONNX Runtime on CPU. [DEC-115](../docs/dec-115-bas-pozisyonu.md) measured gaze agreement. This does not establish experience classification accuracy. The [standalone video demo](../docs/dec-70-video-demosu.md) still uses its experimental pipeline.
- The saved paths use the Python 3 port of STA_withToleranceLevel.py; accuracy follows the W4A code ([sta_w4a](sta/sta_w4a.py)). See [group similarities](../docs/dec-67-trending-path.md) and [held-out classification](../docs/dec-102-leave-one-out.md). For now, gaze outside the code image is dropped, in the dataset and in recorded sessions (supervisor, 26 Dec 2026); the rule will be discussed again. Results vary by snippet and rule.
- The 2° reliability limit is provisional. Missing validation or a changed window can also flag a result. See [session evidence and limitations](../docs/dec-70-mirotalk-entegrasyon.md).

## Local setup

Use the repository root. For a quick rehearsal without a camera or weights, run:

```sh
python src/sta/predict.py AAEI
uv run --no-project --python 3.12 --with numpy==1.26.4 python src/analysis/analyze_session.py --test
```

The first command scores a short example. The second tests synthetic gaze. Neither measures real-world accuracy.

The active Python checks live in [tests](../tests/). Existing `--test` commands and `python tools/check.py` run them without loading model weights.

### Session analysis

1. Run `uv sync --locked --project src/analysis --python 3.12`. The server uses that virtual environment unless `DECODE_PYTHON` overrides it.
2. Place the [gaze-nc weights](https://huggingface.co/kkrausse/gaze-nc) in `src/analysis/models/gaze-nc/` (model.json, kv.fp32.onnx, xattn.fp32.onnx and xattn.fp32.onnx.data). Keep the [model licence](https://huggingface.co/kkrausse/gaze-nc/blob/main/LICENSE.md) with the files. The model card specifies non-commercial use only.
3. Put MediaPipe Face Landmarker at `src/analysis/models/face_landmarker.task`. Existing DEC-115 installations can reuse both assets in `experiments/dec-115/models/kkrausse/`. Weights stay outside Git.
4. Run `uv run --locked --project src/analysis python src/analysis/analyze_session.py rec/X.webm` with the matching X.json. Set `--screen-inch` and `--distance-cm` for the device when known. Defaults are 15.6 inches and 60 cm. Screen dimensions are in CSS pixels. The calibration uses the nearest detected face to each usable dot midpoint and requires six usable dots out of nine. Validation is separate.

The new cache ends in `-gaze-nc.csv`. The yaw and pitch columns represent visual angles from the page centre. Use `--reuse` only with the original recording and events. Old L2CS caches are ignored. Historical scripts that need L2CS can use `uv run --project experiments/dec-45 ...`.

Use the [MiroTalk setup](../docs/dec-70-mirotalk-entegrasyon.md). Keep the full checkout. MiroTalk stays in [app/mirotalk](../app/mirotalk/), serves only [web](web/) at `/decode` for the integrated UI and loads [the controller](server/Decode.js). The recording and matching event JSON stay together in the ignored `app/mirotalk/app/rec/` directory. After moving from the old layout, restart the local server before the next session. Leave existing local recordings, configuration and dependencies in place.

For the optional container build, run `npm run docker:build` from `app/mirotalk` so Docker gets both source folders. The Node image alone has no Python gaze environment. Use local setup for analysis.

## Rebuild reference paths separately

Use [batch_fixations.py](dataset/batch_fixations.py) for the selected code. It still defaults to the local `experiments/dec-104/rec/` folder. To use a separate dataset location, pass `--rec` and `--out`. Pass its CSV to [convert.py](sta/convert.py) without `--merge`. Use 747×435 for Code A and 615×385 for B. Keep experimental files under an ignored `rec/` folder. For example, with Code A inputs:

```sh
python src/dataset/batch_fixations.py --rec src/dataset/rec --out src/dataset/rec/out
python src/sta/convert.py src/dataset/rec/out/fixations.csv --size "Code A=747x435" --out src/dataset/rec/tsv
python src/sta/predict.py --save src/dataset/rec/tsv --code Code_A --paths src/dataset/rec/paths-a.json
```

Check the input version, group sizes and generated paths before replacing either saved JSON. For Code B use `Code_B` and a separate output. Historical runs and alternative methods remain in [experiments](../experiments/).
