# Security

Use fictional labels in local files you control. This tool does not need
credentials, fetch documents, or run commands from input. It is not a sandbox.
Keep the files in a local directory only you can modify. Another process
could replace a file between the safety check and the read.

## Reporting a vulnerability

We review reports against the latest release. Before the first release,
use the default branch. For a local copy, identify the commit if known.

To report a vulnerability privately, use GitHub's "Report a vulnerability"
option when available. Otherwise, email Reg Saddler at reg@differencetheory.com.
Keep sensitive details out of public issues.

Include the affected version, Python version, expected and actual behavior,
and the impact. For a parser issue, send the exact command and the smallest
fictional input that reproduces it.
If the failure is intermittent, tell us which runs pass and which fail.

Do not send credentials, personal records, private logs or sensitive screenshots.
