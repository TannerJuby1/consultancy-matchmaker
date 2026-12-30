"""All the words in the deck, in one place. Edit here, then run `make deck`.

Every number below comes from the repo (step logs in docs/plans/Matchmaker-read-analytics/steps,
docs/ai-log.md, backend/openapi.json, backend/app/models.py, pipelines/matchmaker/*.sql).
`**text**` makes text bold. `notes` are the speaker notes: plain-language talking points plus the
questions a non-technical listener is likely to ask, with answers.

MAIN is the main deck (13 slides); TECH is the technical deep dive and BACKUP the backup,
each starting with its own divider slide. `kind` picks the layout
function in build_deck.py.
"""

# The ten screenshots the developer takes from the deployed app (see docs/presentation/screenshots).
# key -> short description shown on the grey placeholder when the file is missing.
SCREENSHOTS = {
    "01-home": "Home page: skills, projects, requests, allocation",
    "02-allocation-chart": "Allocation chart on Home",
    "03-coming-soon-dialog": "A 'coming soon' dialog opened from a request button",
    "04-discover-search": "Discover with a skill filter and results",
    "05-consultant-profile": "A consultant profile with skills and projects",
    "06-projects": "Projects list or project detail",
    "07-requests": "Requests list with status and kind filters",
    "08-analytics": "Analytics page with the three charts",
    "09-pipeline-graph": "Lakeflow pipeline graph, all tables green",
    "10-silver-rejects": "silver_rejects table with the 8 rejected requests",
}

