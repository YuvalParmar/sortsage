# Research Log — Syntax Hacks & Arbiter Hacks V1

**Session date:** 2026-12-14
**Mission:** Engineer ONE novel, high-potential project for two hackathons (same core codebase).

## Verified Hackathon Facts

### Arbiter Hacks V1
- Window: Oct 20 – Dec 20, 2026 (9pm PST) / Dec 21, 2026 05:00 UTC
- Eligibility: Students 13+, worldwide (minus sanctioned regions)
- Teams: 1–4, solo allowed
- **One submission per team, to one track only**
- Tracks: General (tech exec 35%, innovation 25%, completeness 25%, demo 15%) | Rethinking Waste (waste impact 35%, tech exec 25%, feasibility 20%, demo 20%)
- Prizes: $2,100/track 1st, $1,550/track 2nd, $500 participation; special categories (Most Social Impact, Best ML Usage, Best Pitch)
- Deliverables: public repo, 2–3 min video (YouTube/Vimeo), written description; theme track needs waste-problem + impact-measurement paragraphs
- **No explicit rule found on pre-existing work or simultaneous submission to other hackathons** → recommend asking organizers in Devpost Discussions for certainty
- ~2,300 participants registered as of mid-Dec

### Syntax Hacks 2026
- Window: Dec 14, 2026 – Jan 17, 2027 (5pm ET)
- Eligibility: high school & college students
- **"Work started before the event is not eligible"** → project work must begin on/after Dec 14, 2026
- Open-ended: any software project
- Prizes: $9,420 total; sponsors: Agentboxd (best agent app), SSOJet (best login/security), CleanShot X (best demo video), Adaption (best use of Adaption, $1,000, 18+), CodeCrafters VIP (top 3), Gen.xyz domains (first 100), Interview Cake, MongoDB Atlas credits
- Judging criteria for main prizes: not fully published; Devpost standard (completeness, creativity, originality)

### Dual-Submission Analysis
- A project built Dec 14–21 satisfies Syntax's "no pre-existing work" constraint (work starts exactly at event start).
- Arbiter has no stated restriction on multi-hackathon submissions; Devpost default typically allows unless forbidden.
- **Action item:** confirm in Arbiter's Devpost Discussions before relying on dual submission; the fallback is a single core codebase with two submissions/demos (only if allowed).
- Key planning implication: build the MVP to Arbiter quality by Dec 20–21, then keep improving through Jan 17 for Syntax.

## Research In Progress
- 8-domain landscape workflow (sequential to dodge rate limits) — results to append below.

## Workflow Failure Log
- wf_4071ac02-290: parallel 8-agent research → all 8 agents rate-limited (NVIDIA NIM 429s). Abandoned.
- wf_89a1b620-f67: script bug (const after use). Fixed in place.
- wf_91353d66-099: sequential 4-domain research — running.
