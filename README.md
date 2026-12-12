A saved DNS ZONEMD line can contain invalid fields or an unexpected digest length.

![Checks](https://github.com/bde-labs/zonemd-rr-check/actions/workflows/checks.yml/badge.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/zonemd-rr-check zonemd-rr-check samples/clean.txt
```

```text
serial: 1
scheme: 1
hash-algorithm: 1
digest-octets: 48
```

Alternatively install with `pipx install git+https://github.com/bde-labs/zonemd-rr-check`, or run from this directory with `python3 -B -m zonemd_rr_check samples/clean.txt`.

## What it checks

The tool checks one saved RDATA line for a valid serial, scheme, hash algorithm, and hexadecimal digest length. It reports reserved, unknown, and private values and never prints the digest. Errors exit 1; usage and unreadable file errors exit 2.

## Scope and non-goals

The tool does not hash a zone, does not query DNS, and does not read an SOA. It does not parse owner names, TTLs, classes, comments, or parentheses as grouping.

## Contributing

Issues, fixtures, and PRs are welcome. Run `bash check` before submitting changes.