MAIN = [
    {
        "kind": "title",
        "title": "Skill & Knowledge Matchmaker",
        "pitch": "Find the expert you need on another client project in a few clicks.",
        "sub": (
            "A read-only app on Databricks Free Edition: one web app, one database for "
            "people and projects, one pipeline for analytics."
        ),
        "tag": "Take-home presentation, Koantek App Dev FDE",
        "notes": (
            "Say it in one breath: consultants work on separate client projects, and this app "
            "lets any of them find a colleague with the skill they need.\n"
            "It is a working, deployed demo, not a mock-up. All the data is fictional: 60 "
            "consultants, 120 requests. The one exception: the signed-in consultant's profile on "
            "Home uses my own name.\n"
            "Likely question: 'Is this real Koantek data?' No. The data is generated and "
            "fictional; only my own name appears on Home. 'Can I use it now?' It is deployed on "
            "a Databricks Free Edition workspace behind the Databricks sign-in."
        ),
    },
    {
        "kind": "problem",
        "title": "Consultants work on separate islands",
        "bullets": [
            "Each consultant works inside one client engagement.",
            "What they know stays on that island, across two offices (Arizona and Hyderabad) "
            "and very different time zones.",
            "When someone needs help with a skill, there is no single place to look.",
        ],
        "jobs_label": "The platform has four jobs:",
        "jobs": ["Register", "Share", "Discover", "Request"],
        "notes": (
            "Picture each project as an island: people on it know a lot, but nobody on another "
            "island can see it.\n"
            "The brief gives four jobs: register your project, share your skills, discover peers "
            "with a skill, and request a knowledge-sharing session or review.\n"
            "Likely question: 'Why does the time zone matter?' Arizona is UTC-7 and Hyderabad is "
            "UTC+5:30, so a request to a colleague in the other office may wait overnight. That "
            "is why people carry an office and a time zone in the data."
        ),
    },
    {
        "kind": "goals",
        "title": "Goals, and what “done” meant",
        "jobs_label": "Each job has a working read side:",
        "jobs": [
            ("Register", "Projects: who is on which project"),
            ("Share", "Profiles: skills, level, years"),
            ("Discover", "Search by skill, level, office, availability"),
            ("Request", "Requests: sent, waiting, by status"),
        ],
        "done_label": "Done meant:",
        "done": [
            "Deployed and working on Databricks Free Edition, not only on a laptop",
            "Read and analyze only: no editing",
            "Messy department data cleaned into one picture, with analytics on top",
            "Tests shipped with each step; the deck comes last",
        ],
        "notes": (
            "Goal: a thin, deployed, explainable app beats a broad one that breaks. So 'done' "
            "was defined up front, in tiers: Tier 1 (a deployed discovery app) had to work "
            "before Tier 2 (the data pipeline and analytics) started.\n"
            "Every one of the four jobs has a live 'read' side. The 'write' side (actually "
            "creating things) is deliberately not built; that is decision 1.\n"
            "Likely question: 'What does read-only mean for a user?' You can search, browse, and "
            "see charts. Buttons for creating things show a 'coming soon' note and save nothing.\n"
            "Requirements are numbered R1 to R12; the full list with status is in the backup. The "
            "technical deep dive after the main deck covers every layer for technical questions."
        ),
    },
    {
        "kind": "architecture",
        "title": "How it works: people, app, data",
        "people": ["Consultants", "Signed in with their Databricks login"],
        "app": ["One Databricks App", "Web pages (React, TypeScript)", "Service (FastAPI, Python)"],
        "lakebase": ["Lakebase", "People, skills, projects, requests (Postgres)"],
        "warehouse": ["SQL warehouse", "Summary tables the charts read"],
        "pipeline": ["Lakeflow pipeline", "Raw, then cleaned, then summarized"],
        "files": ["Four department files", "HR, projects, skills survey, request log"],
        "notes": (
            "Left to right: people use one app; the app reads from two places.\n"
            "Lakebase is Databricks' managed Postgres database: it holds the everyday facts "
            "(who, what skills, which projects, which requests). The SQL warehouse holds the "
            "summary tables that the three charts read. A pipeline builds those summaries from "
            "four messy department files.\n"
            "Likely questions: 'What is a Databricks App?' A website that Databricks hosts and "
            "protects with its own sign-in. 'Why two data stores?' Decision 3. For the detailed "
            "version of this picture see 'System design in one picture' in the technical deep "
            "dive. 'Where does the pipeline's data come from?' Four generated files, made to "
            "look like real department exports."
        ),
    },
    {
        "kind": "process",
        "title": "How I worked: plan, build, review, deploy",
        "steps": [
            "Plan the story in steps",
            "Build one step, with tests",
            "A different AI model reviews",
            "Fix it, or argue back",
            "Check on the real workspace",
        ],
        "ai_label": "The AI",
        "ai": [
            "Wrote most of the code, tests and SQL",
            "Reviewed by a different model family: an OpenAI model checked Claude's work",
        ],
        "me_label": "Me",
        "me": [
            "Set the scope and made every trade-off call",
            "Did the Databricks setup and sign-in by hand",
            "Caught what the AI missed, for example a made-up EMEA office and 58 TypeScript "
            "errors in my editor",
        ],
        "numbers": "9 steps  |  about 14 review rounds  |  491 backend and 88 frontend tests  |  "
        "15/15 live checks pass",
        "notes": (
            "Each step: write a plan, write tests (first for most of the code; a few were written "
            "after), build, have a second AI model review it, then fix or dispute the findings. "
            "Steps that touch the workspace were also deployed and checked against the live "
            "app. Fixes made after the last review round were verified by tests, a redeploy and "
            "the smoke script, not re-reviewed.\n"
            "The reviewer was deliberately a different model family from the one that wrote the "
            "code, so it does not share the same blind spots.\n"
            "Where AI helped: speed. Where I stepped in: scope, trade-offs, anything needing a "
            "real sign-in, and bugs the AI could not see. Full table in the backup.\n"
            "Likely question: 'Did AI just do it?' It wrote a lot of the code, but every decision "
            "on the next four slides was mine, and some AI proposals I overruled (the made-up "
            "office, for instance)."
        ),
    },
    {
        "kind": "decision",
        "title": "Decision 1: read-only, with a visible roadmap",
        "options": [
            {
                "name": "A. Full app: create and edit too",
                "desc": "Register projects, edit skills, send and answer requests. Most useful, "
                "but the most to build, secure and test.",
            },
            {
                "name": "B. Read-only, write buttons greyed out",
                "desc": "Small and safe, but disabled buttons look unfinished.",
            },
            {
                "name": "C. Read-only, buttons say “coming soon”",
                "desc": "Every job has a working read side. Write buttons open a note. "
                "The app refuses any attempt to change data.",
                "chosen": True,
            },
        ],
        "tradeoff": "Nobody can register a project or send a request yet. In return, search, "
        "profiles and analytics are real and deployed.",
        "why": "The brief favours a thin, deployed skeleton over a broad, broken app. With no "
        "write path there is nothing to misuse, and the roadmap shows what comes next.",
        "notes": (
            "The question: how much of the app do we build in the time? We chose to build the "
            "reading side of all four jobs and leave the writing side visible but unbuilt.\n"
            "Option B was my first idea; I changed it because a greyed-out button looks "
            "broken. Option C keeps the button live: it opens a short 'coming soon' note, and "
            "the same list is served by /api/roadmap.\n"
            "Likely question: 'So I cannot send a request?' Not yet; the Requests page shows "
            "requests that exist. 'Can someone sneak in a change?' No: any POST, PUT, PATCH or "
            "DELETE under /api returns 405, which means 'method not allowed': the app refuses "
            "any attempt to change data."
        ),
    },
    {
        "kind": "decision",
        "title": "Decision 2: split sources by department",
        "options": [
            {
                "name": "A. By region: US, EMEA, APAC",
                "desc": "The AI's first proposal. Koantek's site shows only two offices, "
                "so EMEA was made up.",
            },
            {
                "name": "B. By region: US and India only",
                "desc": "Grounded in fact, but two similar files make a thin consolidation story.",
            },
            {
                "name": "C. By department: HR, projects, survey, requests",
                "desc": "How one firm really keeps data. Joining and cleaning four files is "
                "real work.",
                "chosen": True,
            },
        ],
        "tradeoff": "More pipeline effort: four files with different dates, rating scales, "
        "skill names, client spellings and ID formats, tied together by an employee ID.",
        "why": "I checked Koantek's site: two offices, Mesa (Arizona) and Hyderabad (India). "
        "Office and time zone stay as facts about each consultant, so the US and India story "
        "is still told.",
        "notes": (
            "The question: what do the 'messy source files' look like? The AI first proposed "
            "files per region, including EMEA, without checking. I looked at Koantek's site: "
            "two offices only. So I switched to files per department: HR, project system, "
            "skills survey, and request log.\n"
            "Why it matters: a company's data is split by who owns it, not by region, and "
            "consolidating it is the realistic problem.\n"
            "Likely question: 'What does messy mean?' Dates in different formats, 1-to-5 versus "
            "other rating scales, 'Acme Corp' versus 'ACME', IDs with stray spaces or lower case. "
            "All of it is deliberately generated."
        ),
    },
    {
        "kind": "decision",
        "title": "Decision 3: two data stores, one job each",
        "options": [
            {
                "name": "A. Everything in Lakebase",
                "desc": "Simplest to run. Shows nothing of the wider Databricks platform.",
            },
            {
                "name": "B. Everything in the warehouse",
                "desc": "Good for analytics, but the brief requires Lakebase for the app's data.",
            },
            {
                "name": "C. Lakebase for people, warehouse for analytics",
                "desc": "Lakebase serves lookups and lists. The warehouse serves the three "
                "summary tables behind the charts.",
                "chosen": True,
            },
        ],
        "tradeoff": "Two stores must tell the same story. Free Edition does not support "
        "Lakebase-to-Delta sync (CDC), so both load from the same generated data and a check "
        "compares silver with it.",
        "why": "Each store does what it is good at, and the demo uses more of the Databricks "
        "platform: Apps, Lakebase, Databricks' catalog of tables, SQL warehouse "
        "and Lakeflow.",
        "notes": (
            "The question: where should the data live? The brief requires Lakebase, so people, "
            "skills, projects and requests live there. Charts need summaries across everyone, "
            "which is what a SQL warehouse is for.\n"
            "The catch: Free Edition does not support Lakebase-to-Delta sync (CDC), so the "
            "two stores are loaded separately from the same generated dataset, and a check "
            "compares silver with that dataset (not with live Lakebase).\n"
            "Likely questions: 'What is Lakebase?' Managed Postgres inside Databricks. 'What is "
            "a SQL warehouse?' A compute engine that answers queries over Databricks tables. "
            "'Why not one?' See the options: each alone is either too thin or against the brief."
        ),
    },
    {
        "kind": "decision",
        "title": "Decision 4: a SQL pipeline, with proof",
        "options": [
            {
                "name": "A. A script that loads the summaries",
                "desc": "Fast to write, but nothing shows where the numbers came from or "
                "what was rejected.",
            },
            {
                "name": "B. Lakeflow pipeline in SQL",
                "desc": "Bronze (raw), silver (cleaned), gold (summaries). Rule checks drop and "
                "count bad rows; unknown people are kept with a reason.",
                "chosen": True,
            },
            {
                "name": "C. Compute live from the app database",
                "desc": "No extra parts, but no consolidation or data-quality story.",
            },
        ],
        "tradeoff": "More moving parts: a pipeline to run and a second place for data. "
        "Free Edition allows one pipeline, and this fits.",
        "why": "It is Databricks-native, draws a lineage graph and has built-in quality rules. "
        "And I can prove it: the cleaned data equals the original in all 7 tables, with 8 "
        "rejects and 477 older survey rows dropped, as expected.",
        "notes": (
            "The question: how do four messy files become trustworthy numbers? With a pipeline "
            "in three layers: bronze is a raw copy, silver is cleaned and joined, gold is the "
            "summary the charts use.\n"
            "The proof matters most: we generate clean data first, then deliberately mess it up "
            "into four files, then check that the pipeline's silver output equals the clean "
            "original. It does, in all seven tables.\n"
            "Likely questions: 'What got rejected?' Eight requests naming people who are not in "
            "the HR file (four unknown requesters, four unknown experts); they are kept in a "
            "table called silver_rejects, each with a reason. Rows that fail a data-quality rule "
            "are dropped from silver and only counted. 'What are the 477 rows?' Older survey "
            "answers, since the latest answer per person and skill wins."
        ),
    },
    {
        "kind": "hero",
        "title": "Finding an expert: search",
        "key": "04-discover-search",
        "crop": (0.0, 0.04, 0.40, 0.56),
        "label": "A consultant needs help",
        "callouts": [
            "Filter by skill, minimum level, office and availability, or search by name.",
            "60 consultants, each listed with their skills and levels.",
            "Every result has a Request a session button.",
        ],
        "notes": (
            "Tell it as a story: a consultant on one project needs someone strong in a skill. "
            "Step 1 is Discover: pick a skill and a minimum level, narrow by office or "
            "availability, or type a name. Each result shows the person, their office, whether "
            "they are available, and their skills with a level out of 5.\n"
            "Every number on screen comes from the database, not hand-typed.\n"
            "Likely questions: 'What does the number after a skill mean?' Proficiency from 1 "
            "(beginner) to 5 (expert). 'What if the database is asleep?' On the free tier it "
            "sleeps when idle, so the first request can be slow; the app shows a 'waking up' "
            "message instead of an error."
        ),
    },
    {
        "kind": "hero",
        "title": "Finding an expert: open a profile",
        "key": "05-consultant-profile",
        "crop": (0.0, 0.04, 0.53, 0.48),
        "label": "What the profile shows",
        "callouts": [
            "Skills with a level out of 5 and years of experience.",
            "Assignments: the projects and clients they work on.",
            "Below it: requests made and received.",
        ],
        "notes": (
            "Step 2: open a profile. You see the person's office and time zone, their skills "
            "(level out of 5 and years of experience), and the projects they are assigned to "
            "with role, dates and allocation. Below the part shown here are the requests they "
            "have made and received.\n"
            "This is the Share job from the brief: skills made visible across islands.\n"
            "Likely question: 'Is 'fully booked' a problem?' It only means their assignments "
            "cover 100% of today; they can still be asked."
        ),
    },
    {
        "kind": "hero",
        "title": "Finding an expert: ask for a session",
        "key": "03-coming-soon-dialog",
        "crop": (0.20, 0.30, 0.70, 0.66),
        "label": "Read-only today",
        "callouts": [
            "The Request a session button opens a short note.",
            "It says coming soon: the app is read-only, so nothing was changed.",
            "The same note opens from every write action.",
        ],
        "notes": (
            "Step 3: ask for a session. Today the button opens a note instead of sending "
            "anything: 'Coming soon. This app is read-only today, so nothing was changed.' "
            "That is decision 1: the read side of every job is real, the write side is on the "
            "roadmap.\n"
            "The page behind the note is greyed out but still readable.\n"
            "Likely question: 'So the whole story ends at a dialog?' Yes, on purpose: the "
            "value shown is finding the right person; sending the request is the first item "
            "in next steps."
        ),
    },
    {
        "kind": "hero",
        "title": "Home: my skills, projects, requests",
        "key": "01-home",
        "crop": (0.0, 0.0, 0.60, 0.62),
        "label": "Personal Home",
        "callouts": [
            "Cards: skills, active projects, requests sent and waiting, current allocation.",
            "My skills with level and years.",
            "Below: my projects and the requests I sent and received.",
        ],
        "notes": (
            "Home shows the signed-in consultant: counts for skills, active projects, requests "
            "sent that are pending, requests waiting for them, and current allocation, then "
            "their skills, projects and requests (requirement R12). The greeting uses the "
            "presenter's own name; all other data is fictional.\n"
            "Likely questions: 'How does Home know who I am?' Databricks adds the signed-in "
            "email to every request and the app matches it to a consultant. The demo identity "
            "is seeded from a private local file, never from git."
        ),
    },
    {
        "kind": "wide",
        "title": "Home: how busy am I",
        "key": "02-allocation-chart",
        "crop": (0.0, 0.32, 0.78, 0.95),
        "image_h": 3.7,
        "card_h": 1.3,
        "callouts": [
            ("What it shows", "Allocation per month, from 6 months back to 5 months ahead."),
            ("How to read it", "100% is full time; above the dashed line you are over-booked."),
            ("Where it comes from", "The allocation block of the personal profile route."),
        ],
        "notes": (
            "The allocation chart adds up the allocation of every assignment that overlaps "
            "each month: 75% for part of the year, then 100% once the second project starts. "
            "The timeline runs six months back through five ahead of today's month.\n"
            "It comes from /api/me/profile, which returns the allocation with an as-of date "
            "so the page and the server agree on 'today'.\n"
            "Likely question: 'Why are the last three months empty?' No assignment covers "
            "them yet."
        ),
    },
    {
        "kind": "wide",
        "title": "Analytics: skill coverage by office",
        "key": "08-analytics",
        "crop": (0.0, 0.075, 1.0, 0.335),
        "image_h": 2.9,
        "callouts": [
            ("What it shows", "Consultants who list each skill, split by office."),
            ("Colours", "US is blue and India is orange. Location means office."),
            ("Data", "Gold table gold_skill_coverage, read through the SQL warehouse."),
        ],
        "notes": (
            "First of three analytics charts (requirement R9). For each skill, how many "
            "consultants list it in each office. Blue is the US, orange is India.\n"
            "It is built from the gold_skill_coverage table in the warehouse; the page also "
            "has a 'show data as a table' view for exact values.\n"
            "Likely question: 'Why does it matter?' It shows where a skill exists in only one "
            "office, which matters for time zones: Arizona and Hyderabad are about 12 hours "
            "apart."
        ),
    },
    {
        "kind": "wide",
        "title": "Analytics: demand versus supply",
        "key": "08-analytics",
        "crop": (0.0, 0.385, 1.0, 0.662),
        "image_h": 2.9,
        "callouts": [
            ("Red", "Requests made for the skill, all 120 requests counted."),
            ("Green", "Supply: consultants with proficiency 3 or higher."),
            ("Reading it", "Where red is taller than green, requests outnumber the people "
             "who could answer."),
        ],
        "notes": (
            "Second chart: for each skill, the number of requests (red) against the number "
            "of consultants with proficiency 3 or higher (green). Demand counts every seeded "
            "request.\n"
            "It comes from gold_skill_demand_supply.\n"
            "Likely question: 'Why level 3?' It is the definition chosen for supply: someone "
            "at level 3 or more can reasonably help; the definition is in the design notes "
            "and in the gold SQL."
        ),
    },
    {
        "kind": "wide",
        "title": "Analytics: who asks whom across offices",
        "key": "08-analytics",
        "crop": (0.0, 0.665, 1.0, 0.97),
        "image_h": 3.1,
        "callouts": [
            ("What it shows", "Requests from the requester's office to the expert's office."),
            ("Colours", "Each bar is split by status: accepted, completed, declined, open."),
            ("Data", "Every request is counted: 120 in total (gold_collab_flow)."),
        ],
        "notes": (
            "Third chart: collaboration flow. Each bar is a pair: requester office to expert "
            "office (India to India, India to US, US to India, US to US), split by request "
            "status. The bars add up to all 120 requests.\n"
            "It comes from gold_collab_flow, which has 16 rows: office pair by status.\n"
            "Likely question: 'What would you do with this?' See whether cross-office help "
            "actually happens, and whether requests across the time-zone gap get answered."
        ),
    },
    {
        "kind": "cuts",
        "title": "What I cut, and why",
        "cut_label": "Cut",
        "cut": [
            (
                "Tier 3: utilization and time-zone overlap",
                "Cut first, as planned, to protect the deploy and the deck.",
            ),
            (
                "Write workflows",
                "Register, edit, send, answer. Reads are live; the app refuses all changes.",
            ),
            (
                "AI/BI dashboard and Genie (plain-English questions)",
                "Later; they would build on the gold tables.",
            ),
            (
                "Login rules beyond Databricks' own (auth)",
                "The platform's sign-in protects the app; no custom roles.",
            ),
            (
                "Real cross-system joins",
                "Joining Koantek's real HR, project and survey systems: deferred.",
            ),
        ],
        "known_label": "Known issues, said plainly",
        "known": [
            (
                "Identity header values are not fully validated",
                "A TODO in the code, for display. The profile lookup checks the email's length "
                "and shape.",
            ),
            (
                "Last fixes not re-reviewed",
                "Fixes in Steps 3 to 7 and 9 were verified by tests, a redeploy and the live "
                "checks, not by a final review round.",
            ),
            (
                "Free Edition limits",
                "The app stops after about 24 hours; the first request after idle is slow.",
            ),
        ],
        "notes": (
            "Be direct about what is missing. Cut by decision: Tier 3 (who is free right now, and "
            "whose working hours overlap), all write workflows, an AI/BI dashboard and Genie "
            "(asking questions in plain English), custom sign-in rules, and real cross-system "
            "joins of Koantek's own HR, project and survey systems. The schema already holds "
            "allocation and working hours for Tier 3. The rule from day one: anything not "
            "deployed and working when deck work starts is cut.\n"
            "Known issues: the identity Databricks forwards is used to show who is signed in and "
            "to find your own profile (the email is checked for length and shape before the "
            "lookup). The header values are not fully validated for display, which is a marked "
            "TODO. Review rounds were capped for the deadline, so the last fixes were verified "
            "by tests, a redeploy and the smoke script, not re-reviewed.\n"
            "Likely question: 'Is that a security hole?' The headers come from the Databricks "
            "proxy, which blocks unauthenticated callers, and the profile lookup validates its "
            "own input. It is a hardening item, listed in next steps."
        ),
    },
    {
        "kind": "next",
        "title": "Recommended next steps",
        "items": [
            ("Write workflows", "Register a project, edit skills, send and answer requests, "
             "with proper permissions."),
            ("Best match (Tier 3)", "Rank experts who are free and whose working hours "
             "overlap with the requester's."),
            ("Dashboards and plain-English questions", "An AI/BI dashboard and a Genie space "
             "(ask questions in plain English) on the gold tables."),
            ("Harden identity", "Validate the identity headers and add per-person access rules."),
            ("Real cross-system joins", "Join Koantek's real HR, project and survey systems "
             "instead of the fictional extracts."),
        ],
        "notes": (
            "Order of value: writes make the app useful day to day; Tier 3 makes matching "
            "smarter using data already in the schema (allocation and working hours); dashboards "
            "and Genie let non-developers explore the gold tables; identity hardening closes the "
            "known TODO; real cross-system joins replace the fictional extracts with "
            "Koantek's real HR, project and survey systems.\n"
            "Likely question: 'What would you do first?' Hardening and writes together, since "
            "writes need the permission model anyway.\n"
            "Close by inviting questions; the technical deep dive covers system design, data "
            "flows, the data model at each stage, UI components and the API, and the backup "
            "covers security and testing, the review loop and the requirement list."
        ),
    },
]

