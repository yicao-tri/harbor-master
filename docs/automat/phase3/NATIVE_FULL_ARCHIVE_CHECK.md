# Actual native full author archive qualification

On 2026-11-30, the actual native GitHub archive path successfully fetched and adapted the public author repository at `99d0788bbf4fde4e52201e0a633fcd8c758c38ed`. This closes the prior sparse-source-view limitation for **adapter conversion**. [Machine receipt](native-full-archive-check.json) freezes the observed archive bytes, source inventory, native module and adapter hashes, image ID and generated task digests. Earlier sparse-check receipts remain unchanged.

The download was an anonymous `urllib.request.urlopen` GET to `https://codeload.github.com/ashargh1/LLM/tar.gz/99d0788bbf4fde4e52201e0a633fcd8c758c38ed`, with no authentication or credential headers. The actual `supported._archive` function performed download, extraction and `.hm-pinned` creation. A byte tee preserved that same response for hashing with a 2GiB/300-second download bound. It did not substitute a synthetic archive, sparse checkout or manually constructed marker.

The compressed response was **76,705,838 bytes**, SHA256 `e5d396f4064a85834bcb2420ce85526d19b41b87c2069fb527db44bfe213cbc6`. Extracted source plus the native marker contains 123 regular files totaling 189,045,461 bytes, with 63 genuine LFS pointers. Native `supported.fetch` accepted the existing archive at the exact pin; no preview marker exists. This is the complete GitHub source archive, including its pointers, rather than a download of every LFS payload or every author experiment's inputs.

The executed core calls were:

```python
pin = '99d0788bbf4fde4e52201e0a633fcd8c758c38ed'
supported._archive('ashargh1', 'LLM', pin, source_dir)
entry = {'id': 'author-full-archive', 'github': 'https://github.com/ashargh1/LLM',
         'ref': pin, 'commit': pin, 'tasks': '.'}
supported.fetch(entry, sources)
adapter.check(adapter_dir, source_dir, work, expected=3, sandbox=True)
```

This explicitly exercises the native archive function. The high-level `fetch` normally tries a shallow clone before its archive fallback; this audit materialized the real archive first and used `fetch` to revalidate it. Both adapter generations used the native `python:3.12-slim` sandbox with network disabled and source mounted read-only. Dedicated Colima profile `automat` was started for these two generation containers. The exact driver is retained at `.work/phase3-full-archive/run.py`, with its SHA256 in the receipt. Docker was selected with `DOCKER_HOST=unix:///Users/yicao/.colima/automat/docker.sock` and `DOCKER_CONFIG=.work/docker-config`.

The native check returned **no problems and no notes**. Its three generated task digests exactly match the previous sparse-source check, and its second generation reproduced the same digests:

| Task | Native generated digest |
|---|---|
| `automat-public-source-0009` | `bd6738d73dd6753c17bc2a08fb7f1f2cf1e60f36a64b2119e7d00d480dee7170` |
| `automat-public-source-0053` | `ec7d386e2628bcbfe76e4192528854325270aaf39e986203a76f8049e0ce92c3` |
| `automat-public-source-0069` | `63edf9d3f814609a4074f4f89f45b94e326f5a9423d4269ed8e502b6f00df2b7` |

Required notebook/checkpoint content and LFS pointer OIDs/payload sizes passed the adapter's existing checks. No task Docker image, oracle, no-op, model, training or simulation was run. Raw author content and the compressed archive remain ignored under `.work/phase3-full-archive/`; only metadata and hashes enter this report. Anonymous public availability is not a licence grant. This conversion success does not establish benchmark release, scientific eligibility, difficulty qualification, contributor authorization or formal curation acceptance. The earlier timestamped admission audit remains a historical snapshot; its archive evidence limit is superseded only by this new conversion result.
