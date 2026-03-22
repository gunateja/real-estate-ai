"""
data/agreements.py
===================
Generate professional Indian real estate revenue agreements:
  1. Rental / Leave-and-Licence Agreement
  2. Sale Agreement / MOU
  3. Lease Deed (commercial)
  4. Revenue Sharing Agreement (co-investment)
  5. Property Management Agreement

Uses OpenAI GPT-4o-mini when available, else fills a professional template.
"""

import json
from datetime import datetime, timedelta
from typing import Optional
import pytz

import config.settings as cfg
from utils.helpers import format_inr
from utils.logger import get_logger

log = get_logger(__name__)
IST = pytz.timezone("Asia/Kolkata")


AGREEMENT_TYPES = {
    "rental":     "Rental / Leave-and-Licence Agreement",
    "sale_mou":   "Sale Agreement / MOU",
    "lease":      "Commercial Lease Deed",
    "revenue":    "Revenue Sharing Agreement",
    "mgmt":       "Property Management Agreement",
}


# ── Template engine (used when LLM unavailable) ───────────────────────────────

def _rental_template(prop: dict, params: dict) -> str:
    today      = datetime.now(IST)
    start_date = params.get("start_date", today.strftime("%d %B %Y"))
    months     = params.get("tenure_months", 11)
    end_date   = (today + timedelta(days=months * 30)).strftime("%d %B %Y")
    rent       = params.get("monthly_rent", prop.get("rent_monthly", 20000))
    deposit    = params.get("deposit", rent * 2)
    landlord   = params.get("landlord_name", "Mr. [Landlord Name]")
    tenant     = params.get("tenant_name",   "Mr. [Tenant Name]")
    addr       = f"{prop.get('area')}, {prop.get('city')} - {prop.get('pincode', '500000')}"
    bhk        = f"{prop.get('bedrooms', 2)} BHK {prop.get('property_type', 'Apartment')}"
    sqft       = prop.get("sqft", 1200)
    increment  = params.get("annual_increment_pct", 10)

    return f"""
LEAVE AND LICENCE AGREEMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This Leave and Licence Agreement is executed on {today.strftime("%d %B %Y")} at {prop.get('city')}.

BETWEEN

LICENSOR (Landlord):
Name:    {landlord}
Address: [Landlord Address]
(hereinafter referred to as "the Licensor")

AND

LICENSEE (Tenant):
Name:    {tenant}
Address: [Tenant Current Address]
(hereinafter referred to as "the Licensee")

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PROPERTY DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Description:  {bhk}, {sqft:,} sq.ft.
Address:      {addr}
Furnished:    {"Fully Furnished" if prop.get("is_furnished") else "Unfurnished / Semi-Furnished"}
Floor:        {prop.get("floor", "G")} of {prop.get("total_floors", "—")}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TERMS AND CONDITIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. TENURE
   This agreement shall be valid for {months} (eleven) months
   commencing from {start_date} to {end_date}.

2. LICENCE FEE (RENT)
   Monthly Rent:          {format_inr(rent)}
   Payable on or before:  5th of every calendar month
   Annual Increment:      {increment}% per annum on renewal
   Payment Mode:          Bank Transfer / UPI

3. SECURITY DEPOSIT
   Refundable Deposit:    {format_inr(deposit)}
   (Equivalent to {round(deposit/rent)} months' rent)
   Payable before:        Possession date
   Refundable within:     30 days of vacating the premises

4. UTILITIES
   Electricity, water, gas, internet, and maintenance charges
   shall be borne exclusively by the Licensee.
   Society maintenance charges (if any) to be borne by Licensor.

5. USE OF PREMISES
   The Licensee shall use the premises solely for residential
   purposes and shall not sublet, assign, or part with possession.

6. CONDITION OF PREMISES
   The Licensee shall maintain the premises in good condition and
   return it in the same state, subject to normal wear and tear.

7. NOTICE PERIOD
   Either party may terminate this agreement by giving 30 (thirty)
   days' written notice before the end of the tenure.

8. PROHIBITED ACTIVITIES
   The Licensee shall not:
   (a) Carry out any structural alterations
   (b) Use premises for commercial/illegal activities
   (c) Keep pets without prior written consent of Licensor
   (d) Create nuisance or disturbance to neighbours

9. RIGHT OF ENTRY
   The Licensor shall have the right to inspect the premises
   with 24-hour prior notice.

10. GOVERNING LAW
    This agreement shall be governed by the laws of India and
    subject to the jurisdiction of courts in {prop.get('city')}.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SIGNATURES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LICENSOR                          LICENSEE
(Landlord)                        (Tenant)

Name:  {landlord}                 Name:  {tenant}
Sign:  ___________________         Sign:  ___________________
Date:  {today.strftime("%d/%m/%Y")}                      Date:  {today.strftime("%d/%m/%Y")}


WITNESSES:

1. Name: _________________________    Sign: _______________
   Address: ______________________

2. Name: _________________________    Sign: _______________
   Address: ______________________

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
NOTE: This agreement should be registered at the local
Sub-Registrar Office and stamp duty must be paid as per
{prop.get('city')} State Stamp Duty Schedule.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


def _sale_mou_template(prop: dict, params: dict) -> str:
    today   = datetime.now(IST)
    price   = params.get("agreed_price", prop.get("price", 5000000))
    token   = params.get("token_amount", round(price * 0.02, -3))
    reg_days= params.get("registration_days", 60)
    reg_date= (today + timedelta(days=reg_days)).strftime("%d %B %Y")
    seller  = params.get("seller_name",  "Mr. [Seller Name]")
    buyer   = params.get("buyer_name",   "Mr. [Buyer Name]")
    addr    = f"{prop.get('area')}, {prop.get('city')}"

    return f"""
