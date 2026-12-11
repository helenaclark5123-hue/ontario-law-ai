"""Where to go next: official bodies and free legal help in Ontario.

Every name, link and phone number here was checked on the organization's own
official website on November 23, 2026. These are fixed lists, not written by
the AI, so the assistant can't invent a body or a link. Re-check them
from time to time: government web addresses change.
"""

# ---- Next steps, by Act -----------------------------------------------------
# (name, what people can do there, link)
LTB = ("Landlord and Tenant Board", "Resolves disputes between landlords and tenants.",
       "https://tribunalsontario.ca/ltb/")
ESA_CLAIM = ("Employment standards claim (Ministry of Labour)",
             "Workers can file a claim if they believe the Employment Standards Act is being broken.",
             "https://www.ontario.ca/document/your-guide-employment-standards-act-0/filing-claim")
SAFETY = ("Workplace health and safety complaint (Ministry of Labour)",
          "Workers can file a complaint about unsafe conditions, or harassment or violence at work.",
          "https://www.ontario.ca/page/filing-workplace-health-and-safety-complaint")
CONSUMER = ("Consumer Protection Ontario complaint",
            "People can file a complaint against a business, including collection agencies and payday lenders.",
            "https://www.ontario.ca/page/filing-consumer-complaint")
SMALL_CLAIMS = ("Small Claims Court", "People can sue for money or property worth $50,000 or less.",
                "https://www.ontario.ca/page/suing-someone-small-claims-court")
HRTO = ("Human Rights Tribunal of Ontario", "Resolves claims of discrimination and harassment under the Human Rights Code.",
        "https://tribunalsontario.ca/hrto/")
HRLSC = ("Human Rights Legal Support Centre", "Free legal help with Human Rights Code claims.",
         "https://www.hrlsc.on.ca/")
WSIB = ("Workplace Safety and Insurance Board (WSIB)", "Workers report a work injury or illness and claim benefits.",
        "https://www.wsib.ca/")
SBT = ("Social Benefits Tribunal", "People can appeal Ontario Works or ODSP decisions about eligibility or amounts.",
       "https://tribunalsontario.ca/sbt/")
CAT = ("Condominium Authority Tribunal", "Resolves many condo disputes online.",
       "https://www.condoauthorityontario.ca/tribunal/")
CCB = ("Consent and Capacity Board", "Holds hearings about consent to treatment, capacity and involuntary admission.",
       "https://www.ccboard.on.ca/")
IPC = ("Information and Privacy Commissioner of Ontario", "People can file a complaint about access to or privacy of health records.",
       "https://www.ipc.on.ca/en/privacy-individuals/filing-a-privacy-complaint")
CFSRB = ("Child and Family Services Review Board",
         "Hears certain complaints about children's aid societies, foster placements and school expulsions.",
         "https://tribunalsontario.ca/cfsrb/")
LTC = ("Long-Term Care Family Support and Action Line", "Concerns about a long-term care home: 1-866-434-0144 (toll free).",
       "https://www.ontario.ca/page/long-term-care-home-complaint-process")
TICKETS = ("Provincial offences tickets", "Check a ticket, see your options, or request a meeting to resolve it.",
           "https://www.ontario.ca/page/check-status-traffic-tickets-and-fines-online-or-request-meeting-resolve-your-case")
FLIC = ("Family Law Information Centres", "Free information about separation, children, child protection and court.",
        "https://www.ontario.ca/page/family-law-information-centres")

CTA = ("Canadian Transportation Agency: air travel complaints",
       "If an airline doesn't resolve a problem, people can complain to this federal agency.",
       "https://otc-cta.gc.ca/eng/air-travel-complaints-overview")
CCTS = ("Commission for Complaints for Telecom-television Services (CCTS)",
        "A free, independent service for complaints about phone, internet and TV providers.",
        "https://www.ccts-cprst.ca/for-consumers/telecom-complaints/methods-of-submitting-a-complaint/")

FCAC = ("Financial Consumer Agency of Canada",
        "If your bank or credit card company doesn't resolve a complaint, FCAC explains your rights and the next step.",
        "https://www.canada.ca/en/financial-consumer-agency/services/complaints.html")

