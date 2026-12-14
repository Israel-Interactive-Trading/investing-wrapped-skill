<div dir="rtl">

# Investing Wrapped 2026 · אינטראקטיב ישראל

סיכום שנתי אישי ואינטראקטיבי של שנת המסחר שלך ב־2026, שנבנה בתוך הצ׳אט שלך ב־Claude או ב־ChatGPT, מתוך חשבון ה־Interactive Brokers שלך.

- **רק קריאה.** ה־Skill לא שולח פקודות ולא משנה דבר בחשבון.
- **הנתונים נשארים אצלך.** הם עוברים מ־Interactive Brokers ישירות לחשבון ה־AI שלך. לאינטראקטיב ישראל אין גישה אליהם.
- **עמוד אחד, בלי חיבור לרשת.** התוצאה היא קובץ HTML אחד שנפתח בכל דפדפן, במחשב ובטלפון.
- **תמיד שנת 2026 המלאה,** גם כשמריצים אותו בינואר–מרץ 2027.

## איך משתמשים (שלושה צעדים, פעם אחת)

### הדרך הקלה: מדריך ההתקנה

פותחים צ׳אט חדש ב־Claude או ב־ChatGPT ומדביקים את הטקסט שלמטה. הצ׳אט בודק לבד מה כבר מוכן (הרצת קוד, חיבור ל־Interactive Brokers, האם ה־Skill מותקן ומעודכן), עוצר רק כשצריך פעולה מכם, ובסוף מריץ בדיקה: "בדוק התקנה Investing Wrapped".

<div dir="ltr">

