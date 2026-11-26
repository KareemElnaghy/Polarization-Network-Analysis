"""Extraction schema and prompt. The system prompt is static and first so Ollama can reuse its KV prefix."""
import hashlib

AGREEMENT = ["agree", "neutral", "disagree"]
# Field order matters: `agreement` first so its token probabilities are interpretable.
# TODO(verify): attribute set against Chowdhury et al. 2026 (stance, affective tone, agreement).
SCHEMA = {
    "type": "object",
    "properties": {
        "agreement": {"type": "string", "enum": AGREEMENT},
        "emotional_charge": {"type": "string", "enum": ["low", "medium", "high"]},
        "hostility": {"type": "string", "enum": ["none", "mild", "strong"]},
        "personal_attack": {"type": "boolean"},
    },
    "required": ["agreement", "emotional_charge", "hostility", "personal_attack"],
    "additionalProperties": False,
}

PROMPTS = {"v1": """You analyse one reply to a Reddit comment. You are given the PARENT comment and the REPLY.
Return JSON with exactly these fields, in this order:
- agreement: the reply's stance toward the position of the parent comment: "agree", "neutral" (no clear stance, off-topic, a question, or mixed), or "disagree".
- emotional_charge: "low", "medium" or "high": how emotionally charged the reply is.
- hostility: "none", "mild" or "strong": hostility of the reply toward the parent comment's author or position.
- personal_attack: true if the reply attacks the parent's author as a person (insults, name-calling), not just their argument.
Judge only the text shown. Answer with the JSON object only.""",
    "v2": """You analyse one reply to a Reddit comment. You are given the PARENT comment and the REPLY.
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
Judge only the text shown.""",
}
SYSTEM_PROMPT = PROMPTS["v1"]  # default for callers that do not pass a version

# v3 (2026-11-18): same task as v2, compact four-word answer instead of JSON (about 8 output tokens instead of 23) and a clearer emotional_charge
# definition (DRAFT wording, to be confirmed by the project owner; there are no human labels for this field, only for agreement).
PROMPTS["v3"] = """You analyse one reply to a Reddit comment. You are given the PARENT comment and the REPLY.
Answer with exactly four lowercase words separated by single spaces and nothing else, in this order: agreement emotional_charge hostility personal_attack.
Allowed words: agreement = agree, neutral or disagree; emotional_charge = low, medium or high; hostility = none, mild or strong; personal_attack = yes or no.
Example answer: disagree medium mild no

agreement = does the REPLY side with the position of the PARENT comment?
- "agree": the reply endorses, supports, confirms or extends the parent's point. This holds even if the reply is angry or insulting about someone else (a candidate, a party, a group): negative words alone do not mean disagreement.
- "disagree": the reply rejects, corrects or argues against the parent's own point, politely or rudely.
- "neutral": no clear stance toward the parent's point: a question, a request for a source, an off-topic remark, or an even mix.
Sarcasm counts as its intended meaning.
Examples (invented):
Parent: "Both parties take money from the same donors." Reply: "Exactly, and those clowns in Congress will never fix it." -> agree (hostile words, but aimed at a third party)
Parent: "Voter fraud decided the primary." Reply: "There is no evidence of that. Every audit matched the counts." -> disagree (polite)
Parent: "The poll shows her ahead by six." Reply: "Which poll is this?" -> neutral

emotional_charge = how much feeling the REPLY shows, judged from its wording and tone, not from its topic and not from whether you agree with it:
- "low": calm, factual or matter-of-fact; no emotive wording (a question, a link, a plain statement or correction).
- "medium": some visible feeling (annoyance, sarcasm, enthusiasm, an exclamation mark, a strongly worded adjective), but the writer stays in control.
- "high": intense feeling: anger, outrage, contempt, mockery, insults, profanity, ALL CAPS or repeated punctuation.
hostility = "none", "mild" or "strong": hostility of the reply toward the PARENT comment's author or position (not toward third parties).
personal_attack = yes only if the reply insults or name-calls the parent's author as a person, otherwise no.
Judge only the text shown."""
# v4 (2026-11-18): v3 with the three examples answered in the full four-word format the model must produce.
PROMPTS["v4"] = (PROMPTS["v3"]
                 .replace("-> agree (hostile words, but aimed at a third party)", "-> agree medium none no (hostile words, but aimed at a third party)")
                 .replace("-> disagree (polite)", "-> disagree low none no (polite)")
                 .replace("-> neutral", "-> neutral low none no"))
