# Human validation sheets (post-freeze, exploratory)

Fill `sheet_<your name>.csv` (open in Excel/LibreOffice, keep UTF-8). 150 rows each; 30 rows are the same in both sheets (for agreement between you two). Judge only the text shown. Do not look up the thread. Texts are cut at 1,200 characters ("[…]").

Columns to fill:
- `side` = the side the author of the comment (comment_text) is on: **Dem**, **Rep**, **none** or **unclear**.
- `agreement_with_parent` = **agree**, **neutral** or **disagree** (comment_text versus parent_text).
- `confidence` = 1 (guess), 2 (fairly sure), 3 (certain).
- `note` = optional.

## Side (our LLM definition, from the stance prompt)
- Dem = the author is on the Democratic side; Rep = on the Republican side; none = the author takes no side (model value "dont_know").
- Most comments take NO side. Choose a side only when the author clearly takes a partisan position; if in doubt, none.
- A side: the author clearly supports a party or its candidate (Clinton, Sanders, Obama / Trump, Cruz, Rubio, Kasich), says how they will vote, or clearly attacks one party or candidate as a political choice. Clearly attacking only one side counts as the other side ("Trump is a fraud" is the Democratic side).
- No side: passing remarks or mild jabs about a politician, arguing with another commenter about facts or logic, questions, jokes, news, polls, policy talk without a party, criticism of both sides, mixed or unclear comments.
- A self-declared Sanders supporter attacking Clinton is still Dem; a Republican attacking Trump is still Rep. Mentioning a party is not a stance.
- Read sarcasm as its intended meaning. Judge the author's own view, not views they quote. Use the parent only to understand what the comment refers to.
- Use `unclear` only if you cannot even tell whether there is a side (the model has no such option).

## Agreement with the parent (our LLM definition, from the Pipeline B prompt)
- **agree**: the reply endorses, supports, confirms or extends the parent's point. This holds even if the reply is angry or insulting about someone else (a candidate, a party, a group): negative words alone do not mean disagreement.
- **disagree**: the reply rejects, corrects or argues against the parent's own point, politely or rudely.
- **neutral**: no clear stance toward the parent's point: a question, a request for a source, an off-topic remark, or an even mix.
- Sarcasm counts as its intended meaning.
Examples: Parent "Both parties take money from the same donors." Reply "Exactly, and those clowns in Congress will never fix it." = agree. Parent "Voter fraud decided the primary." Reply "There is no evidence of that. Every audit matched the counts." = disagree. Parent "The poll shows her ahead by six." Reply "Which poll is this?" = neutral.

Do not discuss items with each other until both sheets are done. Send the filled sheets back unchanged in format.
