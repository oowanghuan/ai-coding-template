# Independent dpkg identity-conflict revision review

**SOURCE GO**, limited to the two-file incremental repair at `040f6abb7509837915cfc2c4029da0d375588b20` for Advisor event 7465475546. Reviewer: `/root/independent_issue15`.

The collector now retains every selected Package identity encountered in the paragraph before the last field can overwrite it. A duplicate selected field marks all named targets `unknown/malformed_metadata` and adds them to `seen`. A later valid paragraph cannot clear this conflict; an earlier valid paragraph is explicitly replaced by unknown when the ambiguous paragraph is encountered. This covers target/non-target order, multiple target identities and repeated identical names. The new ambiguity method prepares 12 combinations of name and paragraph order; the second new method preserves missing semantics for a clean unrelated database.

The exact diff and surrounding control flow were independently read, hashes matched Git/current bytes, and both files passed stdlib AST parsing. The suite now contains **21 prepared methods, 0 run for this revision**. No candidate import or execution occurred. No unresolved finding remains within this narrow repair.

Prior 19-method runtime evidence remains attached to its original source and is not relabelled as validation of this new revision. The forthcoming 21-method/3-CLI validation requires its own exact package review and actual results. This review does not claim complete Debian metadata parsing, installation or Worker admission, and does not modify the separately frozen browser package.
