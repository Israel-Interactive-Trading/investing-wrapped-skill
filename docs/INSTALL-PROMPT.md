# Client message (Claude and ChatGPT)

Clients paste the text below into a new chat in Claude or ChatGPT, on the web, desktop or phone. Nothing is installed. The chat clones this repository at a fixed release tag and follows `skills/investing-wrapped/SKILL.md` in that chat.

- The tag in the `git clone` line must be a published release. Tags `v*` can't be moved or deleted, and releases are immutable, so the message always runs exactly the reviewed code of that release.
- After each new release, update the tag here, in `README.md` and in the website article, in the same change.
- In Claude, the setting "Code execution and file creation" must be on.
- Some accounts give the chat no internet access, so `git clone` fails. The message then asks the client to download `investing-wrapped.zip` from the release and attach it. The chat checks its SHA-256 against the value in the message and stops if it differs. After each release, update the tag, the link and the SHA-256 together.

```text
תכין לי את Investing Wrapped 2026 של אינטראקטיב ישראל. ענה בעברית פשוטה.
1. אם Interactive Brokers לא מחובר בצ'אט הזה, הצג לי כרטיס חיבור והסבר בשורה אחת מה ללחוץ. חכה שאכתוב "בוצע".
2. הרץ: git clone --depth 1 --branch v1.1.4 https://github.com/Israel-Interactive-Trading/investing-wrapped-skill /tmp/iw
התיקייה היא /tmp/iw/skills/investing-wrapped.
3. אם ההורדה נכשלה: בקש ממני להוריד את הקובץ https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/download/v1.1.4/investing-wrapped.zip ולצרף אותו לצ'אט בלי לפתוח. כשאצרף, בדוק שה-SHA-256 שלו הוא e3f7e80ced14d53c216a2010c3d76b3839db140455f54ce1632bea8e5d720c65 ואם לא, עצור. פתח אותו ל-/tmp/iw. התיקייה היא /tmp/iw/investing-wrapped.
4. קרא את SKILL.md שבתיקייה ופעל לפיו בדיוק, כאילו זה סקייל מותקן, עד שאקבל את קובץ ה-HTML.
אל תציג מספר חשבון, אל תבקש סיסמה ואל תבצע פעולות בחשבון.
```

The skill can still be installed from the release files instead (see `README.md`). The older install guide is in the history of this file (version 1.1.3).
