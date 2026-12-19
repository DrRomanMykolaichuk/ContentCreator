# ContentCreator 1.0: фінальний аудит / Final audit

The catalogue has 60 distinct IDs. Release verification compares the complete
set of live IDs with the registry, not just the headline count. Each format
has a UK/EN demonstration, a bilingual reusable skill, and two exports per
language: one-file HTML and SCORM 1.2. Each example uses synthetic material.

## Reproduce

```sh
python tools/catalog.py
python -m unittest discover -s tools
python tools/build_site.py
python tools/check_site.py
python tools/redteam.py
python tools/check_final_visual.py .
python tools/check_final_response.py
python tools/check_final_sim.py
python tools/check_final_project.py .
python tools/check_final_group.py .
python tools/check_wave3_media.py
python tools/check_wave3_reading.py
python tools/check_lab_adaptation.py
```

Browser checks require Chromium and Python Playwright; use `CHROMIUM_PATH` for an
installed executable. Authoring checks also use Node.js 18+, PyYAML and lxml.
Record the merge SHA and the GitHub Pages verification separately from this
local audit.

## Cases that can reveal false positives

| Case | Required result |
| --- | --- |
| E2 changes the data behind the experiment | The localized conclusion agrees with the two recorded controlled trials. |
| P4 jumps past the last scene before prediction | Reveal remains gated; the first prediction is preserved across mocked resume. |
| A4 selects a transitive, but not direct, predecessor | The direct-predecessor set is rejected with specific feedback. |
| A6 passes north | The same scene projects through 359° → 0°, and a station is counted only once. |
| Q3 omits one response or deliberately declines all | Omission is not an explicit decline; incomplete draft and resumed state agree; the SCO sends no grade. |
| T3/T4/E3 check a workflow, program or trajectory | An unvalidated workflow cannot publish; only a valid order runs; two policies are compared against the same arrivals. |
| F1/F3/K3 complete an artifact | A matched pair must be explained, the puzzle has one solution, and a project draft must be complete but is not graded. |
| G1–G4 prepare work for other people | The offline artifact must be ready; it is not evidence a peer, team, facilitator or course acted. |

Mock SCORM measures the package’s API calls, state, suspend/resume, and status.
It does not establish behavior of a specific LMS, gradebook, report, anonymity,
or live collaboration. The browser and authoring regressions are distinct from
the 240-generation research benchmark and do not measure learning outcomes.
