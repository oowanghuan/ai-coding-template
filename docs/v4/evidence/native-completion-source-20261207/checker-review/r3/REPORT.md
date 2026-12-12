# Expense checker R3 — summary correction SOURCE review

**Limited SOURCE GO** for the three exact inputs in review.json. Advisor event 7477743072 identified a real gap in R2: a sixth unverifiable outcome was counted as a complete observation by list length alone. R1/R2 records remain historical and are not rewritten.

R3 now requires exactly six outcomes, all passed or failed, before reporting observed. Any unverifiable outcome yields incomplete, including the sixth item. The new prepared comparison uses the same oracle and first five successful cases: final failed produces observed 5/6, while final missing trusted status evidence produces incomplete 5/6. Separate owned output directories preserve both attempts; assertions also cover the persisted report and original raw/status bytes. No expected result or case verdict is relaxed.

Only this aggregation predicate and one prepared method changed from R2. The oracle remains ff1a764b… original bytes. There are 24 prepared methods and zero executed tests/imports.

This does not grant runtime, bwrap/cgroup admission, writer-stop proof, Store acceptance or end-to-end native delivery. engineering_accepted=false remains explicit. An observed 5/6 report means six determinate observations, not all tests passed. The separate 53-method cgroup SOURCE verdict remains unchanged.