# v5 (2026-11-18): v4 + emotional_charge covers positive and negative feeling, and two "high" examples (one angry, one delighted).
_v5 = PROMPTS["v4"]
_v5 = _v5.replace("how much feeling the REPLY shows, judged from", "how much feeling, positive or negative, the REPLY shows, judged from")
_v5 = _v5.replace('- "high": intense feeling: anger, outrage, contempt, mockery, insults, profanity, ALL CAPS or repeated punctuation.',
                  '- "high": intense feeling, positive or negative: anger, outrage, contempt, mockery, insults, profanity, or gushing praise and delight, often with ALL CAPS or repeated punctuation.')
_v5 = _v5.replace("-> neutral low none no",
                  "-> neutral low none no" + chr(10)
                  + 'Parent: "The new tax plan will help working families." Reply: "ARE YOU KIDDING ME?! This is a disgusting scam and you know it!!" -> disagree high strong no (intense anger)' + chr(10)
                  + 'Parent: "Just got my first apartment after two years of saving." Reply: "CONGRATULATIONS!!! You earned every bit of it, I am so happy for you!!" -> agree high none no (intense positive feeling)')
assert _v5 != PROMPTS["v4"]
PROMPTS["v5"] = _v5
# v6 (2026-11-18): labelled short answer "agreement=agree emotion=high hostility=none attack=no" (about 16 tokens) so each word carries its field name;
# one "high" example (the angry one) instead of two; no separate "Example answer" line (it may anchor the model on medium/mild); the examples carry the format.
_v6 = PROMPTS["v5"]
_a = _v6.index("Answer with exactly four")
_b = _v6.index("agreement = does the REPLY")
_v6 = (_v6[:_a]
       + "Answer with exactly one line of four key=value pairs separated by single spaces and nothing else, in this order: agreement=... emotion=... hostility=... attack=..." + chr(10)
       + "Allowed values: agreement = agree, neutral or disagree; emotion = low, medium or high; hostility = none, mild or strong; attack = yes or no." + chr(10) + chr(10)
       + _v6[_b:])
_v6 = "".join(l + chr(10) for l in _v6.split(chr(10)) if not l.startswith("Parent:") or "happy for you" not in l).rstrip(chr(10))
for _x in ("agree medium none no", "disagree low none no", "neutral low none no", "disagree high strong no"):
    _w = _x.split()
    _v6 = _v6.replace("-> " + _x, "-> agreement=%s emotion=%s hostility=%s attack=%s" % tuple(_w))
_v6 = _v6.replace("emotional_charge = how much feeling", "emotion = how much feeling").replace("personal_attack = yes only", "attack = yes only")
PROMPTS["v6"] = _v6
LABELLED_VERSIONS = {"v6"}
LABELLED_REGEX = r"agreement=(agree|neutral|disagree) emotion=(low|medium|high) hostility=(none|mild|strong) attack=(yes|no)"
LABELLED_GBNF = chr(10).join(['root ::= "agreement=" agr " emotion=" emo " hostility=" hos " attack=" att',
                              'agr ::= "agree" | "neutral" | "disagree"', 'emo ::= "low" | "medium" | "high"',
                              'hos ::= "none" | "mild" | "strong"', 'att ::= "yes" | "no"']) + chr(10)


def parse_labelled(text: str) -> dict:
    """'agreement=disagree emotion=medium hostility=mild attack=no' -> the same four fields as the JSON answer. Raises ValueError otherwise."""
    kv = [w.split("=", 1) for w in text.strip().lower().split()]
    if [k[0] for k in kv] != ["agreement", "emotion", "hostility", "attack"] or any(len(k) != 2 for k in kv):
        raise ValueError(f"bad labelled answer: {text!r}")
    return parse_compact(" ".join(k[1] for k in kv))


