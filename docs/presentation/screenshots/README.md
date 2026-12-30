# Deck screenshots

The deck (`docs/presentation/matchmaker.pptx`) embeds these ten files when they exist and shows a grey
"Screenshot needed: ..." box when one is missing. Take them from the **deployed** app (the app sits
behind the Databricks login, so you take them yourself), save them here as `.png`, then run `make deck`.

- Open the app from Databricks: Compute > Apps > the matchmaker app. Before capturing, run `make smoke`
  once so the database and warehouse are warm (the first request after idle can show "waking up").
- Browser window about 1280 px wide (any 16:10 or 16:9 shape works; the deck keeps the aspect ratio).
- Capture only the app, not the browser chrome. Zoom 100%. All data is fictional; the signed-in
  consultant's profile on Home and the profile page uses your own name, which is fine to show
  (decided 2026-12-29).
- **Privacy checklist (do this before saving each file):** no email address may be visible anywhere,
  including the Home and profile shots (crop or zoom so only the name shows; the header's "Signed in
  as ..." line and any profile email field are the usual culprits). Then re-check all ten images
  once more, including the Databricks pipeline and Catalog shots (09, 10), for emails, workspace
  URLs with a personal name, or tokens.
- Keep the files small enough to commit (a normal screenshot PNG is fine).

| File | Page to open (path on the deployed URL) | What must be visible |
|---|---|---|
| `01-home.png` | `/` (Home) | Header with the five nav links and "Signed in as ..."; the sections My skills, My projects, Requests I sent and Requests waiting for me with real rows. |
| `02-allocation-chart.png` | `/` (Home), scrolled to the allocation timeline | The allocation-over-time chart with its axis labels and legend; the Upcoming/Active/Past project list if it fits. |
| `03-coming-soon-dialog.png` | A consultant profile, e.g. `/consultants/5`, then press a write button (for example the request button) | The "coming soon" dialog open over the page, with its text and close button. |
| `04-discover-search.png` | `/discover` | A skill selected plus a minimum level, and the results list below it (several consultants with their skills and office). |
| `05-consultant-profile.png` | `/consultants/5` (or any id from a Discover result) | Name, office and time zone; the Skills list with proficiency and years; Assignments; Requests made and received. |
| `06-projects.png` | `/projects` (or `/projects/1` for the detail) | The projects list with client names and team sizes, or one project's team. |
| `07-requests.png` | `/requests` | The requests table with the status and kind filters visible and rows showing different statuses. |
| `08-analytics.png` | `/analytics` | All three charts in view (skill coverage by office, demand vs supply, requester to expert office flow) with their captions; zoom out the browser if needed. |
| `09-pipeline-graph.png` | Databricks workspace > Jobs & Pipelines > the matchmaker pipeline (the Lakeflow pipeline created by the bundle), graph view after a successful run | The whole graph: four bronze tables, the silver tables including `silver_rejects`, and the three gold tables, all showing as completed. |
| `10-silver-rejects.png` | Workspace > Catalog > the bundle's schema > `silver_rejects`, sample data tab (or run `SELECT * FROM silver_rejects` in the SQL editor) | The 8 rows with their reject reason (`unknown_requester` or `unknown_expert`). |

The deck embeds only a cropped region of each file (the crop box is in `scripts/deck_content.py`) and removes the rest of the pixels from the .pptx. Keep the crops tight for `10-silver-rejects`: the full image shows the workspace's personal schema name in the breadcrumb and the `_source_file` column. `09-pipeline-graph` shows only a truncated volume path.

If a file is not a `.png` the deck will not pick it up; convert it first.