# Next steps by policy library group (see policies.py).
POLICY_NEXT_STEPS = {
    "Air travel": [CTA],
    "Phone and internet": [CCTS],
    "Stores and returns": [CONSUMER, SMALL_CLAIMS],
    "Food and delivery": [CONSUMER, SMALL_CLAIMS],
    "Banks and credit cards": [FCAC],
}

NEXT_STEPS = {
    "Residential Tenancies Act, 2006": [LTB],
    "Employment Standards Act, 2000": [ESA_CLAIM, SMALL_CLAIMS],
    "Occupational Health and Safety Act": [SAFETY],
    "Workplace Safety and Insurance Act, 1997": [WSIB],
    "Consumer Protection Act, 2002": [CONSUMER, SMALL_CLAIMS],
    "Payday Loans Act, 2008": [CONSUMER],
    "Collection and Debt Settlement Services Act": [CONSUMER],
    "Human Rights Code": [HRTO, HRLSC],
    "Ontario Works Act, 1997": [SBT],
    "Ontario Disability Support Program Act, 1997": [SBT],
    "Condominium Act, 1998": [CAT],
    "Health Care Consent Act, 1996": [CCB],
    "Mental Health Act": [CCB],
    "Personal Health Information Protection Act, 2004": [IPC],
    "Child, Youth and Family Services Act, 2017": [CFSRB, FLIC],
    "Fixing Long-Term Care Act, 2021": [LTC],
    "Highway Traffic Act": [TICKETS],
    "Provincial Offences Act": [TICKETS],
    "Courts of Justice Act": [SMALL_CLAIMS],
    "Family Law Act": [FLIC],
    "Children's Law Reform Act": [FLIC],
}

# Acts where we always suggest talking to a professional (family and custody).
FAMILY_ACTS = {"Family Law Act", "Children's Law Reform Act", "Child, Youth and Family Services Act, 2017"}

# ---- Free and low-cost legal help ------------------------------------------
# (name, what it offers, link, phone or "")
FREE_HELP = [
    ("Legal Aid Ontario", "May pay for a lawyer if you qualify (based on income and assets). Help in 300+ languages.",
     "https://www.legalaid.on.ca/", "1-800-668-8258"),
    ("Community legal clinics", "Free legal information, advice or representation, generally for people with low income. "
     "Find the clinic near you.", "https://www.legalaid.on.ca/legal-clinics/", ""),
    ("Steps to Justice", "Free, plain-language answers to common legal problems in Ontario, from CLEO.",
     "https://stepstojustice.ca/", ""),
    ("CLEO (Community Legal Education Ontario)", "Free, plain-language legal information.", "https://www.cleo.on.ca/", ""),
    ("Pro Bono Ontario Free Legal Advice Hotline", "Free legal advice for civil problems like housing, work and consumer "
     "issues. Monday to Friday, 9 a.m. to 5 p.m.", "https://www.probonoontario.org/", "1-855-255-7256"),
    ("Law Society Referral Service", "Connects you with a lawyer or paralegal for a free consultation of up to 30 minutes.",
     "https://lso.ca/public-resources/finding-a-lawyer-or-paralegal/law-society-referral-service", ""),
    ("JusticeNet", "Lawyers, paralegals and mediators with reduced fees for people who earn too much for legal aid.",
     "https://justicenet.ca/", ""),
    ("Student legal clinics", "Free help from supervised law students at Ontario's seven law schools, including Osgoode "
     "(CLASP), U of T (Downtown Legal Services) and Queen's (Queen's Legal Aid).",
     "https://www.legalaid.on.ca/student-legal-service-organizations/", ""),
]

# ---- Talk to a professional ---------------------------------------------------
LAO_CRIMINAL = ("Legal Aid Ontario: criminal charges", "https://www.legalaid.on.ca/services/criminal-legal-issues/")
DUTY_COUNSEL = ("Duty counsel: free lawyers at the courthouse", "https://www.legalaid.on.ca/duty-counsel/")
LAO_IMMIGRATION = ("Legal Aid Ontario: refugee and immigration help",
                   "https://www.legalaid.on.ca/services/help-with-immigration-or-refugee-problems/")
