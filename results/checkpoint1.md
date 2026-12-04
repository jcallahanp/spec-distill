# Checkpoint 1 — data ready (2026-12-04)

- 440 DeepSeek calls → 439 labeled & check-clean → train 300 / dev 50 / test 50 (+10 adversarial, test-only)
- Label agreement DeepSeek vs Fable (100 calls): requirement F1 0.85, constraint F1 0.68
- Spend $8.76 of $60

## 3 samples
### s0088: Ashgrove Fabrication — BambooHR → Okta (medium, natural; traits: vague_numbers, explicit_no, conflicting_speakers)
```
[00:00:11] Hiro Okafor: Thanks for making time, everyone. I’m Hiro Okafor, solutions architect on our platform—before we get into the integration, can each of you give me a quick view of your role and what you’re hoping to fix?
[00:00:20] Lucia Kaur: Hi Hiro, Lucia Kaur, CIO. We’ve got BambooHR as our HR system and Okta as the identity layer, and the handoff between them is still way too manual. I want a cleaner onboarding and offboarding flow, with audit evidence.
[00:00:35] Sofia Holloway: Sofia Holloway, operations manager. I own a lot of the onboarding coordination, so I’ll probably be the one complaining about the CSV files.
[00:00:41] Bruno Duarte: Bruno Duarte, finance lead. Sorry—I may have to jump for a hard stop around the half hour, but I’m mainly here for controls and audit.
[00:00:49] Hiro Okafor: No problem. I’ll keep us moving. So today I’d like to cover current systems, user lifecycle, volumes, compliance constraints, latency expectations, and what success looks like. Does that work?
[00:01:00] Lucia Kaur: Yes. BambooHR is the source of truth for employee records—hire, transfer, termination, manager changes. Okta is where we manage SSO and app assignments. Today someone on my team exports a report and uploads it, and it’s error-prone.
```
Label: 18 requirements, 4 constraints, 10 open questions, 1 conflicts.
- R-SYS-1 [must/agreed]: The system shall automate the handoff between BambooHR and Okta for employee lifecycle events.
  quote: "We’ve got BambooHR as our HR system and Okta as the identity layer, and the handoff between them is still way too manual." (00:00:20)

### s0425: Bramblecrest Fabrication — Adobe Commerce → SAP Business One (medium, natural; traits: missing_topics, nonnative_jargon, phased_scope, small_talk_numbers)
```
[00:00:15] Mei Moreau: Hi Dana, hi Callum—thanks for making time. I’m Mei from the integration platform team. I thought we’d walk through your current order flow, data, and phasing, then land on next steps. How’s the weather out your way?
[00:00:31] Dana Larsen: Good, good. It’s 74 and breezy, so no complaints. My commute was only 35 minutes today, which is a small win. Happy to jump in.
[00:00:47] Callum Mensah: And I’m still recovering from the match last night—3–2, very late goal. Anyway, yes, we’re ready. Please excuse my English if I switch terms; our internal names are a bit specific.
[00:01:05] Mei Moreau: No problem at all. Can you start with the systems involved and how an order gets from Adobe Commerce into SAP Business One today?
[00:01:24] Callum Mensah: Sure. Adobe Commerce is our web storefront. SAP Business One is the ERP. ShipStation prints labels and handles carrier selection. Today we do what we call O2C—order-to-cash—mostly manual: storefront exports CSV, finance rekeys into SAP, warehouse uses ShipStation. It is, how you say, not elegant.
[00:01:43] Dana Larsen: Sorry, Callum—just to add, finance owns the rekeying and reconciliation, so anything that touches invoices or tax codes has to be visible to us. That’s my main concern.
```
Label: 17 requirements, 5 constraints, 5 open questions, 1 conflicts.
- R-SYS-1 [must/agreed]: The system shall integrate Adobe Commerce, SAP Business One, and ShipStation for order-to-cash.
  quote: "Today we do what we call O2C—order-to-cash—mostly manual: storefront exports CSV, finance rekeys into SAP, warehouse uses ShipStation." (00:01:24)

### s0042: Ravelstone Wholesale — SAP S/4HANA → Salesforce (short, messy; traits: nonnative_jargon, vendor_suggestion)
```
[00:00:14] Zara Holloway: Thanks for making time, all. So, I want to—uh—understand the SAP S/4HANA to Salesforce flow and what “good” looks like. Maybe start with systems and success criteria?
[00:00:31] Omar Quinlan: Yeah, so, source is S/4HANA, target Salesforce. Success for us is—uh—cut manual order entry by, say, 80 percent, get quote-to-order under 10 minutes for the reps, and data accuracy 99.5. Our OTIF—on-time in-full—reporting depends on it, but that’s downstream, so...
[00:00:52] Dana Lindgren: And the workflow is messy—sorry—sales reps live in Salesforce, they need stock availability, allocation, order status. Supply chain stays in SAP. DSD—direct store delivery—orders are the painful ones because they change same day, and we’re often talking over each other with the route team.
[00:01:15] Bruno Varga: —sorry, just on compliance, for me, the critical thing is traceability—batch, expiry, HACCP records. We need FEFO—first expired, first out—logic visible, because if the lot is not correct in Salesforce, the audit is very tight. Also the returns, no? They are... complicated.
[00:01:37] Zara Holloway: Got it. So if we’re moving orders and status near real time—what latency can the business tolerate? And are we talking event-driven or batch? We could do an event-driven pattern with idempotent updates.
[00:01:58] Omar Quinlan: Order status, five minutes max. Inventory and allocation, maybe fifteen. Volume is about 1,200 orders a day, 45,000 order lines, and peak season maybe doubles. We have 8,000 active customer ship-to records. So—yeah, batch overnight won’t work for the reps.
```
Label: 21 requirements, 3 constraints, 10 open questions, 1 conflicts.
- R-SYS-1 [must/agreed]: The system shall integrate SAP S/4HANA as the source system with Salesforce as the target system.
  quote: "source is S/4HANA, target Salesforce." (00:00:31)

