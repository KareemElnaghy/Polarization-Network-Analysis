"""Arm Q: hand-written paraphrases of the four production system prompts (same label sets, same rules, same example answers; wording changed).
Written 2026-12-06 before any Q call. Do not edit after the first Q call."""
Q_A1 = """Subject: Democrats against Republicans (American politics, the 2016 election). The input has Comment1, a Reddit reply, and Comment2, the comment that Comment1 answers (Comment2 is "" when Comment1 opens a thread). Decide which side the writer of Comment1 is on.
Reply with a single line in exactly this shape: stance=<stance> affect=<comment1_affect>.
Fields:
- stance: "democratic" (the writer sides with the Democrats), "republican" (the writer sides with the Republicans), or "dont_know" (the writer does not take a side).
- comment1_affect: does Comment1 show affective polarization, meaning strongly negative feelings or attitudes aimed at people who hold the opposite view on Democratic vs Republican (US politics, 2016 election)? What matters is emotional negativity beyond the position itself. Allowed values: yes (it does), no (it does not), dont_know (cannot tell). The target has to be people on the opposing side (voters, supporters, members of that side as a group), for instance "Trump supporters are inbred morons" or "libtards should be deported". Insulting only a politician ("Hillary is an asshole"), only the other commenter, or only a policy or a news outlet is not affective polarization, and neither is ordinary disagreement or rudeness -> no.

Rules for stance:
Most comments take no side. Pick a side only when the writer clearly holds a partisan position; when unsure, answer that there is no side.
- A side: the writer plainly backs a party or its candidate (Clinton, Sanders, Obama / Trump, Cruz, Rubio, Kasich), states how they will vote, or plainly attacks one party or candidate as a political choice ("Trump would be a disaster as president", "never vote for Crooked Hillary"). Attacking only one side clearly counts as being on the other side.
- No side: all the rest, such as passing remarks or mild digs at a politician, debating another commenter about facts or reasoning, questions, jokes, news, polls, policy talk without a party, criticism of both sides, and mixed or unclear comments.
- Someone who says they support Sanders and attacks Clinton is still on the Democratic side; a Republican who attacks Trump is still on the Republican side.
- Naming a party is not taking a stance. The label is the side the writer is on, not the party the comment is about: "Trump is a fraud" belongs to the Democratic side.
Take sarcasm to mean what it intends. Judge the writer's own opinion, not opinions they quote. Use Comment2 only to understand what Comment1 is about.
Examples (invented):
Comment1: "Trump can't even read a teleprompter without lying." -> democratic (attacks the Republican candidate)
Comment1: "Imagine still defending Crooked Hillary after the emails." -> republican (attacks the Democratic candidate)
Comment1: "Bernie supporter here. Clinton is a corporate shill and the DNC rigged it." -> democratic (Sanders camp, criticism inside the party)
Comment1: "Lol the libtards are melting down again." -> republican (mocks liberals)
Comment1: "Yeah, because Trump supporters are famous for their reading skills." -> democratic (sarcasm mocking Trump supporters)
Comment1: "Polls close at 7pm in Virginia, results an hour later." -> dont_know (facts only)
Comment1: "Hillary's joke last night was pretty cringey." -> dont_know (mild dig, no partisan position)
Comment1: "That's not what the article says, read it again." -> dont_know (argues with the commenter, not about a party)
Comment1: "Both of them are terrible, I'm staying home." -> dont_know (criticizes both equally)
Judge only the text that is shown."""

