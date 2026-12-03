# GapCaster trial: protocol amendment 10 (data-quality disclosure after the data lock)

Published on this trial site on 3 December 2026, after round 2 closed at 16:00 Taipei time and after its results were first published. The same text is Amendment 10 of the project's evaluation protocol, docs/eval-protocol.md, at github.com/tedinroc/gapcaster (branch stage2).

## Amendment 10: data-quality disclosure after round 2's data lock (3 December 2026)

Dated 3 December 2026, Taipei time. Written after round 2's data lock (16:00) and after the trial results were first published: branch `stage2` was pushed at about 17:20 that day (commits `447399a` and `d7ecf50`). It is not part of the tag. **It is mainly a disclosure.** It changes no number computed under section 8 and Amendments 1–9, and nothing about round 1. The few points where it departs from earlier rules are listed at its end. Every trial number stands as computed by `analyze.py` and frozen at 16:00 on 3 December (Amendment 9, item 2).

**Reason.** A check of the trial report's per-person tables found answer rows that are identical across codes, and describer times that cannot reflect the task. The protocol has no rule for either:
- "No counted submission is removed because of its answers" (Amendment 2, item 9).
- "Nothing is dropped or chosen by result" (Amendment 7, item 6).
- Repeats under different open codes "cannot be ruled out or checked" (Amendment 2, item 9).

This amendment does four things:
- It records what was found.
- It shows an exploratory side by side next to the pre-registered results, never in their place (in the manner of section 9).
- It corrects text in the README, the judges' guide and the slides that relied on records now in question, and records the clarity edits made the same evening (item 5).
- It resolves the open question of publishing full participant codes.

**When it was made, and from what.**
- **When.** The check started shortly before the push and finished after it. The latest round whose results had been seen was still the tag round, rows 0–13, as in Amendments 7–9. Elephants Dream had been read, on the tag, on 25 November. Every trial result (round 1, round 2 and the pooled analysis) had been seen by then. The criteria of the side by side (item 4) were set after the results, and the facts of item 1, had been seen.
- **Sources.**
  - The public trial report's per-person tables.
  - The names of the trial inbox's stored records (kind, code, time received), as in Amendments 8 and 9.
  - The trial site's code, including a local test that sent nothing.
- **What was not read.** No record's content beyond what the report publishes was read for it.
- **Why after 18:00.** The text changes of item 5 are made after 18:00 on 3 December 2026. That limit is this protocol's own (Amendment 7, item 7). The contest's final deadline is 17:00 on 4 December 2026, Taipei time.

**Changes.** Section 8 and Amendments 1–9 stay as written; their text is not edited.

1. **What was found.**
   - **Identical listener rows.** 9 of the 18 counted listeners (11 blind or low vision, 7 sighted) fall into 3 sets of rows identical in all 16 answers the report shows per listener: one set of 5 codes (4 blind or low vision, 1 sighted) and two sets of 2 (sighted).
     - In the set of 5, clip B's comprehension question is unanswered and clip A's is answered.
     - One more blind or low-vision row agrees with the set of 5 on every answer it gives and leaves four ratings blank. It is not identical, so it is not in a set.
   - **Listening times.** Playing both clips plain and then described takes about 330 s. Checked for all 18 counted listener codes: for 6 of them (4 of the 11 blind or low-vision listeners, 2 of the 7 sighted), the listening result was received less than 330 s after the code's first consent record, between 6 s and about 4 minutes; 4 of these 6 are in the sets. This does not show by itself that the audio was not played: answers can be given before a code exists, and a consent record can arrive late.
   - **Identical describer records.** Two describers' edited-half measures are identical in every share, lines added, edit distance and mark count: one counted describer, and one open describer who answered that they had no experience. Their times and ratings differ.
   - **Describer times outside the task.**
     - One counted describer's from-scratch half recorded about 95 minutes for 42 s of film. It is the half with a timed stretch over 60 minutes that the report counts. It gives that describer's ratio of 0.04; without it the ratio is 0.25.
     - One open describer who answered that they had no experience recorded under 10 s on three halves. It also sent records again after its final page; the last record received in the window is used (Amendment 2).
