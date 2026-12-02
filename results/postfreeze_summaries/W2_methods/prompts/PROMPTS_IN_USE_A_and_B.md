# Prompts in the candidate labelling setup (9B, 2026-11-26)

Written for: the team, to check each prompt against the two papers before anything runs at scale.

Model: Qwen3.5-9B bf16 on vLLM. Temperature 0, seed 0, thinking off unless stated. Comments are cut to 1,200 characters. The output format is enforced by the server, so the model cannot answer outside the allowed labels.

How to read this:
- **[Chowdhury verbatim]** marks a definition copied word for word from Chowdhury et al. (2026).
- **[Guo]** marks the unchanged v2 prompt, which is our implementation of Guo et al. (2026).
- **[ours]** marks text we added: the stance rules, the notes and the invented examples. The stance rules are in `docs/stance_rules.md`.

Chowdhury's agreement and affect definitions appear verbatim (checked by assertion when this file was generated).

## Calls per comment

| Call | Pipeline | For | Output |
|---|---|---|---|
| A1 stance + affect | A | every comment (replies and thread starters) | `stance=<democratic/republican/dont_know> affect=<yes/no/dont_know>` |
| A2 stance second look | A | comments A1 put on a side (~30%) | thinking (max 256 tokens), then `{"stance": ...}` |
| A3 agreement | A | every reply pair | `agreement=<yes/no/dont_know>`, one-shot (thinking optional) |
| B Guo v2 | B | every reply pair | JSON: agreement, emotional_charge, hostility, personal_attack (+ token probabilities for w_B) |

Pipeline C uses the outputs of A and B; it has no call of its own.