LAO = ("Legal Aid Ontario", "https://www.legalaid.on.ca/")
CLINICS = ("Find a community legal clinic", "https://www.legalaid.on.ca/legal-clinics/")
LSRS = ("Law Society Referral Service (free 30-minute consultation)",
        "https://lso.ca/public-resources/finding-a-lawyer-or-paralegal/law-society-referral-service")

ESCALATION = {
    "criminal": ("Criminal charges can have serious consequences.", [LAO_CRIMINAL, DUTY_COUNSEL]),
    "court_date": ("You mentioned a court date or hearing that's already set.", [DUTY_COUNSEL, CLINICS, LSRS]),
    "immigration": ("Immigration and refugee matters are federal law, which The Bridge doesn't cover, and the stakes "
                    "are high.", [LAO_IMMIGRATION, CLINICS]),
    "family": ("Family and custody matters depend a lot on the details of your situation.",
               [(FLIC[0], FLIC[2]), LAO, LSRS]),
    "uncertain": ("The Bridge gave different answers when it asked itself this question several times, so it may be "
                  "unsure.", [CLINICS, LSRS]),
}


# ---- British Columbia and Alberta (links checked on the official sites, Dec 4, 2026) ----
BC_RTB = ("Residential Tenancy Branch (B.C.)", "Information and dispute resolution for landlords and tenants.",
          "https://www2.gov.bc.ca/gov/content/housing-tenancy/residential-tenancies")
BC_ESB = ("Employment standards complaint (B.C.)", "Workers can file a complaint with the Employment Standards Branch.",
          "https://www2.gov.bc.ca/gov/content/employment-business/employment-standards-advice/employment-standards/complaint-process")
BC_CPBC = ("Consumer Protection BC", "Information and complaints about businesses it regulates.",
           "https://www.consumerprotectionbc.ca/")
BC_CRT = ("Civil Resolution Tribunal (B.C.)", "Resolves many small claims disputes online.", "https://civilresolutionbc.ca/")
BC_HRT = ("BC Human Rights Tribunal", "Hears complaints under the B.C. Human Rights Code.", "https://www.bchrt.bc.ca/")
BC_HRC = ("BC Human Rights Clinic", "Free help with human rights complaints in B.C.", "https://bchrc.net/")
AB_RTDRS = ("Residential Tenancy Dispute Resolution Service (Alberta)", "Resolves disputes between landlords and tenants.",
            "https://www.alberta.ca/residential-tenancy-dispute-resolution-service")
AB_ES = ("Employment standards complaint (Alberta)", "Workers can file a complaint about employment standards.",
         "https://www.alberta.ca/file-employment-standards-complaint")
AB_CONSUMER = ("Consumer complaint (Alberta)", "People can file a consumer complaint against a business.",
               "https://www.alberta.ca/file-consumer-complaint")
AB_COURT = ("Alberta Court of Justice: civil claims", "People can sue for up to $100,000 in the Civil division.",
            "https://albertacourts.ca/cj/areas-of-law/civil")
AB_AHRC = ("Alberta Human Rights Commission", "Takes complaints under the Alberta Human Rights Act.",
           "https://albertahumanrights.ab.ca/")

NEXT_STEPS.update({
    "B.C. Residential Tenancy Act": [BC_RTB],
    "B.C. Employment Standards Act": [BC_ESB, BC_CRT],
    "B.C. Business Practices and Consumer Protection Act": [BC_CPBC, BC_CRT],
    "B.C. Human Rights Code": [BC_HRT, BC_HRC],
    "Alberta Residential Tenancies Act": [AB_RTDRS],
    "Alberta Employment Standards Code": [AB_ES, AB_COURT],
    "Alberta Consumer Protection Act": [AB_CONSUMER, AB_COURT],
    "Alberta Human Rights Act": [AB_AHRC],
})

# Next steps for the policy library, by province (federal bodies are the same everywhere).
POLICY_NEXT_STEPS_BY_PROVINCE = {
    "ON": POLICY_NEXT_STEPS,
    "BC": {**POLICY_NEXT_STEPS, "Stores and returns": [BC_CPBC, BC_CRT], "Food and delivery": [BC_CPBC, BC_CRT]},
    "AB": {**POLICY_NEXT_STEPS, "Stores and returns": [AB_CONSUMER, AB_COURT], "Food and delivery": [AB_CONSUMER, AB_COURT]},
    "OTHER": {k: v for k, v in POLICY_NEXT_STEPS.items() if k in ("Air travel", "Phone and internet", "Banks and credit cards")},
}

