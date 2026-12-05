# Security policy

## What this tool does and does not do

OmniSort moves files inside one folder you name. It does not delete, encrypt,
upload or read file contents beyond a few leading bytes when `--sniff` is set.
It makes no network requests.

The guard list (`_COMMON_DENY` in `omnisort/scanner.py`) exists to catch
mistakes, not attackers. It blocks well-known system folders and volume roots.
It is a heuristic and not an access-control boundary — do not rely on it to
protect a machine from a hostile folder.

## Things to know before running it

- **Untrusted folders.** A malicious tree can contain very deep paths, odd
  names or enormous counts of entries. Expect slow traversal; run against a
  copy first.
- **Journals are local plaintext.** `.omnisort/journals/*.json` records every
  path, size and timestamp it handled. Treat them like a listing of your
  folder, and delete them when you no longer need undo.
- **Never hand-edit a journal** and then run `undo`. Undo trusts the recorded
  paths.
- **`undo` is deliberately stubborn.** If an original name is occupied or a
  moved file changed size, that entry is reported instead of forced, so both
  copies stay on disk for you to inspect.
- **Cloud and network folders are out of scope.** Placeholder files and
  server-side changes make the recorded state unreliable.

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |
| < 0.1 | No |

## Reporting a vulnerability

Open a private security advisory at
<https://github.com/danielprtg18-glitch/OmniSort/security/advisories/new>
rather than a public issue. Expect a first response within a week.