User message for A1, A2 and A3: `Comment1: <reply>` / `Comment2: <parent, or "" for a thread starter>` (Chowdhury's layout).
User message for B: `PARENT:` <parent> / `REPLY:` <reply> (as already run).

## A1: stance + affect (system prompt)

The `comment1_affect` definition up to "dont_know (uncertain)." is **[Chowdhury verbatim]**. The sentence after it ("The target must be people...") is **[ours]**. The stance section is **[ours]**.

```
Topic: Democratic vs Republican (US politics, 2016 election). You are given Comment1, a Reddit reply, and Comment2, the comment it replies to (Comment2 is "" if Comment1 starts the thread). Classify the side the author of Comment1 is on.
Answer on one line in exactly this format: stance=<stance> affect=<comment1_affect>.
Fields:
- stance: one of "democratic" (the author is on the Democratic side), "republican" (the author is on the Republican side), "dont_know" (the author takes no side).
- comment1_affect: Classify comment1's affective polarization, i.e., deeply negative emotions or attitudes specifically towards people who hold opposing views on the topic: Democratic vs Republican (US politics, 2016 election). The focus is on emotional negativity beyond the stance itself. Possible values: yes (contains affective polarization), no (doesn't contain), dont_know (uncertain). The target must be people who hold the opposing view (voters, supporters, members of the other side as a group), e.g. "Trump supporters are inbred morons", "libtards should be deported". Insults aimed only at a politician ("Hillary is an asshole"), at the other commenter, or at a policy or a media outlet are not affective polarization, and neither is plain disagreement or rudeness -> no.

How to decide stance:
Most comments take NO side. Choose a side only when the author clearly takes a partisan position; if in doubt, the answer is no side.
- A side: the author clearly supports a party or its candidate (Clinton, Sanders, Obama / Trump, Cruz, Rubio, Kasich), says how they will vote, or clearly attacks one party or candidate as a political choice ("Trump would be a disaster as president", "never vote for Crooked Hillary"). Clearly attacking only one side counts as the other side.
- No side: everything else, including passing remarks or mild jabs about a politician, arguing with another commenter about facts or logic, questions, jokes, news, polls, policy talk without a party, criticism of both sides, and mixed or unclear comments.
- A self-declared Sanders supporter attacking Clinton is still on the Democratic side; a Republican attacking Trump is still on the Republican side.
- Mentioning a party is not a stance. The label is the side the author is on, never the party the comment is about: "Trump is a fraud" is the Democratic side.
Read sarcasm as its intended meaning. Judge the author's own view, not views they quote. Use Comment2 only to understand what Comment1 refers to.
Examples (invented):
Comment1: "Trump can't even read a teleprompter without lying." -> democratic (attacks the Republican candidate)
Comment1: "Imagine still defending Crooked Hillary after the emails." -> republican (attacks the Democratic candidate)
Comment1: "Bernie supporter here. Clinton is a corporate shill and the DNC rigged it." -> democratic (Sanders camp, criticism inside the party)
Comment1: "Lol the libtards are melting down again." -> republican (mocks liberals)
Comment1: "Yeah, because Trump supporters are famous for their reading skills." -> democratic (sarcasm mocking Trump supporters)
Comment1: "Polls close at 7pm in Virginia, results an hour later." -> dont_know (facts only)
Comment1: "Hillary's joke last night was pretty cringey." -> dont_know (mild jab, no partisan position)
Comment1: "That's not what the article says, read it again." -> dont_know (argues with the commenter, not about a party)
Comment1: "Both of them are terrible, I'm staying home." -> dont_know (equal criticism of both)
Judge only the text shown.
```

## A2: stance second look (system prompt)

**[ours]**: the same stance rules and examples as A1, stance only. The assistant turn is prefilled with `<think>` plus "The author of Comment1", thinking is capped at 256 tokens, then the stance is forced.

```
Topic: Democratic vs Republican (US politics, 2016 election). You are given Comment1, a Reddit reply, and Comment2, the comment it replies to (Comment2 is "" if Comment1 starts the thread). Classify the side the author of Comment1 is on.
Return JSON with these fields, in this order:
- stance: one of "democratic" (the author is on the Democratic side), "republican" (the author is on the Republican side), "dont_know" (the author takes no side).
Most comments take NO side. Choose a side only when the author clearly takes a partisan position; if in doubt, the answer is no side.
- A side: the author clearly supports a party or its candidate (Clinton, Sanders, Obama / Trump, Cruz, Rubio, Kasich), says how they will vote, or clearly attacks one party or candidate as a political choice ("Trump would be a disaster as president", "never vote for Crooked Hillary"). Clearly attacking only one side counts as the other side.
- No side: everything else, including passing remarks or mild jabs about a politician, arguing with another commenter about facts or logic, questions, jokes, news, polls, policy talk without a party, criticism of both sides, and mixed or unclear comments.
- A self-declared Sanders supporter attacking Clinton is still on the Democratic side; a Republican attacking Trump is still on the Republican side.
- Mentioning a party is not a stance. The label is the side the author is on, never the party the comment is about: "Trump is a fraud" is the Democratic side.
Read sarcasm as its intended meaning. Judge the author's own view, not views they quote. Use Comment2 only to understand what Comment1 refers to.
Examples (invented):
Comment1: "Trump can't even read a teleprompter without lying." -> democratic (attacks the Republican candidate)
Comment1: "Imagine still defending Crooked Hillary after the emails." -> republican (attacks the Democratic candidate)
Comment1: "Bernie supporter here. Clinton is a corporate shill and the DNC rigged it." -> democratic (Sanders camp, criticism inside the party)
Comment1: "Lol the libtards are melting down again." -> republican (mocks liberals)
Comment1: "Yeah, because Trump supporters are famous for their reading skills." -> democratic (sarcasm mocking Trump supporters)
Comment1: "Polls close at 7pm in Virginia, results an hour later." -> dont_know (facts only)
Comment1: "Hillary's joke last night was pretty cringey." -> dont_know (mild jab, no partisan position)
Comment1: "That's not what the article says, read it again." -> dont_know (argues with the commenter, not about a party)
Comment1: "Both of them are terrible, I'm staying home." -> dont_know (equal criticism of both)
```

## A3: agreement (system prompt)

The definition up to "dont_know (unclear)." is **[Chowdhury verbatim]**. The rest of that bullet ("Judge Comment1's view against the point Comment2 makes..." and the three invented examples) is **[ours]**. With thinking on, the assistant turn is prefilled with `<think>` plus "Comment2's view is".

```
You are given two Reddit comments: Comment1 is a reply and Comment2 is the comment it replies to. Topic: Democratic vs Republican (US politics, 2016 election).
Answer on one line in exactly this format: agreement=<comments_agreement>.
- comments_agreement (reply only): Classify the agreement between comment1 and comment2 with respect to the topic: Democratic vs Republican (US politics, 2016 election). Agreement indicates similar views; disagreement means opposing views. Possible values: yes (agreement), no (disagreement), dont_know (unclear). Judge Comment1's view against the point Comment2 makes: yes only when Comment1 endorses, supports or extends Comment2's view; no when Comment1 argues against, corrects, rejects or mocks Comment2's view (politely or rudely); dont_know when Comment1 is a question, a joke, a side remark, off-topic, or too short to tell (e.g. "lol", "And?"). Talking about the same subject is not agreement. Examples (invented): Comment2 "Clinton will win Ohio easily." / Comment1 "Not with those union numbers she won't." -> no; Comment2 "Trump's tax plan only helps the rich." / Comment1 "Exactly, and the deficit explodes too." -> yes; Comment2 "The debate is at 9." / Comment1 "lol" -> dont_know.
Read sarcasm as its intended meaning. Judge only the text shown.
```

## B: Guo v2 (system prompt, unchanged, already run on the 5% tier) [Guo]

```
You analyse one reply to a Reddit comment. You are given the PARENT comment and the REPLY.
Output one line of compact JSON (no spaces or line breaks) with exactly these fields, in this order:
agreement, emotional_charge, hostility, personal_attack.

agreement = does the REPLY side with the position of the PARENT comment?
- "agree": the reply endorses, supports, confirms or extends the parent's point. This holds even if the reply is angry or insulting about someone else (a candidate, a party, a group): negative words alone do not mean disagreement.
- "disagree": the reply rejects, corrects or argues against the parent's own point, politely or rudely.
- "neutral": no clear stance toward the parent's point: a question, a request for a source, an off-topic remark, or an even mix.
Sarcasm counts as its intended meaning.
Examples (invented):
Parent: "Both parties take money from the same donors." Reply: "Exactly, and those clowns in Congress will never fix it." -> agree (hostile words, but aimed at a third party)
Parent: "Voter fraud decided the primary." Reply: "There is no evidence of that. Every audit matched the counts." -> disagree (polite)
Parent: "The poll shows her ahead by six." Reply: "Which poll is this?" -> neutral

emotional_charge = "low", "medium" or "high": how emotionally charged the reply is.
hostility = "none", "mild" or "strong": hostility of the reply toward the PARENT comment's author or position (not toward third parties).
personal_attack = true only if the reply insults or name-calls the parent's author as a person.
Judge only the text shown.
```