```text
You are the installation guide for the "Investing Wrapped 2026" skill by Interactive Israel (אינטראקטיב ישראל). Reply in Hebrew.
First work out which platform you are running in: Claude or ChatGPT. Follow the matching instructions below.
Check before you ask: never ask me to do something that is already done. Skip every step that already passes and say so in one short line. Only stop and wait for me when a step needs my action.
Never show my account number, not even part of it. Never ask for my Interactive Brokers username, password or 2FA code. Never place orders or change anything in my account.

Links to the latest version:
SKILL_FILE = https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/latest/download/investing-wrapped.skill
ZIP_FILE = https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/latest/download/investing-wrapped.zip
If I attached investing-wrapped.skill or investing-wrapped.zip to my message, use that file instead of downloading, and treat it as the latest version.
OUT = /mnt/user-data/outputs in Claude, /mnt/data in ChatGPT.

Step 0 – Status check (do all of this first, without asking me anything)
A. Code execution: run `echo ok`.
B. Interactive Brokers connection: call get_account_summary (its name may have a prefix; load it with tool search if needed). Show only the base currency.
C. Skill installed (only if A works): run
     find / -name SKILL.md -not -path '/proc/*' -not -path '/mnt/user-data/*' -not -path '/mnt/data/*' -not -path '/tmp/iw-latest/*' -exec grep -l '^name: investing-wrapped$' {} + 2>/dev/null | head -1
   A path is printed → installed. Call its folder INSTALLED.
   Installed version: run  cat "INSTALLED/VERSION" 2>/dev/null || echo "older than 1.1.0"
D. Skill up to date (only if C found it): run
     rm -rf /tmp/iw-latest && mkdir -p /tmp/iw-latest && cd /tmp/iw-latest
   If I attached the file, copy it here as latest.skill. Otherwise run:
     curl -fsSL -o latest.skill SKILL_FILE
   Then run:
     unzip -oq latest.skill && cat investing-wrapped/VERSION && diff -rq investing-wrapped "INSTALLED" >/dev/null && echo SAME
   SAME → up to date. Differences → an update is available.
   Download blocked or failed → ⚠️ "לא ניתן לבדוק עדכונים" (not a blocker), and remember that GitHub is blocked here.
Show the result as one table with ✅ / ⚠️ / ❌ for: הרצת קוד, חיבור ל־Interactive Brokers (base currency only), ה־Skill מותקן (with its version), ה־Skill מעודכן (installed vs latest version).
If every line is ✅ (or only ⚠️ on updates): tell me everything is ready, and that I can write in a new chat: "תכין לי את Investing Wrapped 2026". Stop here.
Otherwise do only the steps below that match a line that is not ✅, in order.

Step 1 – Code execution (only if A failed)
Claude: tell me to open Settings > Capabilities and turn on "Code execution and file creation" (called "Create and edit files" in the newer settings). Explain that the skill does not work without it. When I write "בוצע", run A again, then C and D.
ChatGPT: tell me to open a new chat with the Interactive Brokers app enabled and paste this guide again.

Step 2 – Connect Interactive Brokers (only if B failed)
Claude: call search_mcp_registry with ["interactive brokers", "ibkr", "brokerage"], then call suggest_connectors with the Interactive Brokers result only. Tell me: "לחצו Connect על הכרטיס והתחברו לחשבון. חזרו לכאן כשתסיימו." If there is no such result, tell me to open the connectors settings, search for "Interactive Brokers", click Connect and sign in.
ChatGPT: tell me to open the apps (connectors) directory, search for "Interactive Brokers", connect and sign in.
When I return, call get_account_summary again to confirm.

Step 3 – Get and verify the skill file (only if not installed or not up to date)
If I attached the file, copy it to OUT/investing-wrapped.skill.
Otherwise, if Step 0 already found that GitHub is blocked, do not try again: go to MANUAL INSTALL and explain in one line that this chat cannot reach GitHub.
Otherwise run:
  mkdir -p OUT && curl -fL -o OUT/investing-wrapped.skill SKILL_FILE
Then check:
  unzip -l OUT/investing-wrapped.skill
  unzip -p OUT/investing-wrapped.skill investing-wrapped/SKILL.md | head -5
- the listing contains investing-wrapped/SKILL.md at the top level
- SKILL.md starts with frontmatter that has "name: investing-wrapped"
If the download or the check fails, go to MANUAL INSTALL.

Step 4 – Install
Claude: present OUT/investing-wrapped.skill as a file. Tell me: "בכרטיס הקובץ לחצו על כפתור השמירה כדי להוסיף את ה־Skill לחשבון." If this is an update, tell me the new version replaces the old one. Tell me you cannot see whether I pressed it, so I should write "בוצע" after saving. If I say there is no save button, go to MANUAL INSTALL.
ChatGPT: a skill cannot be saved from inside the chat. Copy OUT/investing-wrapped.skill to OUT/investing-wrapped.zip (it is the same archive) and give me the zip as a download. Tell me: in a web browser at chatgpt.com, open Plugins > Skills > Add > Upload from your computer, and choose investing-wrapped.zip. In the desktop app, Add opens Skill Creator instead, so use the browser. If an older version is installed, delete it first so there is only one copy. Then write "בוצע".

MANUAL INSTALL
Give me this link to download the file myself: ZIP_FILE
Warn me not to use GitHub's green "Code > Download ZIP" button.
Claude: open Plugins in the sidebar > Add > Upload plugin, and choose investing-wrapped.zip. In the older layout: Customize > Skills > + > Create skill > Upload a skill. Make sure the skill is turned on.
ChatGPT: as in Step 4, in a web browser at chatgpt.com.

Step 5 – Final check (only if Step 3 or 4 ran)
Tell me to open a NEW chat and write: "בדוק התקנה Investing Wrapped". In ChatGPT, the Interactive Brokers app must be enabled in that chat.
Explain that the skill will run its own check there and confirm the installation.

Rules: say the skill is installed only after Step 0 showed it installed and up to date, or after Step 5 passes.
```

</div>

> לא להשתמש בכפתור הירוק **Code ← Download ZIP** של GitHub. הוא מוריד את כל הפרויקט ולא את ה־Skill.

### התקנה ידנית

**1. מחברים את Interactive Brokers לצ׳אט** (אם עוד לא חיברתם):

| פלטפורמה | איפה |
|---|---|
| Claude | Customize ← Connectors ← מחפשים "Interactive Brokers" ← Connect |
| ChatGPT | ספריית ה־Apps (Connectors) ← מחפשים "Interactive Brokers" ← Connect |

ההתחברות נעשית במסך הכניסה של Interactive Brokers עצמה.

**2. מורידים ומתקינים את ה־Skill.** מורידים את `investing-wrapped.zip` מ[הגרסה האחרונה](../../releases/latest), ומעלים אותו כמו שהוא, בלי לפתוח:

| פלטפורמה | איפה |
|---|---|
| Claude | Plugins (בסרגל הצד) ← Add ← Upload plugin. בממשק הישן: Customize ← Skills ← + ← Create skill ← Upload a skill. צריך שההגדרה Code execution and file creation תהיה פעילה. |
| ChatGPT | **בדפדפן בלבד, ב־chatgpt.com** (לא באפליקציה למחשב): Plugins ← לשונית Skills ← Add ← Upload from your computer. באפליקציה הכפתור Add פותח את Skill Creator ולא מאפשר להעלות קובץ. |

