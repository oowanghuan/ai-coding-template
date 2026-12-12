# SOURCE follow-up — INGRESs observed timestamp

REVISE before runtime. The author identified, and this reviewer independently confirmed, that commit 33b60f8 compares two entire Store.inspect observations. Store.inspect includes a fresh observed_at timestamp, so unchanged state can be rejected across a second boundary. The earlier SOURCE-only report remains as historical review, not a runtime admission. The frozen 54-method R1 package has not been admitted or run by this reviewer.

A narrow correction must compare the stable original state and separately reject current consistency errors. Deterministic tests should allow timestamp-only change and still reject real state drift. No authority check should be relaxed.
