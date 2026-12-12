# Independent R4 screenshot transport review

**GO for one author-r4 run**, exact controller `9ad426d703812fff8f35d591f26d3e38d49a0f82de748e86692b92a7ff9f888e`, manifest `a89f3173fa13176b20929617710d69c8742e26eca46bc918253c1ff3877e1c95`. Only the harness screenshot transport changes among 67 inputs.

R3 genuinely passed 11 app tests and both native product journeys, but the complete controller failed because its post-stop Docker copy could not retrieve a tmpfs screenshot. R4 emits the real PNG before shutdown as one bounded stdout record, then validates exact five fields, fixed filename, integer byte size, strict bounded base64, PNG magic and hash against the unchanged final receipt. The host performs an exclusive write to its fixed evidence filename; it does not extract or execute candidate data.

Original assertions, product source, PID256 and all other resources/isolation/cleanup remain unchanged. The aggregate4MiB bound is retained; overflow remains failure. Prior operations remain immutable. Review used static text/diff/hash/AST, no new execution. This approves one finite author run, not deployment or independent-run success.