FREE_HELP_BY_PROVINCE = {
    "ON": FREE_HELP,
    "BC": [
        ("Legal Aid BC", "Free legal help for people who qualify, and free legal information.", "https://legalaid.bc.ca/",
         "1-866-577-2525"),
        ("Clicklaw", "Plain-language legal information and help for people in B.C.", "https://www.clicklaw.bc.ca/", ""),
        ("Access Pro Bono", "Free legal services from volunteer lawyers in B.C.", "https://accessprobono.ca/", ""),
        ("Tenant Resource & Advisory Centre (TRAC)", "Free information for tenants in B.C.", "https://tenants.bc.ca/", ""),
        ("Law Students' Legal Advice Program", "Free help from supervised UBC law students.", "https://lslap.bc.ca/", ""),
        ("BC Human Rights Clinic", "Free help with human rights complaints.", "https://bchrc.net/", ""),
    ],
    "AB": [
        ("Legal Aid Alberta", "Legal help for people who qualify. Apply by phone Monday to Friday.",
         "https://www.legalaid.ab.ca/", "1-866-845-3425"),
        ("CPLEA", "Plain-language legal information for Albertans.", "https://www.cplea.ca/", ""),
        ("Pro Bono Law Alberta", "Free legal help from volunteer lawyers.", "https://www.pbla.ca/", ""),
        ("Student Legal Services of Edmonton", "Free help from supervised law students.", "https://www.slsedmonton.com/", ""),
        ("Calgary Legal Guidance", "Free legal help in Calgary.", "https://clg.ab.ca/", ""),
        ("Law Society of Alberta: find a lawyer", "Help finding a lawyer in Alberta.",
         "https://www.lawsociety.ab.ca/public/lawyer-referral/", ""),
    ],
}

# The "talk to a professional" links, by province.
_BC_AID = ("Legal Aid BC", "https://legalaid.bc.ca/")
_BC_APB = ("Access Pro Bono", "https://accessprobono.ca/")
_AB_AID = ("Legal Aid Alberta", "https://www.legalaid.ab.ca/")
_AB_LSA = ("Law Society of Alberta: find a lawyer", "https://www.lawsociety.ab.ca/public/lawyer-referral/")
ESCALATION_BY_PROVINCE = {
    "ON": ESCALATION,
    "BC": {key: (sentence, [_BC_AID, _BC_APB]) for key, (sentence, _) in ESCALATION.items()},
    "AB": {key: (sentence, [_AB_AID, _AB_LSA]) for key, (sentence, _) in ESCALATION.items()},
}
ESCALATION_BY_PROVINCE["OTHER"] = ESCALATION_BY_PROVINCE["ON"]  # replaced in the app by a general note


# ---- Saskatchewan, Manitoba, Nova Scotia, New Brunswick, Newfoundland and Labrador, P.E.I. ----
# Links checked on the official sites, Dec 6, 2026. (The P.E.I. government and P.E.I. Human
# Rights Commission pages block automated checks, so those were confirmed through search results.)
# No phone numbers here: link to the official pages, which list the current numbers.
def _link(name, what, url):
    return (name, what, url)


SK_ORT = _link("Office of Residential Tenancies (Sask.)", "Resolves disputes between landlords and tenants.",
               "https://www.saskatchewan.ca/government/government-structure/boards-commissions-and-agencies/office-of-residential-tenancies")
SK_ES = _link("Employment standards complaint (Sask.)", "Workers can file a complaint about employment standards.",
              "https://www.saskatchewan.ca/business/employment-standards/complaints-investigations-enforcement-and-fines/file-an-employment-standards-complaint")
SK_FCAA = _link("Consumer complaint (Sask. FCAA)", "People can file a complaint about a business.",
                "https://fcaa.gov.sk.ca/consumers-investors-pension-plan-members/consumers/purchasing-goods-and-services/complaints")
SK_HRC = _link("Saskatchewan Human Rights Commission", "Takes complaints under the Saskatchewan Human Rights Code.",
               "https://saskhrc.ca/")
MB_RTB = _link("Residential Tenancies Branch (Manitoba)", "Information and dispute resolution for landlords and tenants.",
               "https://www.gov.mb.ca/cca/rtb/")
