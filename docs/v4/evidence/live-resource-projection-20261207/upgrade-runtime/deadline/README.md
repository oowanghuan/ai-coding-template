# Original deadline terminal observation

Observed 2026-12-06T23:42:21Z, using readonly Docker metadata, exact original journal/exit receipt, fixed PID observations and a listener query. No hosting entry was run and no grant or service was renewed.

The existing supervision tool session 32039 exited **0** (chunk c97fa1). Docker reported new container `2e156e22871441cf863842bd634bc9a9db583e96873871e4297edd6ee31f28f9` stopped with PID0 and exit0 at **23:40:58.044128387Z**, matching the original 23:40:58Z deadline. The original predecessor remained stopped. Only these two stopped containers remained attached to the preserved original volume.

Old writer PIDs4763/5160 and upgrade controller98949 were absent. TCP18743 had no listener. The terminal journal had state=stopped, container_stopped=true, no pending effect/relay, and no unknown files. The private raw metadata streams are retained with hashes here; public terminal observations and unchanged original exit receipt are included.

This closes the previously unobserved normal deadline stop only. It does not test real lost response, arbitrary hostile writers, provider quota recovery or general execution recovery. The earlier running snapshots and independent reports retain their dated facts. The private URL previously delivered is no longer a running service entry.

[Independent fresh terminal observation](independent/REPORT.md) separately confirmed Docker stop, original volume attachments, absent writer PIDs and closed port.
