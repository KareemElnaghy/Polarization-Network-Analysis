"""Pipeline A, faithful to Chowdhury, Rashid & Terejanu (2026, arXiv:2601.00927): Table 1 heuristic on the chow1 labels, then the paper's
aggregation (conversation score = mean of its pair scores; "extreme" = conversation score > 7).

Per reply edge (reply r -> parent p), all labels from the comments' OWN chow1 calls:
  stance relation = same / opposite from stance(r) and stance(p)   (each from that comment's own call, as in the paper)
  affect          = "Yes (in either)" if affect(r) or affect(p) is yes, "No (in both)" if both are no
  agreement       = comments_agreement of r's call (r vs p)
The paper defines no score when a label is "don't know"; such edges get no score and are counted in the unknown shares (drop rule below).
Our unit of time is the Monday-start week; a conversation = one thread (link_id) within one week."""
import numpy as np
import pandas as pd

# Table 1 of the paper: (stance relation, affect in reply or parent, agreement) -> (score, category)
TABLE = {("opposite", False, True): (0, "Constructive dialogue"),
         ("same", False, False): (2, "Cordial disagreement"),
         ("opposite", False, False): (4, "Respectful disagreement"),
         ("same", False, True): (6, "Echoic agreement"),
         ("opposite", True, True): (6, "Hard-fought agreement"),
         ("opposite", True, False): (8, "Heated conflict"),
         ("same", True, False): (8, "Discordant allies"),
         ("same", True, True): (10, "Polarizing echo chamber")}
EXTREME = 7  # paper: share of conversations with score > 7


def own_labels(sel: pd.DataFrame, ext: pd.DataFrame) -> pd.DataFrame:
    """comment_id -> stance, affect from the comment's own call. sel: selected_edges (comment_id, h, role); ext: chow1 rows (pair_hash, ...)."""
    pri = {"edge": 0, "parent": 1, "root": 2}
    own = sel.assign(_p=sel.role.map(pri)).sort_values("_p").drop_duplicates("comment_id")[["comment_id", "h"]]
    own = own.merge(ext[["pair_hash", "comment1_stance", "comment1_affect"]], left_on="h", right_on="pair_hash", how="inner")
    return own.set_index("comment_id")[["comment1_stance", "comment1_affect"]]


def edge_scores(sel: pd.DataFrame, ext: pd.DataFrame) -> pd.DataFrame:
    """One row per selected reply edge (role == edge) with an extracted reply call: labels, relation, score, category, drop reason."""
    own = own_labels(sel, ext)
    e = sel[sel.role == "edge"].merge(ext[["pair_hash", "comment1_stance", "comments_agreement", "comment1_affect"]],
                                      left_on="h", right_on="pair_hash", how="inner")
    e = e.rename(columns={"comment1_stance": "stance_r", "comment1_affect": "affect_r", "comments_agreement": "agreement"})
    e["stance_p"] = e.parent_comment_id.map(own.comment1_stance)
    e["affect_p"] = e.parent_comment_id.map(own.comment1_affect)
    known = {"democratic", "republican"}
    either_yes = (e.affect_r == "yes") | (e.affect_p == "yes")
    both_no = (e.affect_r == "no") & (e.affect_p == "no")
    e["relation"] = np.where(~e.stance_r.isin(known) | ~e.stance_p.isin(known), None, np.where(e.stance_r == e.stance_p, "same", "opposite"))
    e["affect"] = np.select([either_yes, both_no], [True, False], None)
    e["agree"] = e.agreement.map({"yes": True, "no": False})
    # drop rule (first reason that applies): parent not labelled yet, a stance unknown, affect unknown, agreement unknown
    e["drop"] = np.select([e.stance_p.isna(), e.relation.isna(), e.affect.isna(), e.agree.isna()],
                          ["parent_unlabelled", "stance_dont_know", "affect_dont_know", "agreement_dont_know"], None)
    hit = [TABLE.get((r, bool(a), bool(g))) if pd.isna(d) else None for r, a, g, d in zip(e.relation, e.affect, e.agree, e["drop"])]
    e["score"] = [h[0] if h else np.nan for h in hit]
    e["category"] = [h[1] if h else None for h in hit]
    return e.drop(columns="pair_hash")


def weekly(e: pd.DataFrame) -> pd.DataFrame:
    """P_A = mean conversation score per week (paper's aggregation), P_A_extreme = share of conversations > 7, P_A_edge = mean edge score,
    unknown shares over all extracted reply edges of the week, and the category mix of scored edges."""
    s = e[e.score.notna()]
    conv = s.groupby(["week", "link_id"]).score.mean().rename("conv").reset_index()
    g = conv.groupby("week").conv
    w = pd.DataFrame({"P_A": g.mean(), "P_A_extreme": g.apply(lambda x: (x > EXTREME).mean()), "n_conversations": g.size(),
                      "P_A_edge": s.groupby("week").score.mean(), "P_A_edge_extreme": s.groupby("week").score.apply(lambda x: (x > EXTREME).mean()),
                      "n_scored": s.groupby("week").size(), "n_edges": e.groupby("week").size()})
    w[["n_scored", "n_conversations"]] = w[["n_scored", "n_conversations"]].fillna(0)
    w["A_unknown_share"] = 1 - w.n_scored / w.n_edges
    for r in ["parent_unlabelled", "stance_dont_know", "affect_dont_know", "agreement_dont_know"]:
        w[f"drop_{r}"] = e.assign(x=e["drop"] == r).groupby("week").x.mean()
    mix = s.groupby(["week", "category"]).size().unstack(fill_value=0)
    w = w.join(mix.div(mix.sum(1), axis=0).add_prefix("cat_"))
    return w.reset_index()


V2_AGREEMENT = {"agree": "yes", "disagree": "no", "neutral": "dont_know"}  # v2 reply-vs-parent agreement -> Chowdhury yes / no / don't know


def edge_scores_hybrid(sel: pd.DataFrame, ext_stance: pd.DataFrame, ext_v2: pd.DataFrame) -> pd.DataFrame:
    """5% tier: stance and affect from the stance1 pass (each comment's own call), agreement from the v2 row of the same text pair
    (agree -> yes, disagree -> no, neutral -> don't know, i.e. dropped). Same Table 1 and drop rule as edge_scores."""
    agr = ext_v2.set_index("pair_hash").agreement.map(V2_AGREEMENT)
    ext = ext_stance.assign(comments_agreement=ext_stance.pair_hash.map(agr))
    return edge_scores(sel, ext)