MB_ES = _link("Employment standards claim (Manitoba)", "Workers can file a claim about employment standards.",
              "https://www.gov.mb.ca/labour/standards/claims.html")
MB_CPO = _link("Consumer Protection Office (Manitoba)", "People can file a complaint about a business.",
               "https://www.gov.mb.ca/cp/cpo/complaint.html")
MB_HRC = _link("Manitoba Human Rights Commission", "Takes complaints under the Manitoba Human Rights Code.",
               "https://www.manitobahumanrights.ca/")
NS_RT = _link("Residential Tenancies Program (N.S.)", "Information and dispute resolution for landlords and tenants.",
              "https://novascotia.ca/residential-tenancies-tenants-and-landlords/")
NS_LS = _link("Labour standards complaint (N.S.)", "Workers can file a complaint under the Labour Standards Code.",
              "https://novascotia.ca/lae/employmentrights/process.asp")
NS_CONSUMER = _link("Complaint about a business (N.S.)", "People can make a complaint about a business.",
                    "https://www.novascotia.ca/make-complaint-about-business")
NS_HRC = _link("Nova Scotia Human Rights Commission", "Takes complaints under the Nova Scotia Human Rights Act.",
               "https://humanrights.novascotia.ca/")
NB_RENT = _link("Renting in New Brunswick", "Government information for renters and landlords, and the forms.",
                "https://www.gnb.ca/en/topic/family-home-community/renting.html")
NB_ES = _link("Employment standards (N.B.)", "Information on employment standards and how to file a complaint.",
              "https://www.gnb.ca/en/topic/jobs-workplaces/labour-market-workforce/employment-standards.html")
NB_FCNB = _link("Financial and Consumer Services Commission (N.B.)", "People can submit a consumer complaint.",
                "https://fcnb.ca/en/online-services/submit-a-complaint")
NB_HRC = _link("New Brunswick Human Rights Commission", "Takes complaints under the New Brunswick Human Rights Act.",
               "https://www2.gnb.ca/content/gnb/en/departments/nbhrc.html")
NL_RT = _link("Residential Tenancies (N.L.)", "Information and dispute resolution for landlords and tenants.",
              "https://www.gov.nl.ca/dgsnl/landlord/")
NL_LS = _link("Labour standards (N.L.)", "Information on labour standards and how to file a complaint.",
              "https://www.gov.nl.ca/gs/labour/nonunion/")
NL_CONSUMER = _link("Consumer affairs (N.L.)", "Information and complaints about businesses.",
                    "https://www.gov.nl.ca/dgsnl/consumer/")
NL_HRC = _link("Human Rights Commission (N.L.)", "Takes complaints under the Newfoundland and Labrador Human Rights Act.",
               "https://thinkhumanrights.ca/")
PE_IRAC = _link("Rental Office (P.E.I.)", "Information and dispute resolution for landlords and tenants.",
                "https://peirentaloffice.ca/")
PE_ES = _link("Employment standards complaint (P.E.I.)", "Workers can file a formal complaint under the Employment Standards Act.",
              "https://www.princeedwardisland.ca/en/service/file-a-formal-complaint-under-the-pei-employment-standards-act-non-union-or-the-pei")
PE_CONSUMER = _link("Consumer complaints (P.E.I.)", "Financial and Consumer Services takes complaints about businesses.",
                    "https://www.princeedwardisland.ca/en/information/justice-and-public-safety/complaints-financial-and-consumer-services")
PE_HRC = _link("P.E.I. Human Rights Commission", "Takes complaints under the P.E.I. Human Rights Act.",
               "https://www.peihumanrights.ca/complaint-process")

