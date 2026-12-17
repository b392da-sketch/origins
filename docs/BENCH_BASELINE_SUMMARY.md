# Scale benchmark

Targets (approved 12 December 2026, for 10 million people): at most 15 s a simulated year, 8 GB peak, 300 s restore plus save, and at most 10% growth over 5,000 years of history. These worlds have the people shown below (at most about 6.5 million): the figures are measured at those sizes; the 10-million figure is not measured here. Restore is from a cold file cache; save is timed as the gate's worker saves.

Peak memory is the highest of restore, run and save; the replay verification afterwards is shown apart and is not part of the target.

| Fixture year | People | Bands | Events | Runs | s a year (median; runs) | Peak GB (restore/run/save; verification) | Restore + save s | Meets |
|---|---|---|---|---|---|---|---|---|
| 9,103 | 5,015,699 | 36,917 | 8,501,033 | 3 | 47.89; 48.60, 47.89, 36.01 | 7.30 (6.75/7.18/7.30; 7.55) | 469 | speed no, memory yes, restore+save no |
| 11,191 | 6,439,945 | 49,482 | 23,581,388 | 3 | 56.27; 60.28, 56.27, 54.27 | 15.14 (14.77/14.78/15.14; 15.12) | 988 | speed no, memory no, restore+save no |
| 13,643 | 6,473,320 | 48,809 | 43,436,846 | 3 | 64.54; 64.54, 68.14, 60.00 | 15.22 (15.20/15.22/15.04; 15.55) | 1854 | speed no, memory no, restore+save no |

**Growth with history (projection):** from year 11,191 to 13,643 (2,452 years; bands 49,482 and 48,809), time a year changed by +14.7%, against a bound of 4.8% for this separation; projected over 5,000 years at a constant proportional rate: +32.3% (target at most 10%): does not meet. Similar band counts are not identical workloads.

Checks (roster, one code and window per fixture, memory intervals, reopening, identical end states including the complete history and fixed explanations): all passed.

Code timed: fdd20eb66ac98843aa46aa03f085462d1966d20a. CPUs: AMD EPYC 7763 64-Core Processor; AMD EPYC 9V45 96-Core Processor; INTEL(R) XEON(R) PLATINUM 8573C; Intel(R) Xeon(R) 6975P-C.

Parameter values are tunable starting values (params.py), not facts.
