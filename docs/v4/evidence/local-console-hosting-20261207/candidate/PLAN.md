# Fixed local console hosting — SOURCE ONLY

This is an unexecuted operational candidate. No service, container, volume or
host-side candidate import was performed while preparing it. `hosting.py.txt`
now binds the 63-file input package from exact product `a0de05e` using manifest
`e3eb950871a4006958f0b358b3df72dad990a82797fcf8fe4183c4dffb96f124`. The original
unbound SOURCE manifests are retained; no runtime promotion or execution occurred. A hash
assignment is input binding, never permission or proof of isolation.

The Owner has requested that Project Lead assemble the usable local website.
This package implements that local synthetic scope; it does not authorize a
live provider, deployment to another host, production, extra fees or acceptance.

## Composition

| File | Role |
|---|---|
| `hosting.py.txt` | Trusted outside-repository `prepare`, `start`, `stop`; exact Docker dependencies, original identities, bounded calls and lifecycle journal |
| `loopback-proxy.py.txt` | Trusted host stdlib listener on **127.0.0.1:18743 only**; fixed routes and bounded single-request forwarding |
| `loopback-client.py.txt` | Read-only container helper; one request from stdin, one connection to **127.0.0.1:18743 only**, no candidate import |
| `container-preflight.py.txt` | Existing Linux preflight adapted for the exact frozen app input and one owned `/data` volume |
| `serve-fixture.py.txt` | PID 1 fixed application composition, reached only after preflight; startup mode supplied once through the trusted attached pipe |
| `test_loopback_proxy.py.txt` | Ten prepared fake-I/O cases; no sockets/Docker/browser; **NOT_RUN** |
| `test_hosting_contract.py.txt` | Five prepared runpy/seed-identity guard cases; no app or Docker execution; **NOT_RUN** |

The actual website remains the original `open_synthetic_app` / `ConsoleServer`.
The server still binds its own loopback. No port publishing, network attachment,
Host/Origin rewriting, CORS expansion or browser-supplied command/path is needed.
Host and container use the same exact port. The host relay uses the pinned Docker
CLI with clean configuration and exact `exec -i CID /usr/bin/python3 -I -B -S
/input/loopback-client.py`. HTTP bytes travel on stdin; they never become argv.
Unrelated localhost cookies, proxy credentials and referrer data are not forwarded.

## Fixed domain and persistence

Preparation copies only the frozen package plus a fixed `/data/.volume-marker`
into a never-started seed derived from the already cached exact image. `docker cp
-a` preserves the archive's ownership inside that seed; it does not change host
permissions. The committed image has exactly one additional layer. The runtime
has a read-only root, network `none`, UID/GID 65534, no capabilities, no new
privileges, 1 CPU, 512 MiB RAM/swap, 64 PIDs and bounded temporary filesystems.
The only added mount is the controller-owned Docker `local` named volume at
`/data`, with no driver options, host bind path or Docker socket mount.

The preflight must actually verify that volume copying retained UID/GID 65534,
mode 0700 and the fixed marker, then perform its bounded exclusive write probe.
Ownership-copy behavior is **not yet experimentally established**. Failure is a
blocker, not permission to chown the host, add caps or bypass the check.

The volume contains only the original fixture project, Store, install receipts,
startup decision and bootstrap provenance. These remain authority. The host
journal records deployment/transport observations and never represents task
acceptance. Neither stop nor restart deletes the volume, seed, image or original
container. Clean restart reuses the **same CID and volume** and sends only
`{"mode":"restore"}` to PID 1. The original 15-minute synthetic decision and
operation IDs remain unchanged. There is no automatic renewal or new fixture.

## Capability, delivery and unknown outcomes

`--log-driver=none` prevents Docker from retaining the attached capability output.
The host consumes that output through a bounded private pipe, returns the URL to
the local user once, and does not store it in its journal or command logs. The
operator must likewise not archive the `start` command's stdout. Request bodies,
headers, bearer values and exception text are not logged. Startup preflight facts
and journal states do not contain the capability.

Every potentially mutating forward records its action/body hash and sequence
before sending. A successful browser socket send is labelled transport delivery,
not user/model acknowledgement. A forwarding timeout, unknown response or browser
send failure stops the listener, preserves the original pending record and stops
the exact container. Killing the Docker CLI alone is never a container/worker
stop observation. The final container inspection is separate.

A retained unknown flag, unfinished journal publication, pending effect or pending
relay prevents `start`. There is deliberately no `reset`, `force`, automatic
restart policy or new-ID recovery. An unknown deployment needs trusted inspection
of the original container, Store, bootstrap inputs and journal; this package does
not manufacture reconciliation. Normal `stop` requests are scoped to the original
CID and start sequence and never steal the active host lifecycle lock.

## Exact review and validation still required

1. Review the frozen product/assets/helper inputs and bound controller bytes after
   assembled-app browser acceptance; source binding does not establish admission.
2. Review the entire newly added named-volume and host relay boundary independently.
   Previous no-volume/no-service runtime GO does not cover these additions.
3. Execute the ten socket/parser/unknown cases and five entry/seed guard cases in the
   separately frozen no-volume validation harness.
4. Verify actual localhost browser forwarding, inaccessible foreign origins,
   credential-header stripping, input/response limits, original volume ownership,
   clean stop/restart retaining original bytes, and unknown mutation fail-closed.
5. Only then hand the working local URL to the Owner. No usable URL or full
   frontend acceptance is claimed by this SOURCE package.
