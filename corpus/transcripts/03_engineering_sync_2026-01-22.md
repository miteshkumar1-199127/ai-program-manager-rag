---
document_id: TRN-003
document_type: meeting_transcript
title: Engineering and Risk Sync
date: 2026-01-22
meeting: engineering_sync
participants: [Daniel Ortiz, Priya Nair, Marcus Lee, Ravinder Singh, Omar Haddad]
---

# Transcript

**14:00 Daniel:** Quick status: API coding is on track. Omar has been doing most of the export endpoint work.

**14:03 Marcus:** The threat model is finished today. It flags tenant filtering and signed export URLs as the key controls.

**14:05 Ravi:** My smoke-test plan was due yesterday. The core cases are written, but I am missing signed-URL examples. I can finish by 24 January if Omar sends examples tomorrow.

**14:06 Omar:** I will send sample requests and responses by noon on the twenty-third.

**14:09 Daniel:** Accepted. Ravi's deadline moves to the twenty-fourth; I remain accountable for getting him what he needs.

**14:13 Priya:** My threshold evaluation is due tomorrow. Sparse accounts are noisier than expected. I can deliver the analysis tomorrow, but the recommendation will likely be to use a minimum-event gate.

**14:18 Marcus:** For the penetration test, I need staging by 3 February. If that happens, I could test by the tenth.

**14:19 Daniel:** Staging by the third is our plan, but let's not record your test as committed until we confirm capacity.

**14:25 Ravi:** Who owns regression testing after the pilot changes?

**14:26 Daniel:** Probably you, but we will decide at readiness review.