NEXT_STEPS.update({
    "Sask. Residential Tenancies Act, 2006": [SK_ORT],
    "Sask. Saskatchewan Employment Act": [SK_ES],
    "Sask. Consumer Protection and Business Practices Act": [SK_FCAA],
    "Sask. Saskatchewan Human Rights Code, 2018": [SK_HRC],
    "Manitoba Residential Tenancies Act": [MB_RTB],
    "Manitoba Employment Standards Code": [MB_ES],
    "Manitoba Consumer Protection Act": [MB_CPO],
    "Manitoba Human Rights Code": [MB_HRC],
    "N.S. Residential Tenancies Act": [NS_RT],
    "N.S. Labour Standards Code": [NS_LS],
    "N.S. Consumer Protection Act": [NS_CONSUMER],
    "N.S. Human Rights Act": [NS_HRC],
    "N.B. Residential Tenancies Act": [NB_RENT],
    "N.B. Employment Standards Act": [NB_ES],
    "N.B. Consumer Product Warranty and Liability Act": [NB_FCNB],
    "N.B. Human Rights Act": [NB_HRC],
    "N.L. Residential Tenancies Act, 2018": [NL_RT],
    "N.L. Labour Standards Act": [NL_LS],
    "N.L. Consumer Protection and Business Practices Act": [NL_CONSUMER],
    "N.L. Human Rights Act, 2010": [NL_HRC],
    "P.E.I. Residential Tenancy Act": [PE_IRAC],
    "P.E.I. Employment Standards Act": [PE_ES],
    "P.E.I. Consumer Protection Act": [PE_CONSUMER],
    "P.E.I. Human Rights Act": [PE_HRC],
})

for _code, _consumer in (("SK", SK_FCAA), ("MB", MB_CPO), ("NS", NS_CONSUMER), ("NB", NB_FCNB),
                         ("NL", NL_CONSUMER), ("PE", PE_CONSUMER)):
    POLICY_NEXT_STEPS_BY_PROVINCE[_code] = {**POLICY_NEXT_STEPS, "Stores and returns": [_consumer],
                                            "Food and delivery": [_consumer]}

# (name, what it does, link, phone). Phone left blank: the linked pages list current numbers.
_FREE = {
    "SK": [("Legal Aid Saskatchewan", "Legal help for people who qualify.", "https://legalaid.sk.ca/"),
           ("PLEA Saskatchewan", "Plain-language legal information for people in Saskatchewan.", "https://plea.org/")],
    "MB": [("Legal Aid Manitoba", "Legal help for people who qualify.", "https://www.legalaid.mb.ca/"),
           ("Community Legal Education Association", "Free legal information for Manitobans.", "https://www.communitylegal.mb.ca/")],
    "NS": [("Nova Scotia Legal Aid", "Legal help for people who qualify.", "https://www.nslegalaid.ca/"),
           ("Legal Information Society of Nova Scotia", "Free legal information and referrals.", "https://www.legalinfo.org/")],
    "NB": [("New Brunswick Legal Aid", "Legal help for people who qualify.", "https://www.legalaid-aidejuridique-nb.ca/home/"),
           ("Public Legal Education and Information Service of N.B.", "Free plain-language legal information.", "https://legalinfonb.ca")],
    "NL": [("Legal Aid Newfoundland and Labrador", "Legal help for people who qualify.", "https://www.legalaid.nl.ca/"),
           ("Public Legal Information Association of N.L.", "Free legal information and referrals.", "https://publiclegalinfo.com/")],
    "PE": [("Legal Aid (P.E.I.)", "Family, civil and criminal legal aid for people who qualify.",
            "https://www.princeedwardisland.ca/en/information/justice-and-public-safety/legal-aid"),
           ("Community Legal Information (P.E.I.)", "Free legal information and referrals.", "https://legalinfopei.ca/")],
}
for _code, _items in _FREE.items():
    FREE_HELP_BY_PROVINCE[_code] = [(name, what, url, "") for name, what, url in _items]
    _links = [(name, url) for name, _, url in _items]
    ESCALATION_BY_PROVINCE[_code] = {key: (sentence, _links) for key, (sentence, _) in ESCALATION.items()}


# ---- Quebec, Yukon, Northwest Territories (checked Dec 6, 2026) ----
# The N.W.T. government sites didn't load from here, so those four links were confirmed
# through search results. No working Yukon legal aid or general consumer complaint page
# could be confirmed, so Yukon points to its public legal information service instead.
QC_TAL = _link("Tribunal administratif du logement (Quebec)", "Hears disputes between landlords and tenants.",
               "https://www.tal.gouv.qc.ca/en")
QC_CNESST = _link("Labour standards complaint (CNESST)", "Workers can file a complaint about labour standards.",
                  "https://www.cnesst.gouv.qc.ca/en/file-complaint")