COMPACT_VERSIONS = {"v3", "v4", "v5"}  # prompt versions whose answer is the four-word compact format
COMPACT_REGEX = r"(agree|neutral|disagree) (low|medium|high) (none|mild|strong) (yes|no)"
COMPACT_GBNF = chr(10).join(['root ::= agr " " emo " " hos " " att',
                             'agr ::= "agree" | "neutral" | "disagree"', 'emo ::= "low" | "medium" | "high"',
                             'hos ::= "none" | "mild" | "strong"', 'att ::= "yes" | "no"']) + chr(10)


def parse_compact(text: str) -> dict:
    """'disagree medium mild no' -> the same four fields as the JSON answer. Raises ValueError on anything else."""
    w = text.strip().lower().split()
    if len(w) != 4 or w[0] not in AGREEMENT or w[1] not in ("low", "medium", "high") or w[2] not in ("none", "mild", "strong") or w[3] not in ("yes", "no"):
        raise ValueError(f"bad compact answer: {text!r}")
    return {"agreement": w[0], "emotional_charge": w[1], "hostility": w[2], "personal_attack": w[3] == "yes"}


def system_prompt(version: str) -> str:
    return PROMPTS[version]


FORBIDDEN_FIELDS = ("source", "target", "subreddit", "link_id", "side", "label", "gt", "author")


def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n]


def user_message(parent: str, body: str, max_chars: dict) -> str:
    return f"PARENT:\n{clip(parent, max_chars['parent'])}\n\nREPLY:\n{clip(body, max_chars['body'])}"


def pair_hash(parent: str, body: str, max_chars: dict) -> str:
    """Identity of the text the model actually sees (after truncation); identical pairs share one call."""
    return hashlib.sha1(user_message(parent, body, max_chars).encode()).hexdigest()


def was_truncated(parent: str, body: str, max_chars: dict) -> bool:
    return len(parent) > max_chars["parent"] or len(body) > max_chars["body"]


# ---------------------------------------------------------------------------------------------------------------------------------
# chow1 (2026-11-26): Pipeline A labeller, faithful to Chowdhury, Rashid & Terejanu (2026, arXiv:2601.00927, sec. 2.2 and 2.4).
# Same unit and input as the paper: one call per comment, Comment1 = the comment being labelled (the reply), Comment2 = the comment it
# replies to, Comment2 = "" for the first comment of a thread (agreement then not asked). Same attributes, same order and same value sets
# as the paper's function call (stance; agreement yes/no/don't know; affect yes/no/don't know), instruction wording kept close to the paper.
# Deviations (project decisions, 2026-11-26): no *_explanation fields (time budget); topic = Democratic vs Republican (2016 US election),
# stance values democratic / republican / dont_know; "tweet" -> "comment" (Reddit); JSON schema enforced; Qwen3.5-9B instead of LLaMA 3.1 70B.
# The parent's stance and affect come from the parent's OWN call (as in the paper), never from subreddit or user metadata.
STANCE = ["democratic", "republican", "dont_know"]
YND = ["yes", "no", "dont_know"]
CHOW_TOPIC = "Democratic vs Republican (US politics, 2016 election)"
PROMPTS["chow1"] = f"""Analyze the content of the provided comments to assess their stance and emotional tone with respect to the topic: {CHOW_TOPIC}.
Provide detailed classifications for stance, agreement between comments, and affective polarization (emotional negativity towards opposing views).
You are given two Reddit comments: Comment1 is a reply and Comment2 is the comment it replies to. If Comment1 is the first comment of a thread, Comment2 is an empty string ("") and agreement is not applicable.
Return JSON with these fields, in this order:
- comment1_stance: Classify comment1's stance on the topic: {CHOW_TOPIC}. Possible values: democratic (comment1 supports the Democratic party or a Democratic candidate such as Clinton or Sanders, or opposes the Republican party or Republicans as a group), republican (comment1 supports the Republican party or a Republican candidate such as Trump, Cruz, Rubio or Kasich, or opposes the Democratic party or Democrats as a group), dont_know (the stance is unclear: comment1 takes no side between the parties, only reports facts, polls or results, or only criticises a politician or their supporters without siding with the other party). Mentioning a party or candidate is not a stance.
- comments_agreement (only when Comment2 is not empty): Classify the agreement between comment1 and comment2 with respect to the topic: {CHOW_TOPIC}. Agreement indicates similar views; disagreement means opposing views. Possible values: yes (agreement), no (disagreement), dont_know (unclear).
- comment1_affect: Classify comment1's affective polarization, i.e., deeply negative emotions or attitudes specifically towards people who hold opposing views on the topic: {CHOW_TOPIC}. The focus is on emotional negativity beyond the stance itself. Possible values: yes (contains affective polarization), no (doesn't contain), dont_know (uncertain).
Judge only the text shown."""
CHOW_VERSIONS = {"chow1"}
CHOW_SCHEMA_PAIR = {"type": "object",
                    "properties": {"comment1_stance": {"type": "string", "enum": STANCE},
                                   "comments_agreement": {"type": "string", "enum": YND},
                                   "comment1_affect": {"type": "string", "enum": YND}},
                    "required": ["comment1_stance", "comments_agreement", "comment1_affect"], "additionalProperties": False}
