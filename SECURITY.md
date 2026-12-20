# Security

## What the skill can and cannot do

| | |
|---|---|
| Reads | account summary, positions, trades, performance series, sector and country allocation, prices, earnings summaries |
| Never calls | order instructions, alerts, watchlists, screeners, or any other tool that writes |
| Network | none from the script or the page. The page is one HTML file with fonts and images embedded. It contains no JavaScript at all, no trackers, no forms and no outgoing requests. |
| Storage | the page uses no cookies, localStorage, sessionStorage or IndexedDB. The data folder exists only in the assistant's sandbox for that chat. |
| Identity | the account number is never shown on the page |
| Sharing | the skill never publishes or shares the page and never creates a link to it. The page is delivered as a file inside the client's private chat. |
| Missing data | a period the connector failed to return is shown as "no data", never as zero activity, and the chat summary says which months are covered |

Data flows from Interactive Brokers to the client's own AI account through the certified connector. Inter-IL does not receive, store or process it.

The automated tests (`tests/test_wrapped.py`) check on every change that the rendered page has no external `src` or `href`, no `fetch` or `XMLHttpRequest`, and no browser storage.

## The client message

Clients start the skill by pasting a short message (`docs/INSTALL-PROMPT.md`) into their chat. The message clones this repository at a fixed release tag and tells the assistant to follow `SKILL.md`. Tags `v*` can't be moved or deleted and releases are immutable, so a published version can't be changed. Changes to `main` need a pull request approved by a code owner, with the tests passing. Clients should copy the message only from www.inter-il.com or from this repository.

## Verify a download

Every release lists the SHA-256 of `investing-wrapped.zip`. On macOS or Linux:

```bash
shasum -a 256 investing-wrapped.zip
```

On Windows (PowerShell):

```powershell
Get-FileHash investing-wrapped.zip -Algorithm SHA256
```

The value must match the one in the release notes and in `SHA256SUMS.txt`. Download the skill only from Inter-IL's official GitHub organization or from www.inter-il.com.

## Report a problem

Email wecare@inter-il.com with the subject "Investing Wrapped security". You can also report it privately on GitHub: open the repository's Security tab and choose "Report a vulnerability". Please do not open a public issue for security problems, and never send account data, screenshots of the page or account numbers.
