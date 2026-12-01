# Project instructions

- Read README.md, docs/DEVELOPMENT.md and the relevant decision record before implementation.
- Current authorized work is repository / R&D management and comparative decision analysis. The user selected a reusable DWG-to-Rhino modeling and review workflow as the objective; stage scope and engineering execution must follow subsequent user decisions.
- Preserve the 2026-12-01 baseline byte-for-byte. New work belongs outside baseline/2026-12-01/code and evidence. Do not rewrite historical results.
- Do not operate, attach to, close or restart the user's CAD session. Historical GetActiveObject scripts are archived evidence, not permission to execute them. Keep original DWGs unchanged. Use isolated, owned copies only when execution is authorized.
- Keep UNKNOWN / PENDING / FAILED / EXCLUDED explicit. Candidate counts, entity counts, accepted physical components and rendered objects are separate denominators. Never call a Brep validity rate an automatic recognition rate.
- Rhino .3dm is the primary output; concrete structure, foundations and real openings are in scope, stairs are separate, reinforcement remains original text with provenance. IFC / Revit and reinforcement solids are deferred.
- New semantic decisions must retain source SHA-256, native handle, block instance path, transform chain, raw value, rule version and reviewer disposition. Never propagate the four approved L02 slab elevations into other floors without evidence.
- Never commit original DWGs, SDK binaries, browser profiles, credentials, runtime caches or data from unrelated projects. This repository and its project board must stay private.
- Run python tools/verify_baseline.py for repository changes. Local hash checking is available via --local-root E:/00DWG. These checks do not execute modeling scripts or establish runtime / engineering acceptance.