CHOW_SCHEMA_ROOT = {"type": "object",
                    "properties": {"comment1_stance": {"type": "string", "enum": STANCE},
                                   "comment1_affect": {"type": "string", "enum": YND}},
                    "required": ["comment1_stance", "comment1_affect"], "additionalProperties": False}


def schema_for(version: str, root: bool = False) -> dict:
    """JSON schema the server enforces for this prompt version (root = first comment of a thread, chow prompts only)."""
    if version in CHOW_VERSIONS:
        return CHOW_SCHEMA_ROOT if root else CHOW_SCHEMA_PAIR
    return SCHEMA


def user_message_for(version: str, parent: str, body: str, max_chars: dict) -> str:
    """chow prompts: the paper's 'Tweet1: [reply] / Tweet2: [parent]' layout; empty parent -> Comment2: "". Other prompts: user_message."""
    if version in CHOW_VERSIONS:
        p = clip(parent, max_chars["parent"])
        return f"Comment1: {clip(body, max_chars['body'])}\nComment2: {p if p else chr(34) * 2}"
    return user_message(parent, body, max_chars)


def field_labels(schema: dict) -> dict:
    """{field: [allowed values]} in schema order; booleans -> ['true', 'false'] (their JSON spelling)."""
    return {k: (v["enum"] if "enum" in v else ["true", "false"]) for k, v in schema["properties"].items()}

# chow2 (2026-11-26): chow1 + the paper's stance explanation BEFORE the stance label (Chowdhury's field order), capped at one short sentence
# (200 chars); agreement and affect keep no explanation. Reason: without any reasoning step Qwen3.5-9B labels most comments that criticise
# Republicans as "republican" (smoke + 12 hand-written probes, 2026-11-26); with the one-sentence explanation it gets 7 of 8 clear probes.
_c = PROMPTS["chow1"]
PROMPTS["chow2"] = _c.replace("- comment1_stance: Classify comment1's stance",
                              "- comment1_stance_explanation: Provide a brief explanation (one short sentence) of comment1's stance on the topic: "
                              f"{CHOW_TOPIC}: which side, if any, the author of comment1 is on and why. If the stance is unclear, say so.\n"
                              "- comment1_stance: Classify comment1's stance", 1).replace(
                              "Classify comment1's stance on the topic: " + CHOW_TOPIC + ". Possible values:",
                              "Classify comment1's stance on the topic: " + CHOW_TOPIC + ". This classification should be based on the explanation "
                              "provided in comment1_stance_explanation. Possible values:", 1)
assert PROMPTS["chow2"].count("comment1_stance_explanation") == 2
CHOW_VERSIONS.add("chow2")
_EXPL = {"comment1_stance_explanation": {"type": "string", "maxLength": 200}}
CHOW2_SCHEMA_PAIR = {**CHOW_SCHEMA_PAIR, "properties": {**_EXPL, **CHOW_SCHEMA_PAIR["properties"]},
                     "required": ["comment1_stance_explanation"] + CHOW_SCHEMA_PAIR["required"]}