QC_OPC = _link("Office de la protection du consommateur", "Information and help with a problem with a business.",
               "https://www.opc.gouv.qc.ca/en/consumer/")
QC_CDPDJ = _link("Commission des droits de la personne et des droits de la jeunesse",
                 "Takes complaints under the Quebec Charter of human rights and freedoms.", "https://www.cdpdj.qc.ca/en")
YT_RTO = _link("Residential Tenancies Office (Yukon)", "Dispute resolution for landlords and tenants.",
               "https://yukon.ca/en/resolve-landlord-or-tenant-dispute")
YT_ES = _link("Wage complaint (Yukon employment standards)", "Workers can submit a wage complaint.",
              "https://yukon.ca/en/employment/employment-standards/submit-wage-complaint")
YT_PLEA = _link("Yukon Public Legal Education Association", "Free legal information and referrals in Yukon.",
                "https://www.yplea.com/")
YT_HRC = _link("Yukon Human Rights Commission", "Takes complaints under the Yukon Human Rights Act.",
               "https://yukonhumanrights.ca/")
NT_RENTAL = _link("Rental Office (N.W.T.)", "Rental officers resolve disputes between landlords and tenants.",
                  "https://www.justice.gov.nt.ca/en/rental-officer-decisions/")
NT_ES = _link("Employment standards complaint (N.W.T.)", "Workers can file a complaint about employment standards.",
              "https://www.ece.gov.nt.ca/en/services/employment-standards/filing-complaint")
NT_CONSUMER = _link("Consumer Affairs (N.W.T.)", "Free complaint and mediation service for problems with a business.",
                    "https://www.maca.gov.nt.ca/en/services/consumer-affairs")
NT_HRC = _link("N.W.T. Human Rights Commission", "Takes complaints under the N.W.T. Human Rights Act.",
               "https://nwthumanrights.ca/")

NEXT_STEPS.update({
    "Civil Code of Québec": [QC_TAL],
    "Que. Act respecting labour standards": [QC_CNESST],
    "Que. Consumer Protection Act": [QC_OPC],
    "Que. Charter of human rights and freedoms": [QC_CDPDJ],
    "Yukon Residential Tenancies Act": [YT_RTO],
    "Yukon Employment Standards Act": [YT_ES],
    "Yukon Consumers Protection Act": [YT_PLEA],
    "Yukon Human Rights Act": [YT_HRC],
    "N.W.T. Residential Tenancies Act": [NT_RENTAL],
    "N.W.T. Employment Standards Act": [NT_ES],
    "N.W.T. Consumer Protection Act": [NT_CONSUMER],
    "N.W.T. Human Rights Act": [NT_HRC],
})
for _code, _consumer in (("QC", QC_OPC), ("YT", YT_PLEA), ("NT", NT_CONSUMER)):
    POLICY_NEXT_STEPS_BY_PROVINCE[_code] = {**POLICY_NEXT_STEPS, "Stores and returns": [_consumer],
                                            "Food and delivery": [_consumer]}
_FREE2 = {
    "QC": [("Legal Aid Quebec (Commission des services juridiques)", "Free or low-cost lawyers for people who qualify.",
            "https://www.csj.qc.ca/home/"),
           ("Éducaloi", "Plain-language legal information for Quebec.", "https://educaloi.qc.ca/en/")],
    "YT": [("Yukon Public Legal Education Association", "Free legal information and referrals.", "https://www.yplea.com/"),
           ("Yukon Human Rights Commission", "Free, confidential questions about human rights.", "https://yukonhumanrights.ca/")],
    "NT": [("Legal Aid (N.W.T.)", "Legal help for people who qualify, and free outreach advice.",
            "https://www.justice.gov.nt.ca/en/legal-aid/"),
           ("N.W.T. Human Rights Commission", "Information and complaints about discrimination.", "https://nwthumanrights.ca/")],
}
for _code, _items in _FREE2.items():
    FREE_HELP_BY_PROVINCE[_code] = [(name, what, url, "") for name, what, url in _items]
    _links = [(name, url) for name, _, url in _items]
    ESCALATION_BY_PROVINCE[_code] = {key: (sentence, _links) for key, (sentence, _) in ESCALATION.items()}