MEMORANDUM OF UNDERSTANDING FOR SALE OF PROPERTY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This MOU is executed on {today.strftime("%d %B %Y")} at {prop.get('city')}.

BETWEEN

VENDOR (Seller):
Name:    {seller}
Address: [Seller Address]
Aadhaar: XXXX-XXXX-[last 4 digits]

AND

PURCHASER (Buyer):
Name:    {buyer}
Address: [Buyer Address]
Aadhaar: XXXX-XXXX-[last 4 digits]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PROPERTY SCHEDULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Property:  {prop.get('bedrooms', 2)} BHK {prop.get('property_type')}
Location:  {addr}
Area:      {prop.get('sqft', 0):,} sq.ft.
Property ID (RERA/Society): [___________]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FINANCIAL TERMS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total Agreed Sale Price:    {format_inr(price)}
Token / Advance Amount:     {format_inr(token)}  (paid on execution of this MOU)
Balance Amount:             {format_inr(price - token)}
Balance Payable by:         {reg_date}

Payment Schedule:
  Token (today):            {format_inr(token)}
  Within 30 days:           {format_inr(round((price - token) * 0.5, -3))}
  At Registration:          {format_inr(round((price - token) * 0.5, -3))}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TERMS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. CLEAR TITLE: The Vendor confirms the property is free from
   all encumbrances, liens, mortgages, or disputes.

2. DOCUMENTS: Vendor to provide originals of:
   (a) Sale Deed / Title Deed
   (b) Encumbrance Certificate (last 30 years)
   (c) Property Tax receipts (last 3 years)
   (d) OC / CC (Occupancy / Completion Certificate)
   (e) Society NOC
   (f) RERA certificate (if applicable)

3. REGISTRATION: Sale deed to be registered at Sub-Registrar
   office by {reg_date}. Registration charges and stamp duty
   shall be borne by the Purchaser.

4. POSSESSION: Vacant possession shall be handed over on or
   before the date of registration.

5. DEFAULT BY VENDOR: If Vendor fails to execute sale deed,
   the Vendor shall refund double the token amount.

6. DEFAULT BY PURCHASER: If Purchaser fails to pay balance,
   the token amount shall be forfeited.

7. BROKERAGE: Any brokerage payable to intermediaries shall
   be split equally between Vendor and Purchaser.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SIGNATURES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

VENDOR                            PURCHASER

Name:  {seller}                   Name:  {buyer}
Sign:  ___________________         Sign:  ___________________
Date:  {today.strftime("%d/%m/%Y")}

Witness 1: ________________        Witness 2: ________________
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


