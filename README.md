# Daily Brain Challenge

A certification and practice platform for **BTech CSE (Data Science)** students: pick a subject like on LeetCode, practise
**unlimited questions that never repeat**, and pass a timed exam to earn a **signed, verifiable certificate with your
percentage**. Built with Python and Streamlit (SQLite for storage).

## Highlights

| Feature | Details |
|---|---|
| **11 subjects** | Python, DSA, DBMS & SQL, Statistics & Probability, Data Science using R (CD-301), Machine Learning, Engineering Mathematics, Operating Systems, Computer Networks, Aptitude & Reasoning, Digital Logic & COA |
| **Unlimited questions** | 98 question generators compute every answer by code (real SQL on SQLite, real Python execution, scheduling and page-replacement simulations, subnetting with `ipaddress`...). 132 hand-written theory questions add conceptual coverage |
| **Never repeats** | Every question you see is recorded per account. The engine only serves questions you have never seen (also across exams, practice and the Daily Challenge). Retakes always use brand-new questions |
| **Practice mode** | Choose subject, topics and difficulty. Instant feedback, explanation, XP, streaks. Skipped questions are never shown again |
| **Certification exams** | 20 questions (7 easy, 9 medium, 4 hard), 30 minutes with auto-submit, question palette, review of every answer, topic breakdown |
| **Pass criteria** | **60% to pass**. Grades: A+ 90%+, A 80%+, B+ 70%+, B 60%+. 1 mark per question, no negative marking |
| **Certificates** | One per subject, own accent colour and emblem, shows percentage, marks, grade, skills, QR code, signed ID, founder signature and approval seal. PNG and PDF |
| **Verification** | Anyone can open `?verify=CERTIFICATE-ID` (or scan the QR) to check a certificate. IDs are HMAC-signed and cannot be forged |
| **Daily Challenge** | 10 mixed-subject questions, same set for all learners each day, one scored attempt, daily leaderboard |
| **Progress** | XP, levels, day streaks, accuracy by subject / difficulty / topic (weakest topics first), history |
| **Accounts** | Email + password (PBKDF2, login lock-out) with optional Google sign-in. Rename and delete-account built in |
| **UX** | Branded 2.5 s splash, landing page, dark responsive theme, empty/error states, mobile layout |

## Run it

Python 3.10+ required.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

Open <http://localhost:8501>, create an account and start practising.

## How "unlimited and never repeating" works

* Each question has a stable `qid` (a hash of its text and answer). When you answer, skip or submit a question, `(user, qid)` is stored
  in a table with a `UNIQUE` constraint.
* The engine asks the generators for a question and rejects any `qid` you have already seen, so a repeat is impossible by construction.
* Generated questions draw from very large parameter spaces (random numbers, tables, graphs, strings...), so the supply does not run out.
  Curated theory questions are finite (12 per subject); once you have seen them all, only generated questions are served.
* The Daily Challenge uses the same date-seeded set for everyone; if you have somehow already seen one of its questions it is swapped for a fresh one.

Honest limits: generated questions are templates, so they test skills (tracing code, computing, simulating) rather than trivia.
Add more theory questions in `brain/bank/data.py` and new templates in `brain/generators/` (see any file there for the pattern).

## Pass criteria and grading

| Score | Result |
|---|---|
| 90% and above | Pass, Grade A+ (Outstanding) |
| 80 to 89% | Pass, Grade A (Excellent) |
| 70 to 79% | Pass, Grade B+ (Very Good) |
| 60 to 69% | Pass, Grade B (Good) |
| Below 60% | Not passed. Retake with new questions |

Change `PASS_PERCENT`, `GRADES`, `EXAM_QUESTIONS`, `EXAM_MINUTES` and `EXAM_BLUEPRINT` in `brain/config.py`.

## Certificates

Layout: navy side panel (emblem, score, grade, marks, time, skills, QR) + white main area (name, statement, date, approval seal and the
founder's real signature from `assets/signature.png`). The subject colour changes per subject. Certificate IDs look like
`DBC-00012-DSA-086-658E43` and are verified against the database.

**Before going public set:**
* `DBC_CERT_SECRET` - a long random string that signs certificate IDs (changing it later invalidates old IDs)
* `DBC_PUBLIC_URL` - your site address (printed in the QR code), e.g. `https://brain.example.com`

## Google sign-in (optional)

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your Google OAuth client. The app then shows a
"Continue with Google" button. Without it, email + password accounts are used. Never share or commit `secrets.toml`.

## Project structure

```
app.py                      # entry point: splash, verify page, routing
brain/
  config.py                 # all constants (exam rules, grades, paths)
  subjects.py               # the 11 subjects, topics, certificate skills
  generators/               # 98 question templates, one module per subject
  bank/data.py              # curated theory questions
  engine.py                 # unseen-question selection, exam blueprint, daily set
  grading.py                # scoring and pass/grade logic
  database.py               # users, question log, attempts, leaderboards
  auth.py                   # email/password + optional Google
  certificates.py           # certificate PNG/PDF, QR, signed IDs, verification
  progress.py               # XP, levels, streaks
  views/                    # landing, home, subjects, practice, runner (exam+daily), progress, certs, leaderboard, account
tests/                      # 80 tests
assets/                     # fonts, founder signature, favicon
```

## Tests

```bash
pytest
```

Covers: every question template (valid options, no negative counts), independent re-execution of generated Python snippets in a fresh
interpreter, SQL answers recomputed on SQLite, textbook values (page replacement 15/12/9, FCFS/SJF/RR waits, subnetting, heaps, BST),
the no-repeat guarantee, exam blueprint, grade boundaries (59.99 / 60 / 90...), password hashing and lock-out, certificate signing and
tampering, and full UI flows (register, login, practise 25 questions, exam pass / fail / retake / time-out, Daily Challenge, verify page).

## Deploying

* SQLite lives in `data/daily_brain_challenge.db`. Use a host with a **persistent disk** (Render disk, Railway volume, VPS) or move the
  data layer to Postgres. Free hosts that wipe the disk on restart will erase accounts.
* An exam in progress lives in the browser session. If a learner refreshes the page mid-exam, that attempt is lost (nothing is saved or
  counted) and they can start a new exam with fresh questions.
* Password reset needs an email service and is not included; Google sign-in avoids passwords altogether.
* The old Daily-Brain-Challenge database (username accounts, 23 general-knowledge questions) is not migrated; this version uses new tables.
