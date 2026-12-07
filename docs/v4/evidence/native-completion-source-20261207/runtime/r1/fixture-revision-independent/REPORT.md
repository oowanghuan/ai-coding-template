# Fixed Python fixture path correction — SOURCE GO

The four exact test files in review.json narrowly replace the literal symlink path with str(Path(sys.executable).resolve(strict=True)), consistently across executor argv, binary hash pins, pin-tamper test key and injected launch comparisons. The intended runtime has a fixed, independently inspected /usr/bin/python3 entry; this is not PATH-based program selection.

All original methods and assertions remain. No product source or regular/non-symlink guard is weakened. The original failed 140-case attempt, 37 errors, bounded raw tracebacks and successful scoped cleanup remain preserved; the old independent slot stays unused.

Review used only source/AST/hash/Git reads: zero candidate imports/executions. This SOURCE GO does not authorize the revised run until its complete input/controller/domain package is separately reviewed.
