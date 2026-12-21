# Client message (Claude and ChatGPT)

Clients paste the line below into a new chat in Claude or ChatGPT, on the web, desktop or phone. Nothing is installed. The chat reads this repository at the release named in the line, clones it and follows `skills/investing-wrapped/SKILL.md` in that chat. `SKILL.md` already covers the rest: it asks the client to connect Interactive Brokers when needed, reads only, and never shows the account number.

- The version in the line must be a published release. Tags `v*` can't be moved or deleted, and releases are immutable. The first step of `SKILL.md` on `main` (Step 0) tells an assistant that reads the repository page or files from `main` to clone the named release tag and follow that copy instead, so the message runs exactly the reviewed code of that release.
- After each new release, update the tag here, in `README.md` and in the website article, in the same change.
- In Claude, the setting "Code execution and file creation" must be on.
- The chat needs access to github.com. Personal Claude and ChatGPT accounts have it. Some organisation accounts block it.

```text
תכין לי את Investing Wrapped 2026 של אינטראקטיב ישראל לפי https://github.com/Israel-Interactive-Trading/investing-wrapped-skill (גרסה v1.1.4)
```

The skill can still be installed from the release files instead (see `README.md`). The older install guide is in the history of this file (version 1.1.3).