2. **What the trial site allows.** No cause has been established.
   - A listening result can be sent with a code alone, and the page does not record whether any recording was played.
   - When one browser tab is pointed at a new code, the listening page reloads without clearing its form. In Firefox the browser can restore the previous answers under the new code. The rows found differ from what this alone produces.
   - The review pages keep progress per browser and clip half, not per code, and 換另一個人 does not clear it.
   - The inbox keeps no identifier (Amendment 2, item 9).
3. **The pre-registered results stand.**
   - The targets are judged only on the analysis of section 8.5 and Amendments 1–9: listeners 3.50 of 5 (n = 11), not met; describers 1.02 (n = 5), not met.
   - Every other value in the trial report also stands as computed.
   - Under item 1, nothing is removed, merged or relabelled as fraud.
   - A participant who gives Ted their own code can still ask for deletion, as the consent form says. A deletion is reported as a withdrawal, as a count only (Amendment 2).
4. **An exploratory side by side, not pre-registered.**
   - It is added to the trial report under "Data quality (Amendment 10)". Its criteria are applied to every code:
     - **(a)** where listening results are identical across codes in every answer the report shows, one row of each set is kept, in the group most of the set belongs to; where a describer's edited halves, taken together, match another code's in every share, lines added, edit distance and mark count the report shows (their times may differ), a counted describer's are kept and the other code's edited halves are left out of the time measures (its ratings stay);
     - **(b)** a half with under 10 s of active time, or with a single timed stretch over 60 minutes, is left out of the time measures.
   - Groups smaller than 3 are not shown.
   - **Results.**
     - Under (a), the blind and low-vision listeners' mean overall rating has a median of 4.00 (n = 8). This is not a result against the target, which stays not met at 3.50 (n = 11).
     - Their rated understanding (1 to 5) still rises with the draft: clip B 1 → 4, clip A 2.5 → 4 (n = 8). The described version is always heard second, so the rise includes the effect of hearing the clip twice (section 8.5).
     - The describers' median stays 1.02 (n = 5) under (a) and under (a) with (b).
     - Cuts of whole describers, which are not among the criteria, move it either way: 1.19 (n = 3) without the two counted describers in question, and 0.69 (n = 4) without the one with the least total time.
