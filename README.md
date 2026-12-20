<div dir="rtl">

# Investing Wrapped 2026 · אינטראקטיב ישראל

סיכום שנתי אישי ואינטראקטיבי של שנת המסחר שלך ב־2026, שנבנה בתוך הצ׳אט שלך ב־Claude או ב־ChatGPT, מתוך חשבון ה־Interactive Brokers שלך.

- **רק קריאה.** ה־Skill לא שולח פקודות ולא משנה דבר בחשבון.
- **הנתונים נשארים אצלך.** הם עוברים מ־Interactive Brokers ישירות לחשבון ה־AI שלך. לאינטראקטיב ישראל אין גישה אליהם.
- **עמוד אחד, בלי חיבור לרשת.** התוצאה היא קובץ HTML אחד שנפתח בכל דפדפן, במחשב ובטלפון.
- **תמיד שנת 2026 המלאה,** גם כשמריצים אותו בינואר–מרץ 2027.

## איך משתמשים (שני צעדים, בלי התקנה)

**1. מחברים את Interactive Brokers לצ׳אט** (פעם אחת. אפשר גם מהאפליקציה בטלפון):

| פלטפורמה | איפה |
|---|---|
| Claude | תפריט ← Connectors ← Browse connectors ← מחפשים "Interactive Brokers" ← Connect |
| ChatGPT | Plugins ← מחפשים "Interactive Brokers" ← Install plugin ← Connect |

ההתחברות נעשית במסך הכניסה של Interactive Brokers עצמה. עוד לא חיברתם? ההודעה בצעד 2 בודקת את החיבור ומציגה כרטיס חיבור אם צריך.

**2. פותחים צ׳אט חדש ב־Claude או ב־ChatGPT, מדביקים את ההודעה הבאה ושולחים:**

```text
תכין לי את Investing Wrapped 2026 של אינטראקטיב ישראל. ענה בעברית פשוטה.
1. אם Interactive Brokers לא מחובר בצ'אט הזה, הצג לי כרטיס חיבור והסבר בשורה אחת מה ללחוץ. חכה שאכתוב "בוצע".
2. הרץ: git clone --depth 1 --branch v1.1.4 https://github.com/Israel-Interactive-Trading/investing-wrapped-skill /tmp/iw
התיקייה היא /tmp/iw/skills/investing-wrapped.
3. אם ההורדה נכשלה: בקש ממני להוריד את הקובץ https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/download/v1.1.4/investing-wrapped.zip ולצרף אותו לצ'אט בלי לפתוח. כשאצרף, בדוק שה-SHA-256 שלו הוא e3f7e80ced14d53c216a2010c3d76b3839db140455f54ce1632bea8e5d720c65 ואם לא, עצור. פתח אותו ל-/tmp/iw. התיקייה היא /tmp/iw/investing-wrapped.
4. קרא את SKILL.md שבתיקייה ופעל לפיו בדיוק, כאילו זה סקייל מותקן, עד שאקבל את קובץ ה-HTML.
אל תציג מספר חשבון, אל תבקש סיסמה ואל תבצע פעולות בחשבון.
```

אם לצ׳אט אין גישה לאינטרנט, הוא יבקש להוריד את קובץ ה־ZIP של הגרסה ולצרף אותו בלי לפתוח. הוא בודק שהקובץ זהה לקובץ הרשמי לפני שהוא משתמש בו. הצ׳אט מוריד את ה־Skill מגרסה קבועה במאגר הזה, פועל לפי ההוראות שבו ומעדכן בשורה קצרה אחרי כל שלב. בתוך כמה דקות מקבלים את העמוד האישי. ב־Claude ההגדרה Code execution and file creation צריכה להיות פעילה (Settings ← Capabilities).

### התקנה כ־Skill (למי שמעדיף)

מורידים את `investing-wrapped.zip` מ[הגרסה האחרונה](../../releases/latest) ומעלים אותו כמו שהוא, בלי לפתוח:

| פלטפורמה | איפה |
|---|---|
| Claude | Plugins (בסרגל הצד) ← Add ← Upload plugin. בממשק הישן: Customize ← Skills ← + ← Create skill ← Upload a skill. צריך שההגדרה Code execution and file creation תהיה פעילה. |
| ChatGPT | **בדפדפן בלבד, ב־chatgpt.com** (לא באפליקציה למחשב): Plugins ← לשונית Skills ← Add ← Upload from your computer. באפליקציה הכפתור Add פותח את Skill Creator ולא מאפשר להעלות קובץ. |

אחר כך כותבים בצ׳אט: `תכין לי את Investing Wrapped 2026`

> לא להשתמש בכפתור הירוק **Code ← Download ZIP** של GitHub. הוא מוריד את כל הפרויקט ולא את ה־Skill.

## מתי להריץ

| מתי | מה מקבלים |
|---|---|
| דצמבר 2026 | השנה עד היום |
| 1 בינואר עד 31 במרץ 2027 | כל העסקאות של 2026. גרפי התשואה מתחילים שנה אחורה מיום ההרצה. העמוד מציין מאיזה תאריך. |
| מאפריל 2027 | בכל רבעון נעלם עוד רבעון של 2026. חודשים חסרים מסומנים "אין נתונים". |
| 2028 והלאה | הנתונים של 2026 כבר לא זמינים בחיבור |

הסיבה: החיבור של Interactive Brokers מחזיר עסקאות לארבעה רבעונים אחורה ואת סדרת התשואה לשנה אחורה.

## פרטיות ואבטחה

- ה־Skill קורא רק: סיכום חשבון, החזקות, עסקאות, תשואה, חלוקה לסקטורים, מחירים וסיכומי דוחות.
- הוא לעולם לא יוצר או משנה פקודות, התראות, רשימות מעקב או סורקים.
- העמוד לא שולח שום מידע לשום מקום, לא שומר דבר בדפדפן ולא מציג את מספר החשבון.
- כל הקוד פתוח לבדיקה בתיקייה `skills/investing-wrapped`. פרטים ב־[SECURITY.md](SECURITY.md).
- את ההודעה מעתיקים רק מהאתר של אינטראקטיב ישראל או מהמאגר הזה. היא מורידה גרסה קבועה שלא ניתן לשנות אחרי הפרסום.
- מי שמתקין כ־Skill: ודאו שהורדתם את הקובץ מהמאגר הרשמי של אינטראקטיב ישראל. טביעת האצבע (SHA-256) של כל גרסה מופיעה בדף הגרסה.

## תמיכה

אינטראקטיב ישראל · [www.inter-il.com](https://www.inter-il.com) · wecare@inter-il.com

המידע בעמוד שה־Skill מפיק הוא מידע כללי בלבד ואינו ייעוץ השקעות.

</div>

---

## English

**Investing Wrapped 2026** is an Agent Skill by Interactive Israel (Inter-IL). It turns a client's own Interactive Brokers account into a private, interactive Hebrew year-in-review page for calendar year 2026. It runs inside the client's own Claude or ChatGPT account, through the certified Interactive Brokers connector, read-only.

### Install

1. Connect the Interactive Brokers connector in your AI app.
2. Paste the client message from `docs/INSTALL-PROMPT.md` into a new chat. The chat clones this repository at a fixed release tag and follows `skills/investing-wrapped/SKILL.md`. Nothing is installed. Or download `investing-wrapped.zip` from the [latest release](../../releases/latest) and upload it as a skill (Claude: Plugins > Add > Upload plugin, or Customize > Skills > + > Create skill > Upload a skill in the older layout; ChatGPT, in the browser at chatgpt.com, not the desktop app: Plugins > Skills > Add > Upload from your computer).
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
