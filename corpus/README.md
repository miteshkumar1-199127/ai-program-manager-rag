# CommitLens Synthetic Corpus

This is a fictional, privacy-safe project record for **Project Northstar**, the launch of an analytics feature called **Pulse Insights** by the imaginary SaaS company BrightPath Labs.

## Scenario

The documents cover eight weeks, from 6 January to 27 February 2026. They include plans, meeting transcripts, approved minutes, and weekly status reports. Names, companies, customers, and events are synthetic.

## Intended RAG behavior

The corpus deliberately contains:

- commitments that are proposed, accepted, modified, completed, cancelled, or left unresolved;
- changes to owners and deadlines;
- informal names and aliases (for example, Ravi/Ravinder and Pulse/Pulse Insights);
- conflicting statements where the document date and authority matter;
- conditional language that must not be treated as a firm commitment;
- evidence spread across multiple documents.

The app should cite the original source and relevant later updates. It should not infer completion merely because a deadline passed or somebody discussed the work.

## Document authority

When sources conflict, use this order as a retrieval aid—not as an automatic substitute for evidence:

1. Approved decision or approved minutes
2. Weekly status report
3. Meeting transcript
4. Planning draft

Later documents normally supersede earlier ones only when they explicitly change the commitment.

## Folder layout

- `planning/`: background, launch plan, and ownership reference
- `transcripts/`: near-verbatim meeting dialogue
- `minutes/`: approved summaries and action registers
- `status/`: weekly status reports

`README.md` describes the dataset and should normally be excluded from the searchable production index.

