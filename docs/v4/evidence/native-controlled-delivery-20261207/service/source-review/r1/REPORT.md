SOURCE REVISE: SVC-R1, external client output bounds.

The service LimitFSIZE property does not limit the external systemd-run client holding the same log descriptors. Post-activation polling leaves activation and cleanup writes without a hard bound. Fixed systemctl capture_output also buffers without a streaming cap, and the subsequent size rejection can prevent raw evidence preservation. Add bounded external capture/client limits and retain bounded raw streams with overflow/unknown metadata. No candidate code was imported or run.

The inspected identity policy correctly keeps an unbound partial unit unknown and refuses to adopt or stop another generation. Existing failed operation bytes remain separate. The dedicated service layout and requested properties still need exact runtime observation; neither this review nor 23 prepared tests proves systemd support, sandbox behavior, exec equivalence or a whole-writer fence.
