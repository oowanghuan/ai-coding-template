# Fixed runtime inventory failure

The original once-only read returned exit2 (18:04:17.606899–18:04:25.599331UTC). Exact sender/source/review and transmitted8094 source bytes match. stdout1102 bytes and empty stderr match their hashes, both EOFs were observed, no truncation or client cleanup error occurred. No retry or remote effect was performed in this review.

The inventory stopped on the existing32MiB per-file limit for /usr/lib/x86_64-linux-gnu/libLLVM.so.21.1. The observed partial counters are1802 entries/48,589,647 library bytes; they are not a complete inventory. LLVM's exact size and whether any required runtime component links it were not observed. Both original Python/bwrap binary hashes match. Five fixed roots were absent_unverified at observation time; this is not global-unused or later-state proof.

The reviewed production outer launcher and inner checker both mount the entire multiarch library tree; the manager inventories the same tree. Omitting LLVM from the inventory without changing those mounts would leave unreviewed mounted bytes. Increasing caps is not justified by this failure alone. No active checker registration/window or installation exists from this read, and no checker runtime admission follows.
