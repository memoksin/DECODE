# DECODE demo guide

**Start with [the two reference paths](sta/trending_paths_code_a.json) and [one recorded session](analysis/analyze_session.py).** The question is whether a Developer's reading order resembles that of novice or experienced programmers. The Interviewer runs the session. The Developer reads one Java snippet.

## Follow the two branches

| Step | Open | What to show |
|---|---|---|
| 1 · Offline | [Reference readers](dataset/batch_fixations.py) → [3×3 grid](sta/convert.py) | Peitek data, one row per fixation. Out-of-image points are dropped by default. |
| 2 · Offline | [W4A STA](sta/sta_w4a.py) → [tolerance selection](sta/tolerance_sweep.py) → [save_paths](sta/predict.py) | Build a path for each group and snippet. Six consecutive B fixations count as six, with their durations. |
| 3 · Saved paths | [A · LengthOfLast](sta/trending_paths_code_a.json) · [B · InsertSort](sta/trending_paths_code_b.json) | These JSON files are the reference models. No STA training runs during an interview. |
| 4 · Meeting | [Room entry](web/decode.js) → [Interviewer](web/interviewer.js) · [Developer](web/session.js) | [Consent](web/consent.js), [calibration](web/calibration.js), [code](web/code.js), final check and [recording](web/recording.js). |
| 5 · Server | [DecodeSessions](server/Decode.js) → [analyse](analysis/analyze_session.py) | When the video is ready, save the event timeline and queue analysis if enabled. |
| 6 · Webcam | [L2CS](analysis/gaze.py) → [calibration](analysis/calibration.py) → [I-DT](analysis/idt.py) → [AOIs](analysis/code_grid.py) | Map gaze to page coordinates, check error before and after reading, then use the panel bounds at each fixation. |
| 7 · Compare | [predict](sta/predict.py) → [classify](sta/compare.py) | Collapse repeats for the comparison string. Calculate Levenshtein similarity to both paths. A tie gives an undecided result. |
| 8 · Report | [HTML template](analysis/report.html) → [PDF and email](server/Decode.js) | Show the two similarities and the reliability warning. A similarity percentage does not measure classification accuracy. |

## Decisions and limits

- The current runtime uses L2CS. The [gaze-nc experiments](../docs/dec-115-bas-pozisyonu.md) and [standalone video demo](../docs/dec-70-video-demosu.md) are separate. The standalone page has its own recording format and reliability rules.
- The saved paths use the Python 3 W4A adaptation. See [group similarities](../docs/dec-67-trending-path.md) and [held-out classification](../docs/dec-102-leave-one-out.md). The upper-edge rule is still under review. Results vary by snippet and rule.
- The 2° reliability limit is provisional. Missing validation or a changed window can also flag a result. See [session evidence and limitations](../docs/dec-70-mirotalk-entegrasyon.md).

## Local setup

Use the repository root. For a quick rehearsal without a camera or weights, run:

```sh
python src/sta/predict.py AAEI
uv run --no-project --python 3.12 --with numpy==1.26.4 python src/analysis/analyze_session.py --test
```

The first command scores a short example. The second tests synthetic gaze. Neither measures real-world accuracy.

For a recording, install the environment with `uv sync --locked --project src/analysis --python 3.12`. Put `l2cs_gaze360_resnet50.safetensors` from [py-feat/l2cs](https://huggingface.co/py-feat/l2cs) in `src/analysis/models/`. Existing installations can still use the weights in `experiments/dec-45/models/` and the server falls back to its old Python environment if needed. `DECODE_PYTHON` overrides the interpreter.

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