5. **Text corrections.** In the README, `docs/RESULTS-B70.md`, `docs/JUDGES.md` and the slides (the clarity edits also name the other files they touch):
   - **Reworded.** The line "2 of 5 experienced describers edited in 4 % and 36 % of their from-scratch time" (the slides: "4–36 %") no longer leads. It now gives all five counted describers' ratios beside the two under 0.5, and notes that both of those records are among those of item 1. Naming only the two lowest of five would be choosing by result (Amendment 7, item 6), so all five are shown.
   - **Reworded.** "Understood more" now reads "rated their understanding higher". The understanding item is a rating from 1 to 5 (section 8.4), and the comprehension answers have not been judged.
   - **Added.** Each listener rise now also gives its value with identical submissions counted once, beside the published value: in the README, `docs/RESULTS-B70.md` and `docs/JUDGES.md`, and on the slides in the trial slide's headline. The slides' summary tiles show clip B's rise, which is the same counted once (1 → 4, n = 8), and clip A's (3 → 4), whose counted-once value (2.5 → 4) is in the trial slide's headline; they point to the trial slide.
   - **Added.** A short data-quality note (on the slides, on the trial slide), pointing to the side by side in the trial report (item 4).
   - **Added.** Beside the newcomers' would-use median, the counted describers' median on the same question (3 of 5, n = 5), in the README, `docs/RESULTS-B70.md`, `docs/JUDGES.md` and on the trial slide.
   - **Clarified.** The slides' summary tiles name the clip their rise is for (clip B, chosen by a rule that favours the draft, section 8.2). The promises slide shows the trial targets' status (not met). The cost slide gives the describers' median edit ratio (1.02, n = 5; target not met).
   - **Named.** Where the README and the docs list the changes after the text freeze, they name this amendment.
   - **Clarity edits, the same evening.** Wording that adds no trial value beyond those above: the title slide names the intended buyers (describers at studios and broadcasters whose films cannot be uploaded); the workflow slide adds that a voice artist can take the delivered files; the one-card slide adds row 3's power medians over each whole run, planted-error test included (card 0 182.4 W, both CPU packages 235.1 W), and row 1's idle power (card 0, 97.0 W), from `results/stage2-rc1/energy.txt`; the trial slide says "Analysis plan fixed in advance" in place of "Analysis plan and answer keys fixed in advance", adds the listeners' content and voice-clarity medians (4 of 5 on both clips) under their dot plot, says each round's n once where one round holds everyone, and its dot plots' key names only the rounds that have dots; the describer dot plot's axis reaches 2.5, so the 2.14 ratio is drawn at its value rather than at the 1.5 edge; the price slide says its cloud scenario is for buyers who can upload, and that films that cannot be uploaded are described by hand today; the go-to-market slide's buyer cell says "where the trial's invitations went" in place of "where the trial recruited"; the promises appendix adds the Stage I commitment to test prices with studios (proposal p.13: not done; a paid pilot is sought for February) and marks the low end of the describer range as a record in question; the plan appendix quotes the Stage I pilot plan ("Pilots via Taiwan AD associations"), marks it changed, and says that everyone counted came through the open link. The judges' guide puts the trial's results as bullets ahead of the list of what did not pass, which is unchanged, and adds a table of measured B70 values with their rows. The README adds a short summary under Start here, with the listener rise's counted-once value. The README and the judges' guide add the comprehension answers, not judged, to what is not measured. The tag results' README updates its trial line, and `SHA256SUMS` that file's hash. The English demo page adds a note on line 1 of its transcript. The YouTube description and the bhuntr project summary quote the listener values of the README's What worked list, with n, the clip-B rule and the heard-second caveat, and point to the trial report for the targets and data quality.
   - **Departure.** The "What worked" lists published at about 17:20 went beyond "the trial numbers … with the labels they need" (Amendment 7, item 7). The changes of this item are made after 18:00. Both depart from Amendment 7, item 7, and from Amendments 8 and 9, item 7, and this amendment records them.
   - **The video** carries no trial numbers (its segment 8 uses the variant without trial data) and is not changed.
6. **Labels in place of codes.**
   - The trial report's per-person values are listed under labels in place of the participants' open codes: V01–V11, S01–S07, D01–D05 and N01–N08. No value changes.
   - Section 8.6 asks for per-person values "under a code"; the consent form promises results under anonymous codes. Listing the values under labels departs from that wording of section 8.6; every per-person value is still shown, one row per participant.
   - An open code is what a person gives Ted to ask for deletion, and anyone who knows a code may ask (consent form, section 5), so codes are no longer listed.
   - The version first published on 3 December listed the full codes in the same order. It remains in the repository's history.
7. **Limitations, stated with the results** (added to the list of Amendment 2, item 9): "Some open submissions are identical across codes, and some describer halves have recorded times outside the task. They are counted as the rules say, and an exploratory side by side is shown next to the results (Amendment 10)."
8. **The video link.** Amendment 6, item 6, plans the link for 3 December. It may be added up to the contest's deadline, 17:00 on 4 December 2026, Taipei time; where the text says it is added on 3 December, that date is corrected to the day it is actually added.

**What stays the same.** Everything else, for both rounds:
- the targets and how they are computed;
- every number of the trial report;
- the freeze of round 1's numbers (12:00 on 30 November) and of round 2's and the pooled numbers (16:00 on 3 December);
- the rule that no counted submission is removed because of its answers;
- the rule that groups smaller than 3 are never shown on their own;
- the honesty rules of section 8.6, except that per-person values are listed under labels (item 6).

Sections 1–7, 9 and 10, Amendments 1–9 and [heldout-protocol.md](https://github.com/tedinroc/gapcaster/blob/stage2/docs/heldout-protocol.md) are not edited. This amendment departs from Amendment 7, item 7, and from Amendments 8 and 9, item 7, as item 5 says; from Amendment 6, item 6 (the video link added on 3 December), as item 8 says; and from section 8.6's "per-person values under a code", as item 6 says. Item 7 adds to the limitations of Amendment 2, item 9. It departs from nothing else.
