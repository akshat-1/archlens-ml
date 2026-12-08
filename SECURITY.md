# Security

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub:
[**Report a vulnerability**](https://github.com/akshat-1/archlens-ml/security/advisories/new).
Do not open a public issue. Fixes go into the next release, and the advisory credits you unless
you prefer otherwise.

Only the latest release is supported.

## What ArchLens trusts, and what it doesn't

**Tier 1 never runs your code.** It parses source files with Python's `ast`. Static reports,
`archlens view` and `archlens ci-diff` (which defaults to Tier 1) are therefore safe on code you
don't trust, such as pull requests from forks.

**Tiers 2–4 import and run the model's code**, in a separate worker process inside the Python
environment you configured. Only use them on code you would run yourself.

**Checkpoints** (`.pt`, `.pth`, `.ckpt`) are loaded with `torch.load(weights_only=True)`. A
pickle that needs arbitrary classes is refused unless you explicitly allow unsafe pickles for
that file. Prefer `.safetensors`.

**The local dashboard** (`archlens inspect`, `demo`, `new`) is a web server on `127.0.0.1`. It
can read files in the repo, list folders for the file picker, write edits and start workers.
Any web page you visit can also send requests to `127.0.0.1`, so the server protects itself in
two ways:

- **Host check.** It answers only requests addressed to `localhost`, `127.0.0.1` or `::1` (or
  the `--host` you chose). This stops DNS rebinding, where a site points its own domain at your
  machine.
- **Write check.** It refuses state-changing requests unless they carry the dashboard's
  `X-ArchLens` header and don't come from another site's Origin. A browser can't add that header
  to a cross-site request without a CORS preflight, and ArchLens never approves one.

`--host 0.0.0.0` makes the dashboard reachable from your network and turns off the Host check
(changes still need the header). Anyone who can reach the port can then read the repo and start
analyses. To use ArchLens on a remote machine, keep the default and use an SSH tunnel
(`ssh -L 8765:127.0.0.1:8765 host`).

**Static report sites** (`archlens view --static`) contain the graph, the results and the source
files the graph links to. Publish them only for code you are allowed to share.
