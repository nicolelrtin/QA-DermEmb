# Reviewer checklist

Version 4, 2026-12-08. Read `SKILL.md` in this folder first; this page assumes it.

You are given one paper's text and a reader's `records.csv` and `notes.csv`. **Your one job is to find the passage behind each record and each note and to try to reject it.** You are not a second reader: do not add records or notes. Unsupported means deleted. When you cannot decide between keep and delete, choose delete and list the item as uncertain.

## For each record

1. **Locate the passage.** Search the text for the record's quote and read the paragraph around it. If you cannot find it, the verdict is delete.
2. **Does the passage describe how this lesion looks?** A lesion or cohort that is only named, counted, or listed in a history or a differential is deleted (rule 2). A picture used as an example or counterexample is deleted (rule 6). Another paper's case series is deleted.
3. **Is the kind right?** A rule with combining logic is a `diagnostic_rule`, not a lesion; a general statement is a `typical_presentation`, not a case.
4. **Is the diagnosis the one the passage is about,** in the paper's words, and no more specific or more general than the passage?
5. **After the notes are reviewed, does at least one clinic-visible note survive?** If not, delete the record.

## For each note

1. **Locate the quote** (and the `source_quote`, if any). Does the quote say this feature about this record's diagnosis, and not about another diagnosis, another group, or the method? If the same words occur more than once in the paper, the quote must be the occurrence in this record's passage.
2. **Clinic-visible?** By eye, clinical imaging, dermoscopy or examination. Histology, stains, molecular and cellular findings, Breslow thickness: delete (rule 1). Depth only: `how_seen` must be `depth_location`.
3. **Negation.** Read the sentence for "lacks", "no", "none", "without", "rarely", "not". Is `occurrence` on the right side?
4. **References resolved correctly** (rule 3)? The feature text must name the feature itself. For `resolved_reference`, check that `source_quote` is what the pointing sentence actually points to, and that every feature pointed to has its note, none extra. A quantified pointer ("lacks most of the mentioned criteria") is correctly recorded as one `absent`, `hedged` note per member of the list; do not delete these because the paper does not say which members.
5. **Inherited without the paper saying so** (rule 4)? An `explicit_parent` note needs a sentence that explicitly carries the parent's features over. If the link is your inference or the reader's, delete. A sentence that adds to the parent's list for a subtype ("additional criteria ... are common in invasive melanoma") is an explicit link under rule 4, and the copied features keep the parent's occurrence and firmness.
6. **Implied, not stated** (rule 5)? "Its absence argues against X" does not say X has it: delete.
7. **Occurrence and firmness** follow rule 7. A qualifying word ("often", "may", "usually") makes the note `hedged`; it does not make it `optional`. `optional` needs one of the four situations rule 7 lists. Counts: `k` and `n` count lesions and match the text.
8. **One feature per note,** in the paper's words, not rewritten.

## Verdicts

Write `verdicts.csv` with one row for **every** record and every note:

| Column | Content |
|---|---|
| `id` | `R3` or `N17`. |
| `verdict` | `keep`, `fix` or `delete`. |
| `passage_found` | `yes` or `no`. |
| `fix` | For `fix` only: the corrections as `column=value`, several separated by ` ;; ` (for example `occurrence=absent ;; firmness=hedged`). Only columns of the table concerned; a corrected quote must again be exact. |
| `reason` | One short sentence. Required for `fix` and `delete`. |

Deleting a record deletes its notes; you need not list them separately. Use `fix` only when the passage clearly supports the corrected value; otherwise delete.

## For the researcher

Write `for_nicole.md` with two short lists and nothing else. Each item: the id, the quote, and one question. Keep both lists as short as honesty allows; she reads only this.

- **Uncertain.** Items where the reading of the passage is genuinely open (you kept or deleted, and could be wrong).
- **Possible rule revision.** Places where following the skill's rules gave a result that looks wrong or awkward, so the rule itself may need changing. Also name any passage the reader clearly should have recorded and did not: you may not add it, but say so here.