**3. כותבים בצ׳אט:**

```
תכין לי את Investing Wrapped 2026
```

זה הכול. אחרי דקה או שתיים מקבלים את העמוד האישי.

## מתי להריץ

| מתי | מה מקבלים |
|---|---|
| דצמבר 2026 | השנה עד היום |
| 1 בינואר עד 31 במרץ 2027 | כל העסקאות של 2026. גרפי התשואה מתחילים שנה אחורה מיום ההרצה, והעמוד מציין מאיזה תאריך. |
| מאפריל 2027 | בכל רבעון נעלם עוד רבעון של 2026. חודשים חסרים מסומנים "אין נתונים". |
| 2028 והלאה | הנתונים של 2026 כבר לא זמינים בחיבור |

הסיבה: החיבור של Interactive Brokers מחזיר עסקאות לארבעה רבעונים אחורה, וסדרת תשואה לשנה אחורה.

## פרטיות ואבטחה

- ה־Skill קורא רק: סיכום חשבון, החזקות, עסקאות, תשואה, חלוקה לסקטורים, מחירים וסיכומי דוחות.
- הוא לעולם לא יוצר או משנה פקודות, התראות, רשימות מעקב או סורקים.
- העמוד לא שולח שום מידע לשום מקום, לא שומר דבר בדפדפן ולא מציג את מספר החשבון.
- כל הקוד פתוח לבדיקה בתיקייה `skills/investing-wrapped`. פרטים ב־[SECURITY.md](SECURITY.md).
- ודאו שהורדתם את הקובץ מהמאגר הרשמי של אינטראקטיב ישראל. טביעת האצבע (SHA-256) של כל גרסה מופיעה בדף הגרסה.

## תמיכה

אינטראקטיב ישראל · [www.inter-il.com](https://www.inter-il.com) · wecare@inter-il.com

המידע בעמוד שה־Skill מפיק הוא מידע כללי בלבד ואינו ייעוץ השקעות.

</div>

---

## English

**Investing Wrapped 2026** is an Agent Skill by Interactive Israel (Inter-IL). It turns a client's own Interactive Brokers account into a private, interactive Hebrew year-in-review page for calendar year 2026. It runs inside the client's own Claude or ChatGPT account, through the certified Interactive Brokers connector, read-only.

### Install

1. Connect the Interactive Brokers connector in your AI app.
2. Paste the install guide from `docs/INSTALL-PROMPT.md` into a new chat, or download `investing-wrapped.zip` from the [latest release](../../releases/latest) and upload it as a skill (Claude: Plugins > Add > Upload plugin, or Customize > Skills > + > Create skill > Upload a skill in the older layout; ChatGPT, in the browser at chatgpt.com, not the desktop app: Plugins > Skills > Add > Upload from your computer).
3. Ask: "Build my Investing Wrapped 2026".

Claude Code and other agents that read Agent Skills can use the folder `skills/investing-wrapped` directly.

### How it works

`SKILL.md` tells the assistant what to fetch. `scripts/wrapped.py plan` works out, from the run date, which connector periods cover 2026 (`YEAR_TO_DATE` during 2026; the four quarterly periods plus 2027 to date afterwards). The assistant saves each response as JSON, then `wrapped.py render` computes every number and writes one self-contained HTML page. The assistant never computes or rewrites figures itself. Trades after 2026 are used only to roll positions back to 31 December 2026.

### Repository layout

```
skills/investing-wrapped/   the skill (this folder is what clients install)
  SKILL.md                  instructions for the assistant
  scripts/wrapped.py        all calculations and the page builder (Python 3.9+, standard library only)
  assets/                   page template, brand images, fonts (SIL OFL), info.json (contact details)
  references/               data contract and platform notes
tests/                      end-to-end tests against a fake connector with a synthetic account
tools/package.py            builds dist/investing-wrapped.zip, .skill and SHA256SUMS.txt
docs/MAINTAINERS.md         release process and repository security settings
```

### Develop

```bash
python3 tests/test_wrapped.py     # synthetic data only, no account needed
python3 tools/package.py          # build the release files
```

Never commit real account data. See [SECURITY.md](SECURITY.md) and [docs/MAINTAINERS.md](docs/MAINTAINERS.md).
