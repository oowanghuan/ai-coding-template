# Assembled local synthetic console — source and runtime evidence

The actual product entry `framework/lite/console_fixture_app.py` at commit `a0de05eaf0ae19e4a94257cc462ab6233098e56a` passed a separately reviewed Linux container run and an independent replay: **11 application unit cases and two native Chromium user journeys**. Repeated runs of the same cases are not additional coverage.

The browser used the original HTTP server, native fetch and DOM controls to draft/register a document task, confirm its existing finite synthetic authorization, execute the fixed Linux worker, submit/release/export, and read quality records marked unverified. A second journey closed and reopened the original application and browser, preserving the same request, decision, Store and delivery bytes without renewing authorization or rerunning the worker. Screenshots and original records are preserved.

- [Source-only review](source-independent/): the earlier scoped review before execution.
- [Runtime history and failure diagnosis](runtime/README.md): R1/R2 browser failures, R3 product success with screenshot-transfer failure, and complete R4 author/independent results.
- [Independent runtime conclusion](runtime/reviews/final/REPORT.md): exact source/controller/input pins, domain observations, individual case records and limitations.
- [Actual author screenshot](runtime/passed/author-r4/product-exported.png) and [independent screenshot](runtime/passed/independent-r4/product-exported.png).
- [Runtime raw-to-public hash manifest](runtime/FILE-MANIFEST.json). This directory's FILE-MANIFEST.json hashes every published artifact; nested manifests describe their own dated source/export sets.

R4 used the exact cached image with UID 65534, readonly root, no host mounts or published ports, network-none plus internal loopback, cap-drop and no-new-privileges, 1 CPU, 512 MiB memory/swap limit, 256 PIDs, 64 MiB shared memory and 128 MiB temporary storage. All 39 preflight checks and all 67 frozen input hashes were verified. Chromium's inner sandbox was disabled; the separately reviewed whole-container boundary applies. Both inner application cleanup and exact container/seed/derived-image cleanup passed. This is a disposable test deployment, not an installed persistent user website.

The screenshot also exposes a remaining integration issue: the upper snapshot panel remains unloaded/disconnected while the lower task panel is connected to the actual synthetic project. A unified live projection remains to be implemented. Real provider/Codex task execution, independent collector/Gate acceptance, physical Ubuntu deployment, local persistent hosting and final V4/Issue #15 delivery are not established here. Synthetic grant/budget values are fixture data, not new Owner authorization.
