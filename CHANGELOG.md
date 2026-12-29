# Change log

## Version 1.0.0 (29 December 2026)

The steps are listed in the order in which they were made. Each correction (D1 to D6)
was a separate step. The cause of each defect is described in `docs/test_plan.md`.

| Step | Change |
|------|--------|
| 1 | Add outline requirements and simulated sensor data |
| 2 | Add single-script prototype for R1 to R4 |
| 3 | Refine requirements after prototype review (R8 to R12, N1 to N5) |
| 4 | Add shared data classes and Status enumeration |
| 5 | Add validated alarm limits stored in JSON (R9, R10) |
| 6 | Add abstract Sensor class with three sensor types (R2) |
| 7 | Add CSV reader with plain-language file errors (R1, R11) |
| 8 | Add data cleaner with short gap interpolation (R2) |
| 9 | Add statistics, event detection and trend estimate (R3, R4, R8, R12) |
| 10 | Add unit tests for reading, cleaning, analysis and settings |
| 11 | Fix D1: keep a run that lasts to the end of the data (R4) |
| 12 | Fix D2: treat nan and inf as missing values (R2) |
| 13 | Fix D3: sort readings by time before gaps are filled (R2) |
| 14 | Fix D4: give a sensor without data the status WARNING (R4) |
| 15 | Add log file set-up (R5) |
| 16 | Add text, CSV and chart reports with a common interface (R6) |
| 17 | Add ConditionMonitor to connect the processing steps (R1 to R5) |
| 18 | Add technician menu and command-line options (R7) |
| 19 | Move the prototype to docs as the 'before' version |
| 20 | Add integration, system and performance tests |
| 21 | Fix D5: limit the prediction to 24 hours (R12) |
| 22 | Fix D6: drop time zone suffix so that time stamps can be compared (R1) |
| 23 | Add README, tool settings, CI workflow and final test log |
| 24 | Add design diagrams, test plan and defect list |
| 25 | Repeat the tests on Linux and on Python 3.10 and 3.14 (N4) |
| 26 | Update the versions used by the CI workflow and add this change log |
| 27 | Add the project folder to the pytest path, so that the CI workflow finds the package (N4) |
| 28 | Name the next step after files are chosen, because the first trial user did not find it (R7, N2) |
| 29 | Reject an unknown sensor name before the limits are asked for, found in the second trial (R7, R11) |
