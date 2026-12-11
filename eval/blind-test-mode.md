# Mode T — blind test / backtest

Purpose: measure the skill against a real engagement without seeing the answer, using the same code path as a live run.

## Inputs (ask once)
1. Inputs pack: Drive folder / files / email subjects allowed.
2. **Cutoff date** (`as_of_date`): only sources dated on or before it; feature status, limitations and rate card as of that date.
3. **Do-not-read list**: the reference SOW, final scoping sheet, closure reports, status decks and any file whose name matches them (SOW, Statement of Work, Estimates, Closure, Engagement Report for that customer).
4. Reference to compare against (read only in step 6).

## Run
1. Connector check; print input coverage; log every file opened (name, ID, date).
2. **Leak filter:** drop search hits whose title matches the do-not-read patterns; log what was dropped.
3. Skip setup questions, interview and approval gates; apply archetype defaults; record every default as an assumption.
4. Run Sections 4–10 as normal, using only cutoff-valid facts. Leave legal entity and rates as placeholders if not in the inputs.
5. **Lock the estimate:** print total FDE hours, PM hours, weeks, row list and clause IDs, and a short hash (e.g. first 8 characters of the SQL result's statement ID). Create the Doc + Sheet (or .xlsx/.docx).
6. Only now read the reference. Score with `eval/scoring.md` and write the gap report: each gap → evidence → proposed skill edit (file, section, text) → owner.
7. Append one line to `eval/results.md` via a proposed edit (never edit silently).