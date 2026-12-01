# vidlib: naming (`naming.py`) and parts (`parts.py`, merging)

Both modules are pyright-strict and I/O-free. Their specs are fixtures:
`tests/fixtures/vidlib_titles.json` and `tests/fixtures/vidlib_parts.json`. Change a rule by
changing the code *and* the affected rows.

## From a page title to `People - Title - Collection`

- **Segments:** the title splits on a spaced dash (`-`, `–`, `—`) and `|`, never on a dash
  inside a word. Whatever follows the last `|` is marked `site` and guessed `skip`. Colons
  don't split: `Part 2: The Return` would come back as `Part 2 - The Return`.
- **Roles:** each segment has one. Any number can be people (split into names on
  `, & and x + ×`) or title (joined with `" - "` in their original order; `parse_name` reads
  every middle field back as one title, so a multi-segment title round-trips). There is one
  collection: `set_role` demotes the previous one to title.
- **Guessing** (`guess_roles`): the library first (a segment whose names are *all* known
  people; the last segment that's a known collection), then remembered skips, then position.
- **Matching is two-tier:** exact (`core.normalize`, as duplicate detection uses, or equal once
  every space is removed: `LemonadeStand` is `Lemonade Stand`) rewrites to the library's
  spelling without asking. Loose (`loose_key`: also accents, punctuation, every space) counts for
  the guess but only offers a suggestion; a loose key two library spellings share suggests
  nothing.
- `Draft.problems()` checks the result with `parse_name`, so naming and the library can't drift.

### Remembered skips (`skipped_segments`, schema 6)

Segments the user skips are remembered by `loose_key` (`Vocabulary.skips`) and guessed skip next
time, *after* known people and collections (a creator's name once skipped as a channel name is
still their name), and set aside before the position rules. Saving a name
(`/api/downloads`, `/api/downloads/<id>/name`) sends the segment roles; `naming.skip_changes`
compares them with a fresh guess: a segment skipped by hand is remembered, a remembered one
given a role is forgotten. `site` segments are never remembered: they're skipped by position,
not by choice.

### The page's forms

- Segments are listed people → title → collection → skipped (the name's order), each role's in
  title order; roles are still sent indexed by title position.
- **Pills** (`find_in_title`): whole-word runs of the title that are a known person or collection
  (exact or loose), longest first; the *first* mention of a person and the *last* of a
  collection, each with the title it leaves (`_without` tidies the gap: a dangling
  `&`/`and`/`with`/`ft.` goes, a field separator on either side survives once).
- ⚠️ The page applies `title_without` only from an answer for the title as it is *now*: a pill
  click clears every pill until the fresh answer arrives, or a quick second click would put the
  first name back.
- "Unknown" (any field) and "Clips" (collection) are fixed fill-ins in the page. Renaming, not
  downloading, fills a blank field with "Unknown" (`naming.fill_unknown`, in `Library.rename` and
  the rename preview via `fill_unknown: true`).
- Both naming answers carry `same_as`: library videos with the same match key, i.e. what
  duplicate detection would replace or park.

## Parts (`parts.py`)

Finds videos that are parts of one.

- The marker is read from the *title* only, at its start or end or as a `" - "` segment, in many
  spellings (`P1`, `Part1`, `Ep 2`, `Part II`, `Part Two`, `2/3`, `Part 1-5`). A
  sentence-opening marker followed by a small word is a title.
- Grouping ignores people and collection (crossovers) and the library's known names inside
  titles (a badly named file carries them): equal `loose_key` is *sure*, ≥80% shared words is
  *maybe*.
- A bare trailing number counts only in a set of two different numbers including 1: two copies
  of "Day 1" are one video twice.
- Dismissed sets live in `part_dismissals` (schema 4) and stay hidden until a new video joins.

## Merging (`Library.merge_plan` / `queue_merge`, `cli.run_merge`)

vidlib never joins anything itself. It runs the concatvid module
(`python -m toolboxcli.concatvid.cli`, so no `PATH` lookup) for its compatibility check,
normalization, length check and trashing of the parts; the merge screen's notes come from the
same `concatvid.core` checks.

- Merges queue on `PipelineStatus` (in memory) and run on the pipeline's thread between polls,
  so Pause/Stop now/`-H` apply and there's one heavy job at a time.
- The join is written to `_incoming/merge-<id>/` and moved into the root only once its parts are
  gone, i.e. concatvid's length check passed. Otherwise it stays there, `unverified`, for the
  page to discard.
- In the root it's `compressed` (sort only) when every part's status is in `DONE_STATUSES`, and
  new input otherwise. ⚠️ Not keyed on `backend`: rows recorded from folders or the JSON log have
  none, so keying on it would re-encode merges of already-compressed videos.
