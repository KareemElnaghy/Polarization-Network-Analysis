# Stance labelling rules (Pipeline A, topic "Democratic vs Republican, 2016")

Agreed 2026-11-26. These rules apply to gold labels and to every LLM prompt that labels stance. One label per comment, for the comment's own author (Comment1).

## Labels

| Label | Meaning |
|---|---|
| `democratic` | The author is on the Democratic side. |
| `republican` | The author is on the Republican side. |
| `none` (`dont_know` in the Chowdhury prompts) | The author takes no side between the parties. |

## Default: no side

**Most comments take no side; do not force a label.** Choose `democratic` or `republican` only when the author *clearly* takes a partisan position. When in doubt, the label is `none`. (Added 2026-11-26 after the user's blind labels: 5 of the 7 disagreements with the draft were rows the user called `none` and the draft forced to a side.)

## Rules, applied in order

1. **Support decides.** If the author speaks for a party, its politicians (Clinton, Sanders, Obama, Kaine / Trump, Cruz, Rubio, Kasich, Pence) or its supporters, the label is that party.
2. **Criticism within a party keeps the author's party.** A comment that criticises a rival inside one party is labelled with that party when the text shows the author's camp. Examples: a Sanders supporter attacking Clinton is `democratic`; a Republican turning on Trump is `republican`.
   - **How the camp is known:** only from the text in front of the labeller, meaning Comment1 and, for context, Comment2. Signals are:
     - self-identification ("Bernie supporter here", "I registered Republican")
     - support for another candidate of the same party in the same comment ("Bernie would never…")
     - an argument made from inside the party ("the DNC rigged it against Bernie")
   - **Not used:** subreddit, user history or flair. These are not in the text, and using supporter-subreddit sides is ruled out for this project.
   - **No signal, no camp:** if the text shows no camp, rule 3 applies.
3. **Clearly attacking only one side counts as the other side.** If the author clearly attacks one party or candidate *as a political choice*, and rule 2 does not apply, the label is the *other* party. Examples: "Trump would be a disaster as president" is `democratic`; "never vote for Crooked Hillary" is `republican`; mocking "libtards" is `republican`. Passing remarks and mild jabs ("Trump hates this guy because he criticised him", "her joke was cringey") are not enough and are `none`.
4. **Otherwise `none`.** This covers:
   - facts, polls, results, questions and jokes
   - arguing with another commenter about facts or logic
   - policy talk with no party attached
   - criticism of both sides
   - mixed or unclear comments

## Reading the text

- Sarcasm counts as its intended meaning.
- Judge the author's own view, not views the author quotes or reports.
- **Mentioning a party is not a stance.** The label is the side the author is *on*, never the party the comment is *about*. This is the error that stopped the 5% `stance2` run: about 30% of its "republican" labels were comments attacking Trump.
- Use Comment2 only to resolve what Comment1 refers to ("he", "she", "your candidate"). Never copy Comment2's stance.

## Known hard cases

| Case | Example | Label |
|---|---|---|
| Mild jab | "Hillary's joke was cringey" | `none`, unless the comment goes further |
| Anti-Clinton comment from an unknown camp | "Then why are the Clintons so rich?" | `republican` (rule 3) |
| Anti-establishment voter backing both Sanders and Trump | — | `none` |
| Mocking a commenter who attacked one side | Reply mocks someone who attacked liberals | The side being defended, here `democratic` |
| Single-issue position without a party reference | A gun-rights argument | `none`, unless the comment ties it to a party or candidate (the user labelled one such post `none`) |

## Files

- Gold draft: `results/llm/stance_confusion/stance_gold_draft.csv` (150 rows: 30 per confusion flag plus 30 unflagged; my draft labels, not yet confirmed).
- Blind check: `results/llm/stance_confusion/stance_blind25.csv` (25 rows, comments only), labelled by the user without seeing the draft. Their labels are in `stance_blind25_user.csv`. They agreed with the draft on 18 of 25.
- **Gold v2 (current):** `results/llm/stance_confusion/stance_gold_v2.csv`, column `gold_v2`. It uses the user's 25 labels and the draft for the rest, with unsure draft sides set to `none`. Counts: 102 none, 38 democratic, 10 republican. Use this one to compare prompts and models. The set is still skewed toward hard cases, so it supports comparisons but not an absolute accuracy figure.
