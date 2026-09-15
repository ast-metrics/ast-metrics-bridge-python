# Release tag of the analyzer this bridge downloads. It is pinned rather than
# resolved to "latest", so that a locked requirements file gives a reproducible
# analysis. The release pipeline of ast-metrics/ast-metrics rewrites this line
# on every release: keep the shape `PINNED_VERSION = "vX.Y.Z"`.
PINNED_VERSION = "v0.43.1"
