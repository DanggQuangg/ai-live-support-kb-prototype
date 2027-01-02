"""Generate the 22 Question 2 standalone contradiction pairs (P01..P22)
outside the 40 support cases:
- 10 true_contradiction (5 dev, 5 test) with exact `conflict_detail`
- 8 pseudo_contradiction (4 dev, 4 test) with exact `coexistence_condition`
  and a supporting KB article proving the agent side is also true
- 4 needs_review (2 dev, 2 test) where one side omits the version/plan

Every `kb_excerpt` (and every `supporting_kb_excerpt` for pseudo pairs) is cut
verbatim from the frozen KB article so provenance can be checked by a test.

Output: `data/cases_v1/q2_pairs_all_22.jsonl`
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT_PATH = ROOT / "data" / "cases_v1" / "blueprint.json"
KB_V1_PATH = ROOT / "data" / "kb_v1" / "kb_articles.jsonl"
OUT_PAIRS_PATH = ROOT / "data" / "cases_v1" / "q2_pairs_all_22.jsonl"


PAIRS_CONTENT: dict[str, dict] = {
    # ===================== 10 TRUE CONTRADICTIONS =====================
    "P01": {
        "kb_excerpt": "The file size cannot be larger than 1 GB.",
        "agent_excerpt": (
            "You can import CSV files up to 2 GB in size into a CMS collection."
        ),
        "conflict_detail": "CSV import file size limit: 1 GB vs 2 GB.",
        "coexistence_condition": "",
    },
    "P02": {
        "kb_excerpt": (
            "If you choose to use a public domain as your sender email address, Wix automatically "
            "changes the sender address to an authenticated wixshoutout.com email address."
        ),
        "agent_excerpt": (
            "If you use a free Gmail or Yahoo address as your sender, Wix keeps your exact "
            "Gmail/Yahoo address unchanged in the From header."
        ),
        "conflict_detail": (
            "Handling of free public domain sender addresses: Wix automatically rewrites the sender "
            "address to an authenticated wixshoutout.com address vs keeps the Gmail/Yahoo address unchanged."
        ),
        "coexistence_condition": "",
    },
    "P03": {
        "kb_excerpt": (
            "When you delete a category, you can choose to move the services it contains to another "
            "category on your site. You can also permanently delete a category and its services if "
            "you no longer offer them."
        ),
        "agent_excerpt": (
            "When you delete a category in Wix Bookings, all services inside that category are "
            "permanently deleted immediately and cannot be moved to another category."
        ),
        "conflict_detail": (
            "Effect of deleting a category: option to move services to another category vs forced "
            "permanent deletion of all services."
        ),
        "coexistence_condition": "",
    },
    "P04": {
        "kb_excerpt": (
            "You get fully paid upfront, while your customers can purchase today and make "
            "affordable payments over time."
        ),
        "agent_excerpt": (
            "Merchants receive the Klarna funds gradually only as the customer pays each installment."
        ),
        "conflict_detail": (
            "Merchant payout timing for Klarna payments: paid upfront vs paid per installment."
        ),
        "coexistence_condition": "",
    },
    "P05": {
        "kb_excerpt": (
            "The Rich Text field allows you to store formatted text for items in your CMS "
            "(Content Management System) collection. Your site's font style is used in the Rich Text "
            "editor and when the field is displayed on your site."
        ),
        "agent_excerpt": (
            "CMS Rich Text fields only store unformatted plain text and strip out all heading, "
            "paragraph, and site font styling when displayed on the live site."
        ),
        "conflict_detail": (
            "Rich Text field formatting capability: stores formatted text using site font styles vs "
            "stores plain text only and strips styling."
        ),
        "coexistence_condition": "",
    },
    "P06": {
        "kb_excerpt": (
            "Add a 'Book' button to your Facebook business page to make it easier for clients to "
            "book your services while browsing social media."
        ),
        "agent_excerpt": (
            "The Wix Bookings 'Book' button can be added to a personal Facebook profile even without "
            "a Facebook business page."
        ),
        "conflict_detail": (
            "Requirement of a Facebook business page: required vs works on a personal Facebook "
            "profile without a business page."
        ),
        "coexistence_condition": "",
    },
    "P07": {
        "kb_excerpt": (
            "The photo ID is used to verify that the identity of the Wix Payments account owner "
            "(personal or business) matches the identity of the bank account owner."
        ),
        "agent_excerpt": (
            "For Wix Payments verification, the bank account can belong to a different person than "
            "the Wix Payments account owner."
        ),
        "conflict_detail": (
            "Owner match requirement for photo ID: Wix Payments account owner must match bank "
            "account owner vs bank account can belong to a different person."
        ),
        "coexistence_condition": "",
    },
    "P08": {
        "kb_excerpt": (
            "Once a card is saved, you can use it to collect payment for future orders, as long as "
            "you retain your customer's consent to do so."
        ),
        "agent_excerpt": (
            "Wix Stores lets merchants save and charge any customer's credit card on file "
            "automatically without needing the customer's consent or card-on-file authorization."
        ),
        "conflict_detail": (
            "Customer consent requirement for card-on-file charges: consent required vs charging "
            "automatically without consent."
        ),
        "coexistence_condition": "",
    },
    "P17": {
        "kb_excerpt": (
            "In your Editor, click the button you want to connect to the CMS.\u00a0 Click the Connect "
            "to CMS icon  .\u00a0\u00a0 Click the Choose a dataset drop-down and select an existing "
            "dataset that connects to your collection."
        ),
        "agent_excerpt": (
            "In the Wix Editor, choose the Click action connects to option first, and then connect "
            "the button to a dataset."
        ),
        "conflict_detail": (
            "Order of steps when connecting a button to a dataset: choose the dataset first then the "
            "click action vs choose the click action first then connect the dataset."
        ),
        "coexistence_condition": "",
    },
    "P18": {
        "kb_excerpt": (
            "Domain propagation is the process of updating name servers around the world following "
            "any changes to your Domain Name System (DNS) records. It can take up to 48 hours to "
            "complete."
        ),
        "agent_excerpt": (
            "Domain propagation after DNS changes can take up to 24 hours to complete."
        ),
        "conflict_detail": "Domain propagation time after DNS changes: up to 48 hours vs up to 24 hours.",
        "coexistence_condition": "",
    },

    # ===================== 8 PSEUDO CONTRADICTIONS (BOTH TRUE) =====================
    "P09": {
        "kb_excerpt": (
            'By default, the "Maximum items displayed" setting for datasets is 12 items. '
            "You can adjust it to display up to 1000 items at a time."
        ),
        "agent_excerpt": (
            "You can set the dataset's Maximum items displayed setting to show up to 1,000 items "
            "at a time."
        ),
        "supporting_kb_excerpt": "You can set this field to show up to 1,000 items at a time.",
        "conflict_detail": "",
        "coexistence_condition": (
            "Default vs adjustable maximum: datasets start at 12 items by default, but the setting "
            "can be raised to show up to 1000 items at a time."
        ),
    },
    "P10": {
        "kb_excerpt": (
            "For example, if you set a time interval at 30 minutes with a 15 minutes time buffer, "
            "clients see appointments listed every 45 minutes on your live site (see image below)."
        ),
        "agent_excerpt": (
            "With a 30-minute service and a 10-minute buffer, clients see available appointments "
            "every 40 minutes (09:00, 09:40, 10:20...)."
        ),
        "supporting_kb_excerpt": (
            "Service duration example:You offer a service lasting 30 minutes with a 10-minute "
            "buffer starting from 9:00AM, your available appear as follows: 09:00, 09:40, 10:20... etc."
        ),
        "conflict_detail": "",
        "coexistence_condition": (
            "Different time-buffer settings: a 15-minute buffer produces 45-minute spacing, while "
            "a 10-minute buffer produces 40-minute spacing."
        ),
    },
    "P11": {
        "kb_excerpt": (
            "Your anchors and sections are displayed on the menu in the order that they appear on "
            "the page (top to bottom). It is not possible to change the order of items in an "
            "in-page menu."
        ),
        "agent_excerpt": (
            "In an advanced menu, you can drag and drop menu items to change their order inside a "
            "dropdown."
        ),
        "supporting_kb_excerpt": (
            "Once you add the title, you can drag and drop menu items to be displayed in the dropdown."
        ),
        "conflict_detail": "",
        "coexistence_condition": (
            "Different menu types: in-page menu items follow page order and cannot be reordered, "
            "while advanced menu dropdown items can be dragged and dropped."
        ),
    },
    "P12": {
        "kb_excerpt": "Enable the Track Inventory toggle.",
        "agent_excerpt": (
            "To manage inventory manually, disable the Track Inventory toggle and select In Stock "
            "or Out of Stock."
        ),
        "supporting_kb_excerpt": "Disable the Track Inventory toggle.",
        "conflict_detail": "",
        "coexistence_condition": (
            "Different inventory modes in the Wix app: automatic tracking enables Track Inventory "
            "and a stock quantity, while manual mode disables it and uses In Stock / Out of Stock."
        ),
    },
    "P13": {
        "kb_excerpt": (
            "You can set different payment methods (PayPal, pay in person, etc) for different "
            "services, depending on your needs. You can accept payments online in a number of ways. "
            "Or you can accept payment in person using different methods."
        ),
        "agent_excerpt": "Clients always pay for membership plans online.",
        "supporting_kb_excerpt": (
            "Clients always pay for membership plans online. Make sure to set up an online payment method."
        ),
        "conflict_detail": "",
        "coexistence_condition": (
            "Different purchase types: regular booking services can be paid online or in person, "
            "while membership plans are always paid online."
        ),
    },
    "P14": {
        "kb_excerpt": "You can add Wix Bookings to your site for free",
        "agent_excerpt": "You must upgrade your site to accept bookings.",
        "supporting_kb_excerpt": (
            "You can add Wix Bookings to your site for free, but you must upgrade your site to "
            "accept bookings."
        ),
        "conflict_detail": "",
        "coexistence_condition": (
            "Different actions: adding the Wix Bookings app is free, but upgrading the site is "
            "required to accept bookings."
        ),
    },
    "P15": {
        "kb_excerpt": "United States: 2.9% + 0.30 USD",
        "agent_excerpt": (
            "In the European Union, the default Wix Payments processing fee is 1.9% + 0.30 EUR."
        ),
        "supporting_kb_excerpt": "European Union: 1.9% + 0.30 EUR",
        "conflict_detail": "",
        "coexistence_condition": (
            "Different merchant/checkout regions: default processing fees vary by region "
            "(US 2.9% + 0.30 USD vs EU 1.9% + 0.30 EUR)."
        ),
    },
    "P16": {
        "kb_excerpt": (
            "When you add Wix Stores, the store pages come with text. This text, if left unchanged, "
            "is automatically translated."
        ),
        "agent_excerpt": (
            "If you changed the default English store text, you need to translate it manually."
        ),
        "supporting_kb_excerpt": (
            "However, if you changed this default English text, you need to manually translate it."
        ),
        "conflict_detail": "",
        "coexistence_condition": (
            "Different text conditions: unchanged default store text is translated automatically, "
            "while modified default English text must be translated manually."
        ),
    },

    # ===================== 4 NEEDS-REVIEW PAIRS (MISSING VERSION/PLAN) =====================
    "P19": {
        "kb_excerpt": (
            "Click Add Elements  on the left side of the editor. Click Contact & Forms. Click Maps "
            "or Full Width Maps. Click a map or drag it to the relevant location on your page."
        ),
        "agent_excerpt": (
            "To add a Google Map, open the Add panel, go to Embed & Social > Maps, and pin it "
            "inside a responsive section."
        ),
        "conflict_detail": "",
        "coexistence_condition": "",
        "review_reason": (
            "Agent does not state which editor version applies (classic Wix Editor vs Wix Studio); "
            "the statement could contradict the classic Wix Editor steps or be a different-version path."
        ),
    },
    "P20": {
        "kb_excerpt": (
            "Make sure you upgrade your site to sync your personal calendar with Wix Bookings."
        ),
        "agent_excerpt": (
            "You can sync your personal calendar with Wix Bookings without upgrading."
        ),
        "conflict_detail": "",
        "coexistence_condition": "",
        "review_reason": (
            "Agent does not state the plan/version; if it refers to the same plan condition it "
            "contradicts the KB, but if it refers to a different plan it may coexist."
        ),
    },
    "P21": {
        "kb_excerpt": "Memberships and packages are currently not available for courses.",
        "agent_excerpt": (
            "You can offer membership plans and packages for courses in Wix Bookings."
        ),
        "conflict_detail": "",
        "coexistence_condition": "",
        "review_reason": (
            "Agent does not state the version/date; this could be a newer release or a different "
            "context, so a human reviewer must decide."
        ),
    },
    "P22": {
        "kb_excerpt": (
            "In order to add and set up breadcrumbs on your site, you need to enable Velo Dev Mode."
        ),
        "agent_excerpt": (
            "You can add breadcrumbs to your site without enabling Velo Dev Mode."
        ),
        "conflict_detail": "",
        "coexistence_condition": "",
        "review_reason": (
            "Agent does not state the editor version/plan or feature rollout; it cannot be decided "
            "whether this contradicts the KB or reflects a different version."
        ),
    },
}


def main() -> None:
    bp = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
    kb_rows = [
        json.loads(line)
        for line in KB_V1_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    kb_by_id = {row["id"]: row for row in kb_rows}
    pairs_out: list[dict] = []

    for idx, entry in enumerate(bp["q2_pairs"]):
        pid = entry["pair_id"]
        spec = PAIRS_CONTENT[pid]
        pair_type = entry["pair_type"]
        is_contra = entry["is_contradiction"]
        needs_review = pair_type == "needs_review"

        source_article = kb_by_id[entry["source_article_id"]]
        if spec["kb_excerpt"] not in source_article["contents"]:
            raise ValueError(f"{pid}: kb_excerpt is not a verbatim substring of the source KB article")
        if spec.get("agent_excerpt") and not spec["agent_excerpt"].strip():
            raise ValueError(f"{pid}: agent_excerpt must not be empty")

        supporting_id = entry.get("supporting_article_id")
        supporting_excerpt = spec.get("supporting_kb_excerpt", "")
        if pair_type == "true_contradiction":
            if not spec["conflict_detail"]:
                raise ValueError(f"{pid}: true_contradiction must have conflict_detail")
            if spec["coexistence_condition"]:
                raise ValueError(f"{pid}: true_contradiction must not have coexistence_condition")
        elif pair_type == "pseudo_contradiction":
            if not spec["coexistence_condition"]:
                raise ValueError(f"{pid}: pseudo_contradiction must have coexistence_condition")
            if not supporting_id or not supporting_excerpt:
                raise ValueError(f"{pid}: pseudo_contradiction needs a supporting KB article/excerpt")
            if supporting_excerpt not in kb_by_id[supporting_id]["contents"]:
                raise ValueError(
                    f"{pid}: supporting_kb_excerpt is not a verbatim substring of {supporting_id}"
                )
        elif pair_type == "needs_review":
            if not spec.get("review_reason"):
                raise ValueError(f"{pid}: needs_review pair must have review_reason")
            if not needs_review:
                raise ValueError(f"{pid}: needs_review flag must be true")
        else:
            raise ValueError(f"{pid}: unknown pair_type {pair_type}")

        base_time = datetime(2026, 11, 25, 10, 0, tzinfo=timezone.utc) + timedelta(days=idx)
        kb_updated_at = base_time - timedelta(days=3 if idx % 2 == 0 else -2)
        agent_excerpt_at = base_time + timedelta(hours=2)

        pairs_out.append(
            {
                "pair_id": pid,
                "split": entry["split"],
                "pair_type": pair_type,
                "is_contradiction": is_contra,
                "topic": entry["topic"],
                "source_article_id": entry["source_article_id"],
                "source_article_title": entry["source_article_title"],
                "kb_excerpt": spec["kb_excerpt"],
                "agent_excerpt": spec["agent_excerpt"],
                "supporting_kb_article_id": supporting_id,
                "supporting_kb_excerpt": supporting_excerpt,
                "conflict_detail": spec["conflict_detail"],
                "coexistence_condition": spec["coexistence_condition"],
                "needs_review": needs_review,
                "review_reason": spec.get("review_reason", ""),
                "generation_type": "synthetic_from_kb",
                "verification_status": "needs_review" if needs_review else "pending_review",
                "kb_updated_at": kb_updated_at.isoformat(),
                "agent_excerpt_at": agent_excerpt_at.isoformat(),
                "notes": entry["design_note"],
            }
        )

    assert len(pairs_out) == 22
    OUT_PAIRS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PAIRS_PATH.open("w", encoding="utf-8") as f:
        for p in pairs_out:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"Wrote {len(pairs_out)} Q2 pairs -> {OUT_PAIRS_PATH}")


if __name__ == "__main__":
    main()
