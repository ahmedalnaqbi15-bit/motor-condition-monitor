# Test plan and log

Types: N = normal data, B = boundary data, E = erroneous data.
Levels: unit, integration, system, performance. Raw output is in `test_logs/`.

Run 1 = `run1_first_run.txt` (T01 to T28), run 2 = `run2_system_tests.txt` (all
tests), run 3 = `run3_final.txt` (all tests after the corrections).

The logs were made on Windows with Python 3.13. On 29 December 2026 all tests were
repeated for N4 and passed on Windows with Python 3.10 and 3.14 and on Ubuntu 24.04
with Python 3.10, 3.12 and 3.13.

| ID | Req. | Level | Type | Test data | Expected result | First result | Run 3 |
|----|------|-------|------|-----------|-----------------|--------------|-------|
| T01 | R1 | unit | N | three rows, two motors | rows grouped by motor | pass | pass |
| T02 | R11 | unit | E | file does not exist | message "was not found" | pass | pass |
| T03 | R11 | unit | E | no vibration column | message names the column | pass | pass |
| T04 | R11 | unit | B | empty file; header only | message, no crash | pass | pass |
| T05 | R1, R11 | unit | E | bad date, no motor id, short row | rows skipped, good row kept | pass | pass |
| T06 | R11 | unit | E | binary file | message, no crash | pass | pass |
| T07 | R2 | unit | E | blank, ERR, nan, inf | treated as missing | **fail** (nan, inf): D2 | pass |
| T08 | R2 | unit | N | three good readings | unchanged | pass | pass |
| T09 | R2 | unit | E | equal time stamps | first kept, 1 counted | pass | pass |
| T10 | R2 | unit | B | -20, 200, -20.1, 200.1, -999 °C | valid, valid, then impossible | pass | pass |
| T11 | R2 | unit | N | 50, gap, gap, 56 | filled with 52 and 54 | pass | pass |
| T12 | R2 | unit | B | gap of 5; gap of 6 | filled; left empty | pass | pass |
| T13 | R2 | unit | B | gap at start and end | left empty | pass | pass |
| T14 | R2 | unit | E | rows in reverse order | returned in time order | **fail**: D3 | pass |
| T15 | R3 | unit | N | 2, 4, 6, 8 | mean 5, std 2.582, trend 120/h | pass | pass |
| T16 | R3 | unit | B | one reading | std 0, trend 0 | pass | pass |
| T17 | R4 | unit | B | 60, 70, 70.1, 80, 80.1 °C | Normal, Normal, Warning, Warning, Alarm | **fail** (last three): D1 | pass |
| T18 | R8 | unit | B | 1, 2, 3 readings at 85 °C | Warning, Warning, Alarm | pass | pass |
| T19 | R4 | unit | B | above limit until the last row | Alarm | **fail**: D1 | pass |
| T20 | R4, R5 | unit | N | 81, 85, 82 °C | one event: 3 readings, peak 85 | pass | pass |
| T21 | R4 | unit | E | sensor with no data | Warning, not Normal | **fail**: D4 | pass |
| T22 | R12 | unit | N | 50 to 60 °C, 1 °C per minute | 80 °C in 20 minutes | pass | pass |
| T23 | R12 | unit | B | flat, falling, scattered, past limit, two points | no estimate | pass | pass |
| T24 | R10 | unit | N | save, then load | settings equal | pass | pass |
| T25 | R10 | unit | E | warning not below alarm, 0, negative, nan, inf, text, True | rejected | pass | pass |
| T26 | R9 | unit | N | M06 rated 12 A | 10.8/12 for M06 only | pass | pass |
| T27 | R10 | unit | E | six damaged JSON files | clear error | pass | pass |
| T28 | R10 | unit | E | no configuration file | clear error | pass | pass |
| T29 | R6 | integration | N | line 2 sample | text, CSV and 2 charts written | pass | pass |
| T30 | R3, R6 | integration | N | line 2 sample | CSV values equal the results | pass | pass |
| T31 | R6 | unit | E | motor id "../M01" | path characters replaced | pass | pass |
| T32 | R1 | integration | N | one motor in two files | readings joined | pass | pass |
| T33 | R1 to R4, R8, R9 | system | N | both sample files | status of all six motors as designed | pass | pass |
| T34 | N5 | system | N | line 1 sample | file bytes unchanged | pass | pass |
| T35 | R5 | system | N | line 1 sample | alarm and cleaning entries in log | pass | pass |
| T36 | N1 | performance | N | 10,080 rows | under 2 seconds | pass | pass |
| T37 | R7, N2 | system | N | menu choices 1, 5 | next step named, summary shown, reports written | pass | pass |
| T38 | R7, R10, R11 | system | E | eight wrong menu inputs | message, menu continues | pass | pass |
| T39 | R4, R7 | system | N | M01 limits lowered to 40/50 °C | M01 becomes Alarm | pass | pass |
| T40 | R9, R10 | system | N | change, save, load limits | values kept | pass | pass |
| T41 | R11 | system | E | wrong file on command line | exit code 1, message | pass | pass |
| T42 | R12 | unit | B | rise of 0.06 °C per hour | no estimate | **fail**: D5 | pass |
| T43 | R1, R11 | integration | E | time stamps with and without zone | both rows used | **fail**: D6 | pass |

## Defects

| ID | Found by | Fault | Cause | Correction |
|----|----------|-------|-------|------------|
| D1 | T17, T19 | A motor still above a limit at the end of the file was shown as NORMAL | `find_runs` stored a run only when a lower reading followed | store the open run after the loop |
| D2 | T07 | "nan" and "inf" were used as readings | `float()` accepts both words | check with `math.isfinite` |
| D3 | T14 | Rows stayed in file order | no sort before the gaps were filled | sort by time stamp |
| D4 | T21 | A sensor without data was shown as NORMAL | wrong default status | return WARNING |
| D5 | T42 | A healthy motor got a prediction 94.6 hours ahead from 8 hours of data | no maximum | limit of 24 hours |
| D6 | T43 | The program stopped with TypeError | time stamps with and without a zone cannot be compared | drop the zone |

## Beta test

The tester acts as the technician and does these tasks. Record wrong menu choices and
comments.

1. Find out which motors on line 1 need attention.
2. Open the chart of the motor with the highest vibration.
3. Lower the temperature alarm limit to 75 °C and repeat the analysis.
4. Choose a file from `data/invalid` and explain what the message means.

Tester: Mohammed, 29 December 2026.

First trial. Menu choices: 2, 1 (file 1), 1 (file 2), 0. The tester did not see that
choice 5 starts the analysis and reported that the program did not work. No task was
completed. Change: the program now shows "Files chosen. Enter 5 to analyse them." (T37).

Second trial, after this change. The tester had received a list of the inputs before it.

| Task | Result |
|------|--------|
| 1 | completed with choices 1, 1, 5: M02 and M03 ALARM, M04 WARNING |
| 2 | charts written; it was not recorded whether one was opened |
| 3 | not completed: 70 was typed as the sensor name, message "unknown sensor: 70" |
| 4 | not completed: 5 was typed as the file, message "not a listed number or a file" |

Change: an unknown sensor name is now rejected before the limits are asked for (T38).
Still open: the program accepted a rated current for motor "55", which does not exist.