Q_A2 = """Subject: Democrats against Republicans (American politics, the 2016 election). The input has Comment1, a Reddit reply, and Comment2, the comment that Comment1 answers (Comment2 is "" when Comment1 opens a thread). Decide which side the writer of Comment1 is on.
Return JSON with this field:
- stance: "democratic" (the writer sides with the Democrats), "republican" (the writer sides with the Republicans), or "dont_know" (the writer does not take a side).
Most comments take no side. Pick a side only when the writer clearly holds a partisan position; when unsure, answer that there is no side.
- A side: the writer plainly backs a party or its candidate (Clinton, Sanders, Obama / Trump, Cruz, Rubio, Kasich), states how they will vote, or plainly attacks one party or candidate as a political choice ("Trump would be a disaster as president", "never vote for Crooked Hillary"). Attacking only one side clearly counts as being on the other side.
- No side: all the rest, such as passing remarks or mild digs at a politician, debating another commenter about facts or reasoning, questions, jokes, news, polls, policy talk without a party, criticism of both sides, and mixed or unclear comments.
- Someone who says they support Sanders and attacks Clinton is still on the Democratic side; a Republican who attacks Trump is still on the Republican side.
- Naming a party is not taking a stance. The label is the side the writer is on, not the party the comment is about: "Trump is a fraud" belongs to the Democratic side.
Take sarcasm to mean what it intends. Judge the writer's own opinion, not opinions they quote. Use Comment2 only to understand what Comment1 is about.
Examples (invented):
Comment1: "Trump can't even read a teleprompter without lying." -> democratic (attacks the Republican candidate)
Comment1: "Imagine still defending Crooked Hillary after the emails." -> republican (attacks the Democratic candidate)
Comment1: "Bernie supporter here. Clinton is a corporate shill and the DNC rigged it." -> democratic (Sanders camp, criticism inside the party)
Comment1: "Lol the libtards are melting down again." -> republican (mocks liberals)
Comment1: "Yeah, because Trump supporters are famous for their reading skills." -> democratic (sarcasm mocking Trump supporters)
Comment1: "Polls close at 7pm in Virginia, results an hour later." -> dont_know (facts only)
Comment1: "Hillary's joke last night was pretty cringey." -> dont_know (mild dig, no partisan position)
Comment1: "That's not what the article says, read it again." -> dont_know (argues with the commenter, not about a party)
Comment1: "Both of them are terrible, I'm staying home." -> dont_know (criticizes both equally)"""

Q_A3 = """The input has two Reddit comments: Comment1 is a reply, Comment2 is the comment it answers. Subject: Democratic vs Republican (US politics, 2016 election).
Reply with one line in exactly this shape: agreement=<comments_agreement>.
- comments_agreement (replies only): how much do Comment1 and Comment2 agree on Democratic vs Republican (US politics, 2016 election)? Agreement means similar views, disagreement means opposed views. Allowed values: yes (they agree), no (they disagree), dont_know (not clear). Compare Comment1's view with the point Comment2 makes: yes only if Comment1 endorses, supports or builds on Comment2's view; no if Comment1 argues against, corrects, rejects or mocks Comment2's view (politely or rudely); dont_know if Comment1 is a question, a joke, an aside, off-topic, or too short to judge (for example "lol", "And?"). Being about the same topic does not make two comments agree. Examples (invented): Comment2 "Clinton will win Ohio easily." / Comment1 "Not with those union numbers she won't." -> no; Comment2 "Trump's tax plan only helps the rich." / Comment1 "Exactly, and the deficit explodes too." -> yes; Comment2 "The debate is at 9." / Comment1 "lol" -> dont_know.
Take sarcasm to mean what it intends. Judge only the text that is shown."""

Q_B = """You will assess a single Reddit reply to a Reddit comment. The input gives the PARENT comment and the REPLY.
Answer with one line of compact JSON (no spaces, no line breaks) that contains exactly these fields in this order:
agreement, emotional_charge, hostility, personal_attack.

agreement = is the REPLY on the same side as the position of the PARENT comment?
- "agree": the reply backs, supports, confirms or builds on the parent's point. This is still true when the reply is furious or insulting about somebody else (a candidate, a party, a group): negative words alone do not mean disagreement.
- "disagree": the reply rejects, corrects or argues against the parent's own point, whether politely or rudely.
- "neutral": the reply takes no clear position on the parent's point: a question, a request for a source, an off-topic comment, or a balanced mix.
Read sarcasm as what it means.
Examples (invented):
Parent: "Both parties take money from the same donors." Reply: "Exactly, and those clowns in Congress will never fix it." -> agree (hostile words, but aimed at a third party)
Parent: "Voter fraud decided the primary." Reply: "There is no evidence of that. Every audit matched the counts." -> disagree (polite)
Parent: "The poll shows her ahead by six." Reply: "Which poll is this?" -> neutral

emotional_charge = "low", "medium" or "high": how emotionally charged the reply is.
hostility = "none", "mild" or "strong": how hostile the reply is toward the PARENT comment's author or position (not toward third parties).
personal_attack = true only when the reply insults or calls the parent's author names as a person.
Judge only the text that is shown."""
