"""Generate the 16 Question 2 standalone contradiction pairs (P01..P16)
outside the 40 support cases:
- 8 true_contradiction (4 dev, 4 test) with exact `conflict_detail`
- 8 pseudo_contradiction (4 dev, 4 test) with exact `coexistence_condition`

Output: `data/cases_v1/q2_pairs_all_16.jsonl`
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT_PATH = ROOT / "data" / "cases_v1" / "blueprint.json"
OUT_PAIRS_PATH = ROOT / "data" / "cases_v1" / "q2_pairs_all_16.jsonl"


PAIRS_CONTENT: dict[str, dict] = {
    # ===================== 8 TRUE CONTRADICTIONS =====================
    "P01": {
        "kb_excerpt": (
            "You can import content into your CMS collection using a CSV (comma-separated value) file. "
            "Make sure your spreadsheet is exported as .csv before uploading; native Excel .xlsx files are not imported directly."
        ),
        "agent_excerpt": (
            "You can import content into your CMS collection directly from a native Excel .xlsx file without converting it to CSV first."
        ),
        "conflict_detail": "Supported import file format: CSV required (no direct .xlsx import) vs direct .xlsx import without converting to CSV.",
        "coexistence_condition": "",
    },
    "P02": {
        "kb_excerpt": (
            "Mail services might not accept email marketing campaigns sent from free public domains, such as Gmail, Yahoo, and AOL. "
            "If you choose to use a public domain as your sender email address, Wix automatically changes the sender address to an authenticated Wix domain."
        ),
        "agent_excerpt": (
            "You can send Wix Email Marketing campaigns using a free Gmail or Yahoo sender address and Wix will always keep your exact Gmail/Yahoo address unchanged in the From header."
        ),
        "conflict_detail": "Handling of free public domain sender addresses: Wix automatically rewrites sender address to an authenticated Wix domain vs keeps Gmail/Yahoo address unchanged.",
        "coexistence_condition": "",
    },
    "P03": {
        "kb_excerpt": (
            "When deleting a category in Wix Bookings (Booking Services -> Manage Categories -> Delete), "
            "you can choose whether to move the services to another category or delete both the category and its services."
        ),
        "agent_excerpt": (
            "When you delete a category in Wix Bookings, all services inside that category are permanently deleted immediately and cannot be moved to another category."
        ),
        "conflict_detail": "Effect of deleting a category: option to move services to another category vs forced permanent deletion of all services.",
        "coexistence_condition": "",
    },
    "P04": {
        "kb_excerpt": (
            "Before adding Klarna as a payment method, you must set up Wix Payments on your site. "
            "Klarna supports buy now, pay later (BNPL) transactions where you get paid upfront while customers pay over time."
        ),
        "agent_excerpt": (
            "You do not need Wix Payments to accept Klarna on your site, and merchants receive funds gradually only as the customer pays each installment."
        ),
        "conflict_detail": "Two conflicts: (1) Wix Payments prerequisite (required vs not required) and (2) merchant payout timing (paid upfront vs paid per installment).",
        "coexistence_condition": "",
    },
    "P05": {
        "kb_excerpt": (
            "The Rich Text field stores formatted text for items in your CMS collection and uses your site's font style "
            "in both the Rich Text editor and on your live site for consistent heading and paragraph styling."
        ),
        "agent_excerpt": (
            "CMS Rich Text fields only store unformatted plain text and strip out all heading, paragraph, and site font styling when displayed on the live site."
        ),
        "conflict_detail": "Rich Text field formatting capability: stores formatted text using site font styles vs stores plain text only and strips styling.",
        "coexistence_condition": "",
    },
    "P06": {
        "kb_excerpt": (
            "You can add a 'Book' button to your Facebook business page so clients can book your Wix Bookings services while browsing social media. "
            "If you experience technical issues with the Facebook button setup, contact Facebook for support."
        ),
        "agent_excerpt": (
            "The Wix Bookings 'Book' button works on personal Facebook profiles without a Facebook business page, and Wix Support directly fixes Facebook-side button glitches."
        ),
        "conflict_detail": "Requirement of a Facebook business page (required vs works on personal profiles) and support ownership for Facebook technical issues.",
        "coexistence_condition": "",
    },
    "P07": {
        "kb_excerpt": (
            "When uploading verification documents for Wix Payments, the photo ID must verify that the Wix Payments account owner matches the bank account owner, "
            "and all documents must be issued within the same country selected in your Wix Payments setup."
        ),
        "agent_excerpt": (
            "For Wix Payments verification, you can upload a photo ID issued by any country even if it differs from the country selected in your Wix Payments setup, "
            "and the bank account can belong to a different person than the Wix Payments account owner."
        ),
        "conflict_detail": "Document issuing country (must match setup country vs any country) and owner match requirement (must match bank account owner vs can be different person).",
        "coexistence_condition": "",
    },
    "P08": {
        "kb_excerpt": (
            "Having customers' card details on file allows you to charge a customer without them being present, "
            "but you must obtain proper customer authorization and follow card-on-file rules to avoid unexpected charges."
        ),
        "agent_excerpt": (
            "Wix Stores lets merchants save and charge any customer's credit card on file automatically without needing the customer's permission or card-on-file authorization."
        ),
        "conflict_detail": "Customer authorization requirement for card-on-file charges: authorization required vs charging automatically without permission.",
        "coexistence_condition": "",
    },

    # ===================== 8 PSEUDO CONTRADICTIONS (BOTH TRUE) =====================
    "P09": {
        "kb_excerpt": (
            "When 'Control item visibility' is enabled in a CMS collection, setting an item's status to Hidden hides it from visitors on your Live Site."
        ),
        "agent_excerpt": (
            "Setting a CMS item to Hidden still allows site owners and collaborators to view and edit that item inside the CMS Dashboard / Editor."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different environments/audiences: Hidden hides items from public visitors on the Live Site, while owners/collaborators can still view and edit them in the CMS Dashboard.",
    },
    "P10": {
        "kb_excerpt": (
            "On the current Wix Email Marketing plans, your monthly balance is measured by the total number of emails you can send to recipients per month."
        ),
        "agent_excerpt": (
            "If you are on a legacy Ascend by Wix plan, your monthly balance is still determined by the number of email campaigns you send per month."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different plan generations: new Email Marketing plans count emails/month, whereas legacy Ascend by Wix plans count campaigns/month.",
    },
    "P11": {
        "kb_excerpt": (
            "In the classic Wix Editor, add a Google Maps element by clicking Add Elements (+) on the left sidebar, selecting Contact & Forms, and dragging Google Maps onto the page."
        ),
        "agent_excerpt": (
            "In Wix Studio Editor, add a Google Map by opening the Add panel (+), going to Embed & Social -> Maps, and pinning it inside a responsive section."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different editor platforms: classic Wix Editor vs Wix Studio Editor have different menu paths.",
    },
    "P12": {
        "kb_excerpt": (
            "In the desktop Wix Dashboard (Store Products -> Inventory), you can bulk-update stock counts across multiple products using the inventory table."
        ),
        "agent_excerpt": (
            "In the Wix mobile app, you manage inventory per product or product variant by opening Products, tapping the item, and toggling Track Inventory."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different interfaces: Desktop Dashboard vs Wix Mobile App offer different navigation paths and workflows.",
    },
    "P13": {
        "kb_excerpt": (
            "For Wix Bookings Appointments (1-on-1 sessions), clients can book individual time slots and pay either online, in person, or a deposit online with the remainder in person."
        ),
        "agent_excerpt": (
            "For Wix Bookings Courses (multi-session series), clients book and pay for the entire course upfront rather than paying per individual session."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different service types in Wix Bookings: 1-on-1 Appointments vs multi-session Courses have different payment structures.",
    },
    "P14": {
        "kb_excerpt": (
            "You cannot directly swap the template of an existing published Wix site; to use a new template, you need to create a new site with that template."
        ),
        "agent_excerpt": (
            "After building your new site with a different template, you can reassign your existing Wix Premium plan and domain from the old site to the new site without buying a second plan."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different actions in the same workflow: template cannot be swapped in-place on the existing site, AND the existing Premium plan can be transferred to the newly created site.",
    },
    "P15": {
        "kb_excerpt": (
            "For Wix Payments merchants in the US, the monthly fees invoice issued on the 1st of each month summarizes all processing fees collected in the previous month without EU VAT."
        ),
        "agent_excerpt": (
            "For Wix Payments merchants registered in the European Union, the monthly fees invoice includes applicable EU VAT details and reverse-charge information where eligible."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different merchant jurisdictions: US merchants vs EU merchants have different VAT rules on monthly fee invoices.",
    },
    "P16": {
        "kb_excerpt": (
            "When using Wix Multilingual with auto-translation enabled, standard storefront labels and button texts are translated automatically into the secondary language."
        ),
        "agent_excerpt": (
            "When translating a store in manual mode (or refining brand-specific product descriptions), store owners enter and edit product titles and descriptions manually in the Translation Manager."
        ),
        "conflict_detail": "",
        "coexistence_condition": "Different translation modes: auto-translation vs manual translation/editing in Wix Multilingual.",
    },
}


def main() -> None:
    bp = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
    pairs_out: list[dict] = []

    for entry in bp["q2_pairs"]:
        pid = entry["pair_id"]
        spec = PAIRS_CONTENT[pid]
        is_contra = entry["is_contradiction"]
        if is_contra and not spec["conflict_detail"]:
            raise ValueError(f"{pid}: true_contradiction must have conflict_detail")
        if not is_contra and not spec["coexistence_condition"]:
            raise ValueError(f"{pid}: pseudo_contradiction must have coexistence_condition")

        pairs_out.append(
            {
                "pair_id": pid,
                "split": entry["split"],
                "pair_type": entry["pair_type"],
                "is_contradiction": is_contra,
                "topic": entry["topic"],
                "source_article_id": entry["source_article_id"],
                "source_article_title": entry["source_article_title"],
                "kb_excerpt": spec["kb_excerpt"],
                "agent_excerpt": spec["agent_excerpt"],
                "conflict_detail": spec["conflict_detail"],
                "coexistence_condition": spec["coexistence_condition"],
                "generation_type": "synthetic_from_kb",
                "verification_status": "pending_review",
                "notes": entry["design_note"],
            }
        )

    assert len(pairs_out) == 16
    OUT_PAIRS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PAIRS_PATH.open("w", encoding="utf-8") as f:
        for p in pairs_out:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"Wrote {len(pairs_out)} Q2 pairs -> {OUT_PAIRS_PATH}")


if __name__ == "__main__":
    main()
