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