TECH = [
    {
        "kind": "divider",
        "title": "Technical deep dive",
        "items": [
            "System design",
            "Live request path",
            "Data path: files to charts",
            "Data models by stage",
            "Relational model (ERD)",
            "Source files and bronze",
            "Silver",
            "Gold and API shapes",
            "Databricks features used",
            "Why these choices",
            "UI components",
            "API design",
        ],
        "notes": (
            "Divider: this section is for technical interviewers. It walks the layers in the "
            "order a request and the data travel: system design, the live request path, the "
            "data pipeline path, the data model at every stage, the Databricks features used and "
            "why, the alternatives I rejected, the UI components and the API design.\n"
            "Likely question: 'Do I need to know Databricks to follow this?' No: each slide has "
            "one message and the speaker notes explain the terms in plain words."
        ),
    },
    {
        "kind": "system",
        "title": "System design in one picture",
        "browser": ["Browser", "Consultant, signed in with Databricks"],
        "app": ["Databricks App: one deployable",
                "React single-page app (SPA), built into backend/static",
                "FastAPI (/api/*, also serves the SPA)"],
        "lakebase": ["Lakebase", "People, skills, projects, requests (Postgres). Existing "
                     "project, referenced by the bundle."],
        "warehouse": ["SQL warehouse", "Runs the analytics queries. Existing warehouse, "
                      "looked up by name."],
        "gold": ["Gold tables (Unity Catalog)", "Three summary tables"],
        "pipeline": ["Lakeflow pipeline", "Serverless SQL with Auto Loader. Runs on its own; "
                     "no run_as set."],
        "volume": ["Unity Catalog volume raw_extracts", "Four raw extract files"],
        "bundle": ["Declarative Automation Bundle (databricks.yml)",
                   "Creates the app, schema, volume, pipeline and grants. References the "
                   "existing Lakebase project and warehouse."],
        "labels": {
            "browser_app": "HTTPS. The Apps proxy adds identity headers",
            "app_lakebase": "App role, SQL over TLS, OAuth token per connection",
            "app_warehouse": "App service principal, via the SQL connector",
            "app_volume": "App identity reads the volume (health check only)",
            "warehouse_gold": "reads",
            "pipeline_gold": "builds",
            "volume_pipeline": "reads",
            "bundle_app": "deploys",
            "bundle_volume": "deploys",
        },
        "notes": (
            "Read it left to right. A browser talks to one Databricks App. The app is a single "
            "deployable: a React single-page app that FastAPI also serves, plus the /api routes. "
            "The Apps proxy handles sign-in and adds identity headers to each request.\n"
            "The app's own identity reaches three things: Lakebase (managed Postgres) for "
            "people, skills, projects and requests, with a short-lived OAuth token minted for "
            "each new connection instead of a stored password; the SQL warehouse for the "
            "analytics queries, through the SQL connector as the app's service principal; and "
            "the Unity Catalog volume, which only the /api/health/deep check reads. The app "
            "does not ingest the extracts.\n"
            "The warehouse reads three gold tables in Unity Catalog. A serverless Lakeflow SQL "
            "pipeline builds them from four raw extract files in the volume. The pipeline runs "
            "separately from the app, on serverless compute. The bundle sets no explicit run_as, "
            "so it uses the default run identity (here, I deployed and ran it).\n"
            "The bundle file databricks.yml creates the app, the schema, the volume, the "
            "pipeline and the schema grants in one command. The Lakebase project and the SQL "
            "warehouse already existed in the workspace; the bundle only references them (the "
            "warehouse by name).\n"
            "Likely questions: 'Why is the pipeline not feeding Lakebase?' Free Edition does "
            "not support the Lakebase-to-Delta sync (CDC), and nothing copies silver into "
            "Lakebase. Both stores are loaded from the same generated data instead, and the "
            "silver check compares silver with that original. 'What is a service principal?' "
            "The app's own machine identity, so no person's credentials are used."
        ),
    },
    {
        "kind": "chain",
        "title": "Live request path: click to screen",
        "rows": [
            [
                ("1. Click", "A user filters or opens a React page"),
                ("2. Typed client", "openapi-fetch builds GET /api/... from generated types"),
                ("3. FastAPI router", "Checks the query model; bad input is a 422"),
                ("4. Database call", "Async SQLAlchemy to Lakebase; analytics use the warehouse"),
                ("5. Pydantic model", "Rows become a response with a checked shape"),
            ],
            [
                ("6. JSON back", "Over HTTPS to the browser"),
                ("7. useApiQuery", "TanStack Query caches and retries; errors become ApiError"),
                ("8. QueryState", "Picks loading, empty, error, warming or unavailable"),
                ("9. Component", "Renders the typed data"),
            ],
        ],
        "extra": ("Same path for every page", "Only the route and the data store change"),
        "strip_label": "Where the states come from",
        "strip": "The API answers 503 with a plain message when Lakebase or the warehouse is "
        "unavailable after its retries. The UI shows 'warming up' while a request is pending "
        "for over 4 seconds or a 503 is being retried, and 'unavailable' with a Try again "
        "button once the retries end. 404 is an unknown id and 422 is invalid input.",
        "notes": (
            "Follow one click. 1: a person filters on Discover. 2: the page calls the typed "
            "client; its types are generated from the API's OpenAPI file, so a wrong field name "
            "is a compile error. 3: the FastAPI router validates the filters with a query model. "
            "4: an async SQLAlchemy session reads Lakebase; for the analytics routes the call "
            "goes to the SQL warehouse instead, on its own small thread pool with timeouts. 5: "
            "the rows are turned into a Pydantic model, so the response always has the "
            "promised shape. 6: JSON travels back. 7: useApiQuery wraps the call in TanStack "
            "Query, which caches, retries and turns a failure into an ApiError. 8: QueryState "
            "decides what to show. 9: the component renders.\n"
            "The states: Lakebase and the warehouse scale to zero on the free tier, so the "
            "first request after idle can be slow or fail; the API answers a sanitized 503 and "
            "the UI says it is warming up instead of showing an error.\n"
            "Likely questions: 'Why generate types?' So the UI and API cannot drift apart "
            "silently. 'Why async?' So one slow database call does not block other requests."
        ),
    },
    {
        "kind": "chain",
        "title": "Data path: messy files to charts",
        "rows": [
            [
                ("Generator", "One deterministic original dataset: 60 consultants, 120 requests"),
                ("Four messy files", "HR, projects, skills survey, request log"),
                ("UC volume", "Files uploaded by make upload-extracts"),
                ("Bronze", "Auto Loader reads the files as raw strings"),
                ("Silver", "Cleaned, typed entities, plus silver_rejects"),
            ],
            [
                ("Gold", "Three aggregates for the charts"),
                ("SQL warehouse", "Queries the gold tables"),
                ("Analytics API", "Three GET routes under /api/analytics"),
                ("Charts", "Three recharts charts on Analytics"),
            ],
        ],
        "extra": ("Also: make seed", "Loads the same original into Lakebase"),
        "strip_label": "The proof",
        "strip": "make verify-silver compares silver with the generator's original and fails on "
        "any difference, including extra rows. The live run: silver equals the original in all "
        "7 tables, 8 rejects, 477 older survey rows dropped.",
        "notes": (
            "The pipeline path starts with a generator that produces one clean dataset. That "
            "dataset does two jobs: make seed loads it straight into Lakebase, and a renderer "
            "turns it into four deliberately messy files that mimic department exports.\n"
            "The files are uploaded to a Unity Catalog volume. Bronze reads them with Auto "
            "Loader, which only processes new files, and keeps every column as a raw string. "
            "Silver cleans and types them and routes bad rows. Gold aggregates silver into "
            "three tables. The warehouse queries gold, the analytics API serves it, and the "
            "charts draw it.\n"
            "The proof: because the mess is lossless and the original is known, a script "
            "compares silver with the original. Equal means the cleaning is right.\n"
            "Likely questions: 'Why generate messy files at all?' There is no real source "
            "system in a take-home, and it gives the pipeline real work. 'What if I upload "
            "changed files?' In this Auto Loader setup an overwritten file is not re-read, "
            "because files are parsed into bronze rows rather than archived byte for byte, so "
            "run make pipeline-full."
        ),
    },
    {
        "kind": "stages",
        "title": "Data models by stage",
        "label_a": "Branch A: the pipeline (Tier 2)",
        "branch_a": [
            ("Source files", "4 messy extracts: CSV and JSON lines"),
            ("Bronze", "Raw strings, one table per source"),
            ("Silver", "Typed, clean entities and silver_rejects"),
            ("Gold", "Three aggregates for the charts"),
            ("SQL warehouse", "Queries gold for the app"),
            ("Analytics API", "Responses are items lists, one per chart"),
        ],
        "label_b": "Branch B: the app (Tier 1)",
        "branch_b": [
            ("Generator", "One canonical dataset"),
            ("make seed", "Loads it into Lakebase"),
            ("Lakebase", "7 relational tables with keys"),
            ("API shapes", "Pydantic models for lists and details"),
        ],
        "render_label": "also rendered as messy files",
        "strip_label": "How the two branches relate",
        "strip": "Silver and Lakebase share the same entities and the same canonical source, "
        "not schemas or ids. The silver check compares silver with the generator's output, "
        "not with live Lakebase. Nothing flows from gold into Lakebase.",
        "notes": (
            "Two branches from one generator. Branch A is the pipeline: the generator is "
            "rendered as four messy files; bronze keeps them as raw strings; silver turns them "
            "into typed, clean entities and keeps unmatched rows in silver_rejects; gold "
            "summarizes for the charts; the SQL warehouse queries gold and the analytics API "
            "serves it. Branch B is the app: make seed loads the generator's dataset into the "
            "seven Lakebase tables, and the API serves it through Pydantic models.\n"
            "The branches share entities and the canonical source, not schemas or ids: silver "
            "uses text employee ids like C012, Lakebase uses integer keys. Nothing flows from "
            "gold into Lakebase, and the silver check compares silver with the generator's "
            "output, not with live Lakebase.\n"
            "The next slides zoom in: the app model first, then source files and bronze, "
            "silver, and gold with the API shapes.\n"
            "Likely question: 'Why is the app model not read from silver?' Free Edition does "
            "not support Lakebase-to-Delta sync (CDC) and nothing copies silver into Lakebase, "
            "so both are loaded from the same original."
        ),
    },
    {
        "kind": "erd",
        "title": "Relational model (ERD): 7 tables",
        "tables": {
            "client": ["id  PK", "name  (unique)"],
            "project": ["id  PK", "client_id  FK", "name"],
            "assignment": [
                "id  PK",
                "consultant_id  FK",
                "project_id  FK",
                "role",
                "start_date, end_date",
                "allocation_pct  0-100",
            ],
            "consultant": [
                "id  PK",
                "name",
                "email  (unique)",
                "office  US | India",
                "timezone",
                "work_start_hour, work_end_hour",
            ],
            "consultant_skill": [
                "id  PK",
                "consultant_id  FK",
                "skill_id  FK",
                "proficiency  1-5",
                "years_experience",
                "unique (consultant, skill)",
            ],
            "skill": ["id  PK", "name  (unique)"],
            "request": [
                "id  PK",
                "requester_id  FK",
                "expert_id  FK",
                "skill_id  FK",
                "kind  session | review",
                "status  open, accepted, completed, declined",
                "created_at",
                "responded_at",
            ],
        },
        "legend": [
            "How to read it",
            "PK = primary key. FK = foreign key (a link to a parent row). Arrows go FK to parent.",
            "CASCADE: delete the parent, children go too.",
            "RESTRICT: deleting a parent in use is refused.",
        ],
        "notes": (
            "Seven tables, each with a numeric primary key. A consultant has many skills through "
            "consultant_skill, which also carries proficiency (1 to 5) and years of experience. "
            "A client has projects; assignments put a consultant on a project with dates and "
            "allocation. A request links a requester, an expert and a skill.\n"
            "ON DELETE: join tables (consultant_skill, assignment) CASCADE with their parent. "
            "Everything else RESTRICTs, so history is never lost silently; this was tested live "
            "by trying to delete a client that has projects.\n"
            "Database checks enforce office (US or India), proficiency 1-5, allocation 0-100, "
            "start on or before end (so a one-day assignment is allowed), request kind and status. "
            "Every foreign key has an index (the unique pair covers consultant_skill's "
            "consultant_id) and so do the filter columns office, proficiency, status, kind and "
            "end_date. The consultant name substring search has no index.\n"
            "Likely question: 'Why two consultant links on request?' One for who asks, one for "
            "who is asked; both RESTRICT."
        ),
    },
    {
        "kind": "stage_bronze",
        "title": "Stage detail: source files and bronze",
        "intro": "Every bronze column is a raw string; _source_file records where a row came from.",
        "rows": [
            ("HR roster (CSV, 60 rows)",
             "Ids like ' c004 ' with stray spaces; emails in mixed case.",
             "bronze_hr",
             "emp_id, full_name, work_email, office, timezone, work_start_hour, work_end_hour"),
            ("PSA export (professional services automation)",
             "JSON lines: projects and assignments in one file; messy ids.",
             "bronze_psa",
             "record, project_id, project_name, client_name, emp_id, role, start_date, "
             "end_date, allocation_pct"),
            ("Skills survey (CSV, 792 rows)",
             "Ratings 1-10, skill-name variants, older duplicates: 315 latest, 477 older.",
             "bronze_survey",
             "emp_id, skill, rating, years_experience, survey_date"),
            ("Request log (CSV, 128 rows)",
             "Two timestamp formats; 8 rows name unknown people.",
             "bronze_requests",
             "request_id, requester_id, expert_id, skill, kind, status, created_at, "
             "responded_at"),
        ],
        "notes": (
            "Left: the four departmental files and their deliberate wrinkles. Right: the bronze "
            "table that reads each one with Auto Loader (read_files in a streaming table). Every "
            "column is declared as a string, so bronze never rejects or changes anything.\n"
            "The wrinkles: ids with spaces and mixed case; emails in capitals; the survey uses a "
            "1-10 scale where the app uses 1-5, spells skills several ways ('Machine-Learning', "
            "'MACHINE_LEARNING') and repeats the same person and skill with different dates; the "
            "request log has two timestamp formats and eight rows naming people HR does not "
            "know. The counts (60, 792, 128 rows) come from the generator.\n"
            "Likely question: 'Why keep bronze if it is messy?' It is the untouched record; if a "
            "cleaning rule turns out wrong you fix silver and rerun without asking the "
            "departments for the files again."
        ),
    },
    {
        "kind": "stage_silver",
        "title": "Stage detail: silver",
        "headers": ["View", "Expectations", "What it does"],
        "rows": [
            ("silver_consultant", "4", "Cleans ids and emails; checks office and working hours"),
            ("silver_skill", "1", "The 20 canonical skills with a normalized alias key"),
            ("silver_consultant_skill", "3",
             "Rating 1-10 becomes 1-5; latest valid survey row wins"),
            ("silver_client", "1", "Distinct client names from the project records"),
            ("silver_project", "2", "Project ids normalized; the client must exist"),
            ("silver_assignment", "2", "Ids must exist; allocation 0-100; start not after end"),
            ("silver_request_checked", "0", "Parses both timestamp formats; sets reject_reason"),
            ("silver_request", "6", "Rows with no reject_reason"),
            ("silver_rejects", "0", "Rows with a reason, e.g. unknown_requester"),
        ],
        "total": "19 expectations in total. A row that fails one is dropped from silver and only "
        "counted.",
        "examples": [
            ("Ids and emails", "' C001 ' becomes 'C001'; an upper-case email with spaces becomes "
             "lower case and trimmed."),
            ("Latest survey wins", "In the generated files C012 rated Machine-Learning 1 in "
             "May and 6 in November: kept as proficiency 3, 9 years."),
            ("Unknown person", "Request R0121 names requester c900, who is not in HR: it goes "
             "to silver_rejects as unknown_requester."),
        ],
        "notes": (
            "Silver is where the cleaning lives. Nine objects: the seven entities, the same "
            "shape as the Lakebase tables, plus silver_request_checked (a helper that decides "
            "each request's reject_reason) and silver_rejects.\n"
            "Two different ways to lose a row. Expectations (19 in total) are data-quality rules "
            "written as CONSTRAINT ... EXPECT ... ON VIOLATION DROP ROW: a failing row is "
            "dropped from silver and only counted on the pipeline's data-quality tab. Unknown "
            "people are different: they are kept in silver_rejects with a reason so someone "
            "could fix the source.\n"
            "The examples are fictional rows from the generator, checked against its output "
            "(C012 is consultant 12, whose canonical Machine Learning entry is proficiency 3 "
            "and 9 years): the three boxes show an id and "
            "email being normalised, two survey answers for the same person and skill where the "
            "latest wins and rating 6 becomes proficiency 3 (rating divided by two, rounded up), "
            "and a rejected request.\n"
            "Likely question: 'What does expectation mean?' A quality rule the pipeline checks "
            "on every row, with a stated action when it fails."
        ),
    },
    {
        "kind": "stage_gold",
        "title": "Stage detail: gold and API shapes",
        "rows": [
            ("gold_skill_coverage",
             "skill, office, consultant_count, avg_proficiency",
             "Consultants per skill and office (40 rows)",
             "GET /api/analytics/skill-coverage",
             "items: skill, office, consultant_count, avg_proficiency"),
            ("gold_skill_demand_supply",
             "skill, request_count, supply_count",
             "Requests per skill versus people at level 3 or more (20 skills)",
             "GET /api/analytics/demand-supply",
             "items: skill, request_count, supply_count"),
            ("gold_collab_flow",
             "requester_office, expert_office, status, request_count",
             "Requester office to expert office, by status (16 rows)",
             "GET /api/analytics/collab-flow",
             "items: requester_office, expert_office, status, request_count"),
        ],
        "shapes": [
            ("Consultant", "id, name, office, timezone, working hours, available, skills[]. "
             "The detail adds assignments and requests made and received."),
            ("My profile", "The consultant detail plus sent_pending, received_pending and "
             "allocation (as_of, current, capacity, monthly timeline)."),
        ],
        "notes": (
            "Gold is three aggregate tables, each shaped for one chart. The matching API "
            "response is the same columns wrapped in an items list, validated by a Pydantic "
            "model, so a chart reads exactly what gold holds.\n"
            "Definitions: location means office (US or India); supply means proficiency of 3 or "
            "more; demand is every request; collaboration flow is requester office to expert "
            "office by status.\n"
            "Below: the two entity shapes in one line each. A consultant list item carries the "
            "skills; the detail adds assignments and requests. The personal profile wraps a "
            "detail with open-request counts and the allocation timeline.\n"
            "Likely question: 'Why not let the chart code aggregate?' Aggregating in the "
            "pipeline gives one definition of each metric, checkable in the SQL editor."
        ),
    },
    {
        "kind": "table",
        "title": "Databricks features I used, and why",
        "headers": ["Feature", "What I used it for", "Why"],
        "widths": [2.4, 5.2, 4.733],
        "row_h": 0.58,
        "rows": [
            ("Free Edition",
             "Serverless compute; one Lakebase project, one warehouse, one pipeline",
             "Limits shaped decisions; the app stops after about 24 hours"),
            ("Databricks Apps", "Hosts the React and FastAPI app as one deployable",
             "Platform sign-in and identity headers; no login screen to build"),
            ("Lakebase", "Managed Postgres for people, skills, projects, requests (7 tables)",
             "Required by the brief; keys and constraints fit app data"),
            ("SQL warehouse", "Runs the three analytics queries over gold tables",
             "Summaries over everyone belong in a query engine"),
            ("Unity Catalog", "The schema, the raw_extracts volume and grants to the app",
             "One governed place for tables and files; least privilege"),
            ("Lakeflow pipelines", "SQL pipeline with Auto Loader and 19 expectations",
             "Lineage, quality rules and incremental loads built in"),
            ("Bundles", "databricks.yml declares app, schema, volume, pipeline, grants",
             "Repeatable, reviewable deploys instead of clicking"),
            ("CLI and OAuth", "CLI login, deploy and upload; OAuth tokens for Lakebase",
             "No stored passwords; one tool for the whole workflow"),
        ],
        "notes": (
            "One row per feature, in the order a reader meets them. Free Edition first because "
            "its limits shaped the design: one Lakebase project, one SQL warehouse (looked up by "
            "name, not created), one pipeline, serverless compute, and an app that stops after "
            "about 24 hours, so the demo needs a warm-up.\n"
            "Apps hosts the one deployable and supplies sign-in. Lakebase is the app's Postgres. "
            "The SQL warehouse answers analytics queries. Unity Catalog holds the schema and the "
            "volume and grants the app's service principal read access. Lakeflow Declarative "
            "Pipelines run the SQL with Auto Loader and expectations. Declarative Automation "
            "Bundles describe all of it in databricks.yml. The CLI deploys, and OAuth replaces "
            "passwords: the CLI uses it to log in, and the app mints a token for Lakebase.\n"
            "Likely question: 'Which of these were hardest?' Permissions: the first live deploy "
            "found two wiring bugs unit tests could not see."
        ),
    },
    {
        "kind": "table",
        "title": "Why these choices, not the others",
        "headers": ["Decision", "Alternative", "Why not"],
        "widths": [2.0, 3.6, 6.733],
        "row_h": 0.7,
        "rows": [
            ("App data store", "Serve the app from the SQL warehouse",
             "The brief requires Lakebase; Postgres gives keys, constraints and quick lookups"),
            ("Analytics store", "Compute charts live from Lakebase",
             "Summaries over everyone belong in the warehouse and show consolidation"),
            ("Pipeline", "Notebooks or Python jobs",
             "Declarative SQL gives lineage, expectations and Auto Loader with little code"),
            ("Deployment", "Click resources together in the UI",
             "Not repeatable or reviewable; the bundle redeploys everything"),
            ("Scope", "Build create and edit too",
             "More to build, secure and test; a deployed read-only skeleton comes first"),
            ("Syncing stores", "Copy Lakebase to Delta automatically",
             "CDC sync is unsupported on Free Edition; both load from one original"),
        ],
        "notes": (
            "One decision per row: the alternative, and why not. Several are covered in the main "
            "deck (read-only scope, the two stores, the SQL pipeline); this is the technical "
            "version.\n"
            "The sync row is a constraint, not a preference: Free Edition does not support "
            "Lakebase-to-Delta sync (CDC), per the workspace recon, so both stores load from "
            "the same generated original (Lakebase with make seed, silver through the "
            "pipeline). The silver check compares silver with the generator's output, not "
            "with live Lakebase.\n"
            "Likely question: 'Would you choose notebooks in a real project?' Possibly, for "
            "heavy Python transformations; here every step is a SQL select, which SQL pipelines "
            "express with the least code."
        ),
    },
    {
        "kind": "ui_map",
        "title": "UI components and data fetching",
        "layout": ["Layout", "Header, main navigation, “signed in as”. Wraps every page."],
        "routes": [
            ("/", "Home", "Allocation chart"),
            ("/discover", "Discover", "Filters, results"),
            ("/consultants/:id", "Consultant", "Skills, projects, requests"),
            ("/projects", "Projects", "List"),
            ("/projects/:id", "Project", "Team and details"),
            ("/requests", "Requests", "Status and kind filters"),
            ("/analytics", "Analytics", "3 charts, table view"),
        ],
        "shared": [
            ("QueryState", "Loading, empty, error, warming"),
            ("Pagination", "Pages of results"),
            ("RequestsTable", "Home, profile, Requests"),
            ("Section", "Titled block"),
            ("Coming-soon button", "Opens the dialog"),
            ("EmptyPage", "Nothing here yet"),
            ("ChartBody", "Chart, caption, data table"),
        ],
        "data": [
            ("useApiQuery + TanStack Query", "Data or ApiError; warming on 503 or a slow call"),
            ("Typed client (openapi-fetch)", "Only way the UI calls the API"),
            ("schema.gen.ts", "Generated from backend/openapi.json"),
        ],
        "notes": (
            "Top to bottom: one Layout wraps seven routes (react-router). Pages use shared "
            "pieces: QueryState gives every page distinct loading, empty, error and 'waking up' "
            "states (R6); ComingSoonButton is the in-place write action (R3); ChartBody wraps a "
            "chart with a plain-English caption and a 'show data as a table' fallback.\n"
            "At the bottom is the data layer: pages call the API only through a typed client "
            "generated from the API's OpenAPI file (R5), so a backend change that breaks the UI "
            "shows up as a type error. useApiQuery turns the client's result into data or a "
            "thrown ApiError and adds the 'warming' flag.\n"
            "Likely questions: 'Why TanStack Query?' It handles caching, retries and loading "
            "states so pages stay small. 'Where are the charts?' Four recharts components: three "
            "on Analytics, one on Home."
        ),
    },
    {
        "kind": "api",
        "title": "API design: 14 read-only routes",
        "groups": [
            ("Health", ["GET /api/health", "GET /api/health/deep"]),
            ("Me", ["GET /api/me", "GET /api/me/profile"]),
            ("Consultants", ["GET /api/consultants", "GET /api/consultants/{consultant_id}"]),
            ("Skills", ["GET /api/skills"]),
            ("Projects", ["GET /api/projects", "GET /api/projects/{project_id}"]),
            ("Requests", ["GET /api/requests"]),
            ("Roadmap", ["GET /api/roadmap"]),
            ("Analytics (warehouse)", ["GET /api/analytics/skill-coverage",
                                       "GET /api/analytics/demand-supply",
                                       "GET /api/analytics/collab-flow"]),
        ],
        "callouts": [
            ("Typed contract", "FastAPI writes openapi.json; TypeScript types are generated "
             "from it; the UI uses only the typed client."),
            ("Paging and filters", "Paginated lists (consultants, projects, requests, skills) "
             "return items, total, limit, offset. Default limit 25, skills 100, max 100. "
             "Analytics and roadmap return just items."),
            ("Errors", "Body is {detail}. 404 unknown id (text). 422 invalid input (a list of "
             "field errors). 405 any write. 503 database or warehouse unavailable."),
            ("Identity and health", "401 only on /me and /me/profile when deployed with no "
             "identity; no id comes from the client. /health/deep reports a degraded part "
             "with HTTP 200 and a status field."),
        ],
        "notes": (
            "Fourteen routes, all GET, grouped by resource. Consultants filter by skill, minimum "
            "proficiency, location, availability and a text search; requests filter by status "
            "and kind. Consultants, skills, projects, requests and /api/me/profile read "
            "Lakebase. /api/health is a simple liveness check; /api/health/deep probes Lakebase, "
            "the warehouse and the volume; /api/me reads the identity headers; /api/roadmap is a "
            "static list; the analytics routes read the SQL warehouse.\n"
            "The four paginated lists (consultants, projects, requests, skills) share one "
            "envelope: items, total, limit and offset, with limit capped at 100 and a default "
            "of 25 (100 for skills). The analytics routes and /api/roadmap return just an "
            "items list. The contract is the OpenAPI file: FastAPI generates it, the frontend "
            "types are generated from it (R5).\n"
            "Errors have a body with a detail: a text message for 404 (unknown id), 405 (any "
            "write method under /api) and the sanitized 503 when Lakebase or the warehouse is "
            "unavailable; for 422 (invalid input, from Pydantic) detail is a list of field "
            "errors. 401 applies to /api/me and /api/me/profile when deployed with no identity. "
            "/api/health/deep does not use an error code: it returns HTTP 200 and a status "
            "field that says ok or degraded, with the state of each component.\n"
            "Likely questions: 'Where can I try it?' The app serves interactive docs at /docs. "
            "'Why no POST?' Decision 1. 'What does 405 mean?' The server understands the "
            "address but not that action."
        ),
    },
]


