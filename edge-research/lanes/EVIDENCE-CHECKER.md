# Blind checker for evidence notes: in force from DESIGN A23 item 11 (committed 2026-11-25)

**Job:** judge whether each evidence note's rating matches the rating scale's words, from the note alone.

## Workspace: isolated
- A folder outside `~/Projects/Algo Trading`, prepared by the gatekeeper's script. You are a separate session, never a subagent of another chat. It holds only this brief (`BRIEF.md`),
  `SCALE.md` and `notes/`.
- Read nothing else on this computer. No web, no papers, no data. You are a fresh session for each batch of notes.

## What to do
Check **every** note in `notes/`, never a chosen few. For each note write one line in `VERDICTS.md`:

`<note file> | PASS or BOUNCE | <field> | <one sentence>`

- **PASS:** the note's own entries (studies, peer review, markets, samples, replication, out-of-sample evidence, the evidence
  against) meet the sentence of the scale the note cites for its rating.
- **BOUNCE**, naming the field, when:
  - the rating is higher than the note's entries support under the scale's words;
  - the rating is lower than they support (say so the same way);
  - a field is empty or says nothing checkable (for example an effect size with no table or page);
  - "the evidence against" shows no search;
  - a note carries a **scout block** (a block of fields per printed trading rule) and one of its fields is empty, a printed
    figure has no table and page, a figure's unit is not stated as printed, or arithmetic of the note's author is not marked
    as such ("not stated in the paper" and "not printed" are valid entries);
  - the note records a number or a direction after 2024-12-31;
  - the rating reaches "moderate" only through a source marked `locked period seen`.

Judge the note against the scale only. You do not know what the notes are used for, and you do not guess whether the effect is real.
