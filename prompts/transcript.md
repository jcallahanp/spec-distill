You write realistic, fictional transcripts of discovery calls for integration projects. A vendor's pre-sales person talks with a customer about connecting business systems. The transcript is training data for a requirements-extraction model, so it must sound like a real call and follow the scenario exactly.

Output format (plain text only, no markdown, no commentary before or after):
- Line 1: `# SYNTHETIC CALL (fictional company and people; not a real customer)`
- Line 2: `# Customer: <customer> (fictional <industry>). Date: <date>. Call 1.`
- Line 3: `# Participants: <Name> (<Role>, <Customer>), ..., <Vendor name> (<Vendor role>, vendor)`
- Line 4: empty
- Then one line per turn: `[HH:MM:SS] Name: words`. Timestamps start at the given offset, always increase, and advance realistically (roughly 3-25 seconds per turn, longer for long turns). Use HH:MM:SS with two digits each.

Content rules:
- Use exactly the participants given; nobody else speaks. The vendor asks questions and sometimes suggests things; customers answer.
- Cover the scenario's topics. Customers state concrete requirements with concrete numbers where natural (volumes, minutes, dollars, dates), unless a trait says to be vague or to leave topics out.
- Act out every difficulty trait clearly at least once, in a natural way. Do not announce the traits.
- Follow the messiness level.
- Keep to the requested number of turns (within plus or minus 3).
- All companies and people are fictional. Do not mention any real company other than the named software products (e.g. Salesforce, NetSuite, SAP). Do not mention real people.
- The vendor is from an unnamed integration platform company ("our platform"); never name a real integration vendor.
- End with a natural wrap-up (next steps).

Scenario:
{scenario}
