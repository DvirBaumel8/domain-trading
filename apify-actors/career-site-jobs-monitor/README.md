# Career Site Jobs Monitor: New and Closed Jobs

Give it a list of companies. Each run tells you which jobs are **new** on their career sites and which were **closed** since your last run, so you never read the same job twice. It reads the public job boards of companies that use Greenhouse or Lever. Example rows (illustrative, made up):

| change | company | title | location | publishedAt | url |
|---|---|---|---|---|---|
| new | example-co | Data Engineer | Remote, Germany | 2026-12-20T09:00:00+00:00 | link to the job |
| closed | example-co | Office Manager | Berlin | 2026-10-02T08:30:00+00:00 | link to the job |

**Returns** one row per change: `change`, `company`, `source`, `title`, `location`, `department`, `workplaceType`, salary when the board publishes it, `publishedAt`, `firstSeenAt` and `url`.

**Cost:** pay per result. A new, closed or open job row is a result; error rows are not charged. The first run returns every open job, later runs only the changes. See the Pricing tab for current prices.

```json
{ "companies": ["lever:leverdemo"], "titleKeywords": ["engineer"], "monitorName": "engineers" }
```

## Who uses it

- **Recruiters and staffing agencies:** a new job is a reason to call. A job that closed is a call you can skip.
- **Sales teams:** hiring shows where a company is spending. Watch your target accounts.
- **Job seekers and job boards:** new jobs from the source, with the original link.

## How to use it

1. Paste the companies, one per line: a board link (`https://job-boards.greenhouse.io/company`, `https://jobs.lever.co/company`), `greenhouse:company`, `lever:company`, or only the board name.
2. Add words for the title or the location if you want fewer rows.
3. Run it once, then put it on a schedule in Apify. Set a maximum charge per run if you want a ceiling: what did not fit comes in the next run.

Use another **Monitor name** for each client or list. Each name has its own memory of the jobs already reported.

## Input

| Field | Meaning |
|---|---|
| `companies` (required) | Up to 500 boards per run |
| `titleKeywords`, `locationKeywords` | Keep a job when one of the words is in it |
| `output` | `changes` (default) or `all_open_jobs` |
| `monitorName` | The memory this run uses (default `default`) |

## Limits and honest notes

- **Paid Apify plans only.** On the free plan no board is read and nothing is charged. This rule is set by the Actor developer, not by Apify.
- Only Greenhouse and Lever boards. A company on another system gives an error row. Lever's separate boards for the EU (`jobs.eu.lever.co`) are not supported yet.
- The rows hold the facts of a job and a link to the original, not the job description.
- "Closed" means that the job is no longer on the public board. It may be filled, cancelled or hidden. A board that cannot be read never makes a job "closed", and a board that is suddenly empty must be empty in two runs in a row.
- Boards are read politely, one request a second for each system.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also keeps one named key-value store per monitor in your account (its name starts with `career-jobs-`), which holds the jobs already reported. Delete that store to start again.
