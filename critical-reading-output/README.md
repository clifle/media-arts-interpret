# Critical reading output

Generated interpretive texts from the media-arts-interpret site are saved here,
one Markdown file per generation. The submission Worker (see `worker/`) commits
them when a visitor generates text on the site.

Each file records:

- the artwork title and the kind of text (critical reading, context essay, node
  narrative),
- the date and time (UTC) of generation,
- the **LLM model version** used,
- the source page,
- the generated text itself.

Filenames are `"<UTC-timestamp>__<kind>__<artwork-slug>.md"`, so they sort by
time.
