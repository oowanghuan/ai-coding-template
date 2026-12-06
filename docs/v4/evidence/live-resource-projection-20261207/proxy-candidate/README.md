# Fixed read-only resource projection proxy candidate

SOURCE ONLY; 21 prepared tests, zero executed in this revision. No installation, service restart, volume change or expiry renewal occurred.

The proxy is copied from the exact running baseline `82758777a7a488175dc5da3356e08dbfae23b85352d53c57765e98fe5078bb11`. Its only product delta adds `resource-status` to READ and requires its payload to be exactly an empty object. Existing Host, Origin, bearer, framing, size and response checks remain unchanged. The browser cannot supply resource identifiers, actor, path, command or credentials through this route.

Original ten proxy tests and five hosting contract tests are retained. Six new fake-I/O tests cover unchanged empty-payload forwarding, payload rejection, security/framing guards, forward failure, response loss, and preservation of a prior mutation-unknown stop. Read failures invoke none of begin/delivered/uncertain, cannot clear an existing mutation unknown, and do not automatically retry. A later explicit read in the forward-failure test is a separate request. These prepared tests are not actual HTTP/timeout/recovery evidence.

`SOURCE_BINDING.json` pins each source and counts the prepared methods. `hosting.py.txt`, `serve-fixture.py.txt` and `test_hosting_contract.py.txt` are exact original validation fixtures. The hosting fixture deliberately still pins the old proxy; it is not an upgrade controller. A reviewed future execution package must bind these candidate bytes, and any service upgrade needs its own exact reviewed lifecycle. The original hosting candidate directory, private promoted files and running instance remain untouched.