BACKUP = [
    {
        "kind": "divider",
        "title": "Backup: evidence and process",
        "items": [
            "Pipeline graph",
            "silver_rejects in the Catalog",
            "More screens: project, requests",
            "Security and testing",
            "Review loop in numbers",
            "Where AI helped, where I intervened",
            "Requirements R1 to R12",
        ],
        "notes": (
            "Divider: everything after this slide is supporting evidence: the pipeline as seen "
            "in Databricks, the project and requests screens, security and testing, the review "
            "loop in numbers, the AI-versus-me table and the full requirement list. The "
            "architecture, "
            "data model, API and UI are in the technical deep dive before this."
        ),
    },
    {
        "kind": "wide",
        "title": "Pipeline in Databricks: the graph",
        "key": "09-pipeline-graph",
        "crop": None,
        "image_h": 4.5,
        "card_h": 0.45,
        "callouts": [
            "The graph after a run: four bronze, nine silver and three gold tables, built from "
            "files in the volume.",
        ],
        "notes": (
            "The pipeline as Databricks draws it after a run: raw files on the left, bronze "
            "tables, the silver layer in the middle and the three gold tables on the right. "
            "The graph is what a non-technical audience can follow: raw to clean to summary.\n"
            "Likely question: 'Who draws this?' Databricks, automatically, from the SQL "
            "statements: that is the lineage view."
        ),
    },
    {
        "kind": "hero",
        "title": "Pipeline in Databricks: silver_rejects",
        "key": "10-silver-rejects",
        "crop": (0.275, 0.262, 0.62, 0.53),
        "label": "The 8 rejects",
        "callouts": [
            "Requests that name a person missing from the HR roster.",
            "The reason column says unknown_requester or unknown_expert.",
            "The raw ids are kept as exported, so someone can fix the source.",
        ],
        "notes": (
            "The silver_rejects table in the Catalog explorer: eight requests, each with a "
            "reason. They are kept instead of silently disappearing. The screenshot is "
            "cropped to hide the file-path column and the workspace's schema name.\n"
            "Likely question: 'Who fixes the rejects?' In a real firm, the owner of the "
            "request-log system; here they show that the checks work."
        ),
    },
    {
        "kind": "hero",
        "title": "More screens: a project",
        "key": "06-projects",
        "crop": (0.0, 0.03, 0.62, 0.72),
        "label": "Project detail",
        "callouts": [
            "The client and how many people are on the team.",
            "Each person's role and dates.",
            "Names link to the consultant profiles.",
        ],
        "notes": (
            "A project page from requirement R2: client, team size and the team with role "
            "and dates. The projects list has 40 projects; each opens a page like this.\n"
            "Likely question: 'What is allocation?' The share of a person's time on the "
            "project; the column is to the right of this crop."
        ),
    },
    {
        "kind": "hero",
        "title": "More screens: requests",
        "key": "07-requests",
        "crop": (0.0, 0.047, 0.55, 0.525),
        "label": "All requests",
        "callouts": [
            "120 requests, filtered by status and kind.",
            "Skill, kind (session or review) and status on every row.",
            "Requester names link to their profiles.",
        ],
        "notes": (
            "The Requests page from requirement R2: all 120 requests with filters for status "
            "(open, accepted, completed, declined) and kind (session or review).\n"
            "Likely question: 'Is a review the same as a session?' No: a session is a "
            "knowledge-sharing call; a review is a technical review of someone's work."
        ),
    },
    {
        "kind": "security_testing",
        "title": "Security and testing",
        "security_label": "Security",
        "security": [
            "Identity comes from the headers Databricks Apps adds: it shows who is signed in and "
            "finds your own profile (email checked for length and shape first). Locally a "
            "labelled dev user. Deployed, /api/me and /api/me/profile return 401 if no identity "
            "arrives.",
            "Read-only: writes under /api return 405.",
            "No secrets in git: the database password is a short-lived token; .env is ignored.",
            "Seeding issues two grants (schema USAGE, table SELECT) as text with a quoted role "
            "name, because Postgres cannot bind values in DDL. The warehouse path uses its own "
            "connector client with the schema bound as a parameter.",
            "Known issue: header values are not fully validated for display (TODO).",
        ],
        "tests_label": "Backend tests after each step",
        "tests": [("Step 1", 10), ("Step 2", 46), ("Step 3", 240), ("Step 4", 251),
                  ("Step 5", 280), ("Step 6", 336), ("Step 7", 426), ("Step 9", 491)],
        "tests_note": "Frontend: 88 tests (7 at Step 3, 52 at Step 4, 63 at Step 7). Smoke "
        "script on the live app: 15/15 checks pass (11 at Step 5, 14 at Step 7).",
        "notes": (
            "Security in plain words: the app relies on the sign-in Databricks provides, "
            "refuses every write, and keeps no secrets in the repository. The database password "
            "is a token that expires about hourly and is minted at connect time.\n"
            "Testing: backend tests run the real app on a throwaway SQLite database, with the "
            "warehouse faked at one boundary. That proves logic, not wiring; the live deploy "
            "caught two bugs those tests missed (a timeout setting passed to the wrong object, "
            "and an environment variable that overrode the database name). So a smoke script "
            "calls the deployed app: 15/15 checks pass, including analytics through the real "
            "warehouse.\n"
            "Likely question: 'Why trust the header?' The Databricks proxy sets it and blocks "
            "unauthenticated callers; the profile lookup checks the email's length and shape; "
            "validating the header values more fully is a listed TODO."
        ),
    },
    {
        "kind": "review_loop",
        "title": "The review loop in numbers",
        "rounds_label": "Review rounds per step (14 in total)",
        "rounds": [("Step 1", 2), ("Step 2", 2), ("Step 3", 4), ("Step 4", 2),
                   ("Step 5", 1), ("Step 6", 1), ("Step 7", 1), ("Step 9", 1)],
        "caught_label": "What review caught",
        "caught": [
            "Deep links and reloads returned 404 (Step 4)",
            "A page stuck on “warming up” forever (Step 7)",
            "Chart tests that never checked plotted values (Step 7)",
            "A bare make would reseed the database (Step 2)",
        ],
        "skipped_label": "Skipped, disputed or not re-reviewed",
        "skipped": [
            "Identity header validation for display: skipped, TODO in code",
            "Query models: asked for in Step 3, fixed there",
            "Step 3 hit the round cap: four open points, I skipped one and fixed three",
            "Last fixes in Steps 3, 4, 5, 6, 7 and 9 verified by tests and live checks, "
            "not re-reviewed",
        ],
        "notes": (
            "Counts are tallied from each step's log: 2, 2, 4, 2, 1, 1, 1, 1 rounds for steps "
            "1, 2, 3, 4, 5, 6, 7 and 9, so 14 rounds in total. Step 8 is this deck.\n"
            "Rounds were capped near the deadline: from Step 4 on, after the first or second "
            "round I verified the fixes with tests, a redeploy and the smoke script rather than "
            "another review.\n"
            "Step 3 is the example of a judgement call: after the cap, four blocking points "
            "remained; I chose to skip identity-header validation (marked TODO) and fix the "
            "other three, including query models for filters.\n"
            "Likely question: 'Why not review until clean?' Diminishing returns near the "
            "deadline; the honest limit is on slide 'What I cut'."
        ),
    },
    {
        "kind": "ai_vs_me",
        "title": "Where AI helped, where I intervened",
        "headers": ["Area", "AI helped", "I intervened"],
        "rows": [
            ("Data sources", "Proposed a regional split with an invented EMEA office",
             "Checked the site (two offices); chose the departmental split"),
            ("Deploy", "Health checks and bundle resources; unit tests passed",
             "Live deploy exposed two bugs the tests missed; fixed them"),
            ("Review loop", "A second model family reviewed each build step",
             "Decided each stuck case, e.g. skip header checks, fix the rest"),
            ("Web app", "Built the pages and the server",
             "Review found the deep-link 404; I found 58 TypeScript errors (strict missing)"),
            ("Pipeline", "Wrote the SQL, extracts and the verifier",
             "Real deploy rejected the file pattern and needed folders first; fixed"),
            ("Privacy", "Proposed seeding my identity from a git-ignored file",
             "I chose that over a 61st consultant; review removed a personal schema name "
             "from a plan"),
            ("Scope", "Built the analytics page and charts",
             "I cut Tier 3 to protect the deploy and the deck"),
        ],
        "source": "Source: docs/ai-log.md",
        "notes": (
            "Seven moments from the AI log, one per area. The pattern: AI is fast at producing "
            "code and plans, but it proposed things that were not true (an office that does not "
            "exist), and unit tests could not see wiring bugs only a real deploy showed.\n"
            "My job was scope, trade-offs, privacy, and checking claims against the real world. "
            "The full log, with dates, is in docs/ai-log.md.\n"
            "Likely question: 'Did you review the AI's code?' Yes; plus a second model reviewed "
            "it, and the live smoke check ran against the deployed app."
        ),
    },
    {
        "kind": "requirements",
        "title": "Requirements R1 to R12",
        "headers": ["ID", "Requirement", "Status"],
        "rows": [
            ("R1", "Discovery: filter people, open a profile", "Done: Discover and profile"),
            ("R2", "Projects and requests views", "Done: lists, detail, filters"),
            ("R3", "Read-only; actions say “coming soon”", "Done: writes return 405"),
            ("R4", "Identity and security", "Done; header check is a TODO"),
            ("R5", "Typed contract: OpenAPI to TypeScript", "Done: generated types"),
            ("R6", "Loading, empty, error, warming states", "Done on every page"),
            ("R7", "Deployed on Free Edition, with smoke test", "Done: 15/15 live checks"),
            ("R8", "Consolidation pipeline", "Done: silver equals original"),
            ("R9", "Analytics from the SQL warehouse", "Done: three charts"),
            ("R10", "Tier 3: utilization, time-zone overlap", "Cut: next steps"),
            ("R11", "Presentation deck", "This deck"),
            ("R12", "Personal Home", "Done: skills, requests, allocation"),
        ],
        "notes": (
            "The full list of requirements from the spec, with status. R3 was amended on "
            "2026-12-29: write controls became enabled buttons that open a 'coming soon' dialog. "
            "R12 (personal Home) was added the same day. R10 (Tier 3) is the only one cut.\n"
            "Likely question: 'Which requirement was hardest?' R7 and R8: deployment wiring and "
            "proving the pipeline output equals the original data."
        ),
    },
]
