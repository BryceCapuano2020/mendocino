# Audit brief

You did not collect this data. Try to prove it wrong. Read `docs/contract.md`. Work in the repository root. No git, no publishing, no installs. Your notes go in `raw/<map>/audit-<subject>/`.

For every place in `maps/<map>/places/<subject>.json`, against its capture in `sources/<map>/` and, where you can, the live source:

1. Is the quote about this place, and not another of the same name?
2. Is it credited to the right person, work and year? A quote inside a quote is credited to the speaker, with the work it appears in.
3. Is it cut in a way that changes its meaning?
4. Is the rights value right? Not everything on a government site is public domain. Text by contractors, tribes, magazines and people is not. Copyright quotes stay under 15 words.
5. Do `from`, `to` and `fromIs` follow from a source, and not from a guess?
6. Is the position plausible for what the source says? Compare the named record. Is `precision` honest?
7. For captures named `-image.txt`, open the page image yourself and compare the words. These were typed by the collector, so the automatic check proves nothing about them.
8. Is anything there that should not be: details of bodies or private people in accidents since 1950 (historical testimony of killings and forced removal stays whole), a burial or archaeological site placed more finely than its source?

Fix clear errors in the JSON directly. Remove what cannot be supported. Do not add places. Run `node pipeline/check.mjs <map> <subject>` to 0 errors. Fetch in parallel, at most 6 at a time and 2 per site.

Report in under 200 words: how many places and quotes you checked, how many against the live source, each error found and what you did, and what you could not check.