CHOW2_SCHEMA_ROOT = {**CHOW_SCHEMA_ROOT, "properties": {**_EXPL, **CHOW_SCHEMA_ROOT["properties"]},
                     "required": ["comment1_stance_explanation"] + CHOW_SCHEMA_ROOT["required"]}
_SCHEMAS = {"chow1": (CHOW_SCHEMA_PAIR, CHOW_SCHEMA_ROOT), "chow2": (CHOW2_SCHEMA_PAIR, CHOW2_SCHEMA_ROOT)}


def schema_for(version: str, root: bool = False) -> dict:  # noqa: F811  (replaces the chow1-only version above)
    """JSON schema the server enforces for this prompt version (root = first comment of a thread, chow prompts only)."""
    if version in _SCHEMAS:
        return _SCHEMAS[version][1 if root else 0]
    return SCHEMA


def field_labels(schema: dict) -> dict:  # noqa: F811
    """{field: [allowed values]} for the categorical fields in schema order (free-text fields such as explanations are skipped)."""
    return {k: (v["enum"] if "enum" in v else ["true", "false"]) for k, v in schema["properties"].items() if "enum" in v or v["type"] == "boolean"}
# minimum max_tokens per prompt version (llm.yaml num_predict 60 fits v2/chow1; chow2's 200-char explanation needs more, else truncated JSON)
MIN_MAX_TOKENS = {"chow2": 160}

# stance1 (2026-11-26): stance + affect pass for the 5% tier, which already has the v2 labels. Same unit, input layout and wording as chow1
# (stance and affect instructions copied verbatim), without the agreement field: Pipeline A on the 5% tier = stance1 stance and affect +
# v2 agreement mapped to Chowdhury's yes/no/don't know (src/algorithms/pipeline_a/chowdhury.py, edge_scores_hybrid). Affect is asked
# rather than inferred because a thread's top-level comments (parents of ~25% of edges) have no v2 row.
_s = PROMPTS["chow1"]
_i, _j, _k = _s.index("- comment1_stance:"), _s.index("- comments_agreement"), _s.index("- comment1_affect:")
PROMPTS["stance1"] = (_s[:_s.index("Return JSON")].replace(" and agreement is not applicable", "").replace(
                          "Provide detailed classifications for stance, agreement between comments, and affective polarization",
                          "Provide detailed classifications for stance and affective polarization")
                      + "Return JSON with these fields, in this order:" + chr(10) + _s[_i:_j] + _s[_k:])
STANCE_SCHEMA = CHOW_SCHEMA_ROOT  # comment1_stance, comment1_affect
CHOW_VERSIONS.add("stance1")
_SCHEMAS["stance1"] = (STANCE_SCHEMA, STANCE_SCHEMA)

# stance2 (2026-11-26): stance1 + the one-sentence stance explanation before the stance label, exactly as in chow2 (project decision after
# the 300-pair comparison: without it 31 of 83 "republican" labels change, mostly comments criticising Trump/Republicans).
PROMPTS["stance2"] = PROMPTS["stance1"].replace("- comment1_stance: Classify comment1's stance",
                                                "- comment1_stance_explanation: Provide a brief explanation (one short sentence) of comment1's stance on the topic: "
                                                f"{CHOW_TOPIC}: which side, if any, the author of comment1 is on and why. If the stance is unclear, say so.\n"
                                                "- comment1_stance: Classify comment1's stance", 1).replace(
                                                "Classify comment1's stance on the topic: " + CHOW_TOPIC + ". Possible values:",
                                                "Classify comment1's stance on the topic: " + CHOW_TOPIC + ". This classification should be based on the explanation "
                                                "provided in comment1_stance_explanation. Possible values:", 1)
assert PROMPTS["stance2"].count("comment1_stance_explanation") == 2
CHOW_VERSIONS.add("stance2")
_SCHEMAS["stance2"] = (CHOW2_SCHEMA_ROOT, CHOW2_SCHEMA_ROOT)  # explanation, stance, affect
MIN_MAX_TOKENS["stance2"] = 160
