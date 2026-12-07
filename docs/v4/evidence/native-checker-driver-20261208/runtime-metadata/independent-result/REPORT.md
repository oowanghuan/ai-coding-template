# Metadata observation

Original once-only SSH returned exit0 with740,457 complete/untruncated stdout bytes and empty stderr. Source/controller/review/intent and raw hashes match. Recomputed metadata digest2d385df4 and counters:4015 entries,504,423,595 regular-file bytes. Exactly two files exceed original32MiB: LLVM138,567,144 and clang-cpp60,307,904 bytes. Total remains below1GiB.

No regular payload was read or hashed; binary expected_prior_sha256 is descriptive. Five roots remain absent_unverified at observation time. This supports only a separately reviewed two-path exact bounded hash correction, not a full inventory or checker admission. Original failed hash attempt remains unchanged; no retry or remote effect was performed here.