def _revenue_sharing_template(prop: dict, params: dict) -> str:
    today      = datetime.now(IST)
    price      = params.get("property_price", prop.get("price", 5000000))
    inv_a      = params.get("investor_a_pct", 60)
    inv_b      = 100 - inv_a
    party_a    = params.get("party_a_name", "Party A (Primary Investor)")
    party_b    = params.get("party_b_name", "Party B (Co-Investor)")
    rent       = params.get("monthly_rent", prop.get("rent_monthly", 20000))
    mgmt_fee   = params.get("mgmt_fee_pct", 5)
    addr       = f"{prop.get('area')}, {prop.get('city')}"

    return f"""
REVENUE SHARING AGREEMENT — CO-INVESTMENT IN PROPERTY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This Revenue Sharing Agreement is executed on {today.strftime("%d %B %Y")}.

BETWEEN:
  Party A: {party_a}
  Party B: {party_b}

PROPERTY: {prop.get('bedrooms', 2)} BHK {prop.get('property_type')} at {addr}
TOTAL INVESTMENT: {format_inr(price)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OWNERSHIP STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Party A:  {inv_a}%  — Capital: {format_inr(price * inv_a / 100)}
  Party B:  {inv_b}%  — Capital: {format_inr(price * inv_b / 100)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REVENUE DISTRIBUTION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Monthly Gross Rent:          {format_inr(rent)}
Less: Management Fee ({mgmt_fee}%): {format_inr(rent * mgmt_fee / 100)}
Net Distributable Rent:      {format_inr(rent * (1 - mgmt_fee / 100))}

  Party A share ({inv_a}%):  {format_inr(rent * (1 - mgmt_fee/100) * inv_a / 100)} per month
  Party B share ({inv_b}%):  {format_inr(rent * (1 - mgmt_fee/100) * inv_b / 100)} per month

Capital Appreciation on Exit:
  Distributed in ratio {inv_a}:{inv_b} after deducting sale expenses.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
KEY TERMS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Lock-in Period: Minimum 3 years before either party can exit
2. Exit Mechanism: Either party may offer to sell their share
   to the other at fair market value (FMV) — Right of First Refusal
3. Decision Making: Major decisions (sale, renovation >₹2L)
   require mutual written consent
4. Accounts: Joint bank account for rent collection and expenses
5. Dispute Resolution: Arbitration under Indian Arbitration Act 1996

SIGNATURES:

Party A: _________________________    Date: _______________
Party B: _________________________    Date: _______________
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


def _mgmt_template(prop: dict, params: dict) -> str:
    today    = datetime.now(IST)
    owner    = params.get("owner_name", "Mr. [Property Owner]")
    mgmt_co  = params.get("mgmt_company", "Real Estate AI Property Management Services")
    fee_pct  = params.get("mgmt_fee_pct", 8)
    rent     = params.get("monthly_rent", prop.get("rent_monthly", 20000))
    addr     = f"{prop.get('area')}, {prop.get('city')}"

    return f"""
PROPERTY MANAGEMENT AGREEMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Date: {today.strftime("%d %B %Y")}

BETWEEN:
  Property Owner:      {owner}
  Management Company:  {mgmt_co}

PROPERTY: {prop.get('bedrooms',2)} BHK at {addr}, {prop.get('sqft',1200):,} sqft

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SCOPE OF SERVICES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

The Management Company agrees to provide:
✅ Tenant sourcing, screening and background verification
✅ Rent collection and monthly disbursement to owner
✅ Lease agreement drafting and renewal
✅ Routine maintenance coordination
✅ Utility management and society liaison
✅ Monthly income statements and expense reports
✅ Vacancy management and reletting within 30 days

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FINANCIAL TERMS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Monthly Rent (Target):    {format_inr(rent)}
Management Fee:           {fee_pct}% of monthly rent = {format_inr(rent * fee_pct / 100)}
Net to Owner per Month:   {format_inr(rent * (1 - fee_pct / 100))}
Vacancy Waiver:           No fee during vacancy periods >15 days
Tenant Finding Fee:       One month rent (one-time, on successful placement)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Owner Sign: ___________________    Date: _______________
Manager Sign: _________________    Date: _______________
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


# ── LLM-enhanced agreement generator ─────────────────────────────────────────

def generate_agreement(
    prop: dict,
    agreement_type: str,
    params: dict,
    use_llm: bool = True,
) -> str:
    """
    Generate a professional property agreement.
    Returns the full agreement as a formatted string.
    """
    # Template fallbacks
    template_fns = {
        "rental":   _rental_template,
        "sale_mou": _sale_mou_template,
        "revenue":  _revenue_sharing_template,
        "mgmt":     _mgmt_template,
    }

    if not use_llm or not cfg.LLM_ENABLED:
        fn = template_fns.get(agreement_type, _rental_template)
        return fn(prop, params)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)

        # Build context
        fn = template_fns.get(agreement_type, _rental_template)
        base_template = fn(prop, params)
        ag_name = AGREEMENT_TYPES.get(agreement_type, "Rental Agreement")

        prompt = f"""You are an expert Indian real estate legal document specialist.
Improve and professionalise this {ag_name} draft.
Make it legally sound for Indian law, clear, and complete.
Keep all the numbers and names exactly as given.
Add any important clauses that are missing for this property type in {prop.get('city')}, India.
Return only the final document text — no commentary.

DRAFT:
{base_template}"""

        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()

    except Exception as e:
        log.warning(f"LLM agreement generation failed: {e}")
        fn = template_fns.get(agreement_type, _rental_template)
        return fn(prop, params)
